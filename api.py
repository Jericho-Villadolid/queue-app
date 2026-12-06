"""BiteLine REST API v1."""
from flask import Blueprint, current_app, request, abort, url_for
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload
from werkzeug.exceptions import HTTPException
from models import Service, Ticket, db
from queries import queue_position, call_next
from operations import (STATUSES, RuleError, valid_id, allocated_count, register_ticket,
                        lock_ticket_by_id, change_status, remove_ticket, save_service, remove_service)

api = Blueprint("api", __name__, url_prefix="/api/v1")


def problem(status, title, errors=None):
    body = {"title": title, "status": status}
    if errors:
        body["errors"] = errors
    return body, status


@api.errorhandler(HTTPException)
def http_error(e):
    response = e.get_response()
    response.set_data(current_app.json.dumps({"title": e.name, "status": e.code}))
    response.content_type = "application/json"
    return response


@api.app_errorhandler(404)
@api.app_errorhandler(405)
def routing_error(e):
    if request.path == api.url_prefix or request.path.startswith(api.url_prefix + "/"):
        return http_error(e)
    return e


@api.errorhandler(RuleError)
def rule_error(e):
    db.session.rollback()
    return problem(e.status, e.title, e.errors)


@api.errorhandler(IntegrityError)
def integrity_error(e):
    db.session.rollback()
    current_app.logger.warning("API database constraint conflict", exc_info=True)
    return problem(409, "Request conflicts with existing data.")


@api.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    current_app.logger.exception(e)
    return problem(500, "Something went wrong.")


def service_json(s):
    return {"id": s.id, "name": s.name, "organizer": s.organizer,
            "location": s.location, "food_description": s.food_description,
            "total_portions": s.total_portions,
            "available_portions": max(0, s.total_portions - allocated_count(s.id)),
            "opens_at": s.opens_at.isoformat(), "closes_at": s.closes_at.isoformat(),
            "is_active": s.is_active, "grace_period_minutes": s.grace_period_minutes}


def ticket_json(t):
    position, in_line = queue_position(t.id) if t.status == "waiting" else (None, None)
    return {"id": t.id, "ticket_number": t.ticket_number, "service_id": t.service_id,
            "service": t.service.name, "status": t.status, "position": position, "in_line": in_line,
            "created_at": t.created_at.isoformat(),
            "called_at": t.called_at.isoformat() if t.called_at else None,
            "claim_deadline_at": t.claim_deadline_at.isoformat() if t.claim_deadline_at else None}


def pagination():
    try:
        limit, offset = int(request.args.get("limit", "20")), int(request.args.get("offset", "0"))
    except ValueError:
        raise ValueError("Limit and offset must be integers.")
    if not 1 <= limit <= 100 or not 0 <= offset <= 2147483647:
        raise ValueError("Limit must be 1 to 100 and offset must be a non-negative integer within range.")
    return limit, offset


def paginated(base, ordering, serializer, options=()):
    limit, offset = pagination()
    total = db.session.scalar(db.select(func.count()).select_from(base.subquery()))
    rows = db.session.scalars(base.options(*options).order_by(*ordering).limit(limit).offset(offset)).all()
    return {"items": [serializer(row) for row in rows], "total": total, "limit": limit, "offset": offset}


def json_body():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise RuleError(400, "Body must be a JSON object.")
    return data


def get_resource(model, resource_id):
    if not valid_id(resource_id):
        abort(404)
    return db.get_or_404(model, resource_id)


@api.get("/services")
def list_services():
    active_only = request.args.get("active_only", "true").lower()
    if active_only not in ("true", "false"):
        return problem(400, "active_only must be true or false.")
    base = db.select(Service)
    if active_only == "true":
        base = base.where(Service.is_active.is_(True))
    try:
        return paginated(base, (Service.name, Service.id), service_json)
    except ValueError as e:
        return problem(400, str(e))


@api.get("/tickets")
def list_tickets():
    status = request.args.get("status", "waiting")
    if status not in STATUSES:
        return problem(400, f"Unknown status '{status}'.")
    base = db.select(Ticket).where(Ticket.status == status)
    try:
        sid = request.args.get("service_id")
        if sid is not None:
            sid = int(sid)
            if not valid_id(sid):
                raise ValueError
            base = base.where(Ticket.service_id == sid)
    except ValueError:
        return problem(400, "service_id must be a valid positive integer.")
    try:
        return paginated(base, (Ticket.created_at, Ticket.id), ticket_json, (joinedload(Ticket.service),))
    except ValueError as e:
        return problem(400, str(e))


@api.get("/tickets/<int:ticket_id>")
def get_ticket(ticket_id):
    return ticket_json(get_resource(Ticket, ticket_id))


@api.post("/tickets")
def create_ticket():
    t = register_ticket(json_body())
    body = ticket_json(t)
    location = url_for("api.get_ticket", ticket_id=t.id)
    db.session.commit()
    return body, 201, {"Location": location}


@api.patch("/tickets/<int:ticket_id>")
def update_ticket(ticket_id):
    data = json_body()
    new = data.get("status")
    if not isinstance(new, str) or new not in STATUSES:
        return problem(422, "Invalid change.", {"status": f"Must be one of {sorted(STATUSES)}."})
    t = lock_ticket_by_id(ticket_id)
    if new == "called":
        if t.status != "waiting":
            raise RuleError(409, f"Cannot go from {t.status} to called.")
        t = call_next(t.service_id, expected_id=t.id)
    else:
        change_status(t, new)
    body = ticket_json(t)
    db.session.commit()
    return body


@api.delete("/tickets/<int:ticket_id>")
def delete_ticket(ticket_id):
    remove_ticket(lock_ticket_by_id(ticket_id))
    db.session.commit()
    return "", 204


@api.post("/services/<int:service_id>/call-next")
def api_call_next(service_id):
    t = call_next(service_id)
    body = ticket_json(t)
    db.session.commit()
    return body


@api.get("/services/<int:service_id>")
def get_service(service_id):
    return service_json(get_resource(Service, service_id))


@api.post("/services")
def create_service():
    s = save_service(json_body())
    body = service_json(s)
    location = url_for("api.get_service", service_id=s.id)
    db.session.commit()
    return body, 201, {"Location": location}


@api.patch("/services/<int:service_id>")
def update_service(service_id):
    s = save_service(json_body(), service_id)
    body = service_json(s)
    db.session.commit()
    return body


@api.delete("/services/<int:service_id>")
def delete_service(service_id):
    remove_service(service_id)
    db.session.commit()
    return "", 204
