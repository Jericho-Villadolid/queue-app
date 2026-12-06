"""BiteLine REST API v1."""
from flask import Blueprint, current_app, request, abort
from sqlalchemy import func
from sqlalchemy.orm import joinedload
from werkzeug.exceptions import HTTPException
from models import Service, Ticket, db
from queries import queue_position

api = Blueprint("api", __name__, url_prefix="/api/v1")
STATUSES = {"waiting", "called", "served", "no-show", "left"}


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


@api.errorhandler(Exception)
def server_error(e):
    db.session.rollback()
    current_app.logger.exception(e)
    return problem(500, "Something went wrong.")


def service_json(s):
    allocated = db.session.scalar(db.select(func.count(Ticket.id)).where(
        Ticket.service_id == s.id, Ticket.status.in_(("waiting", "called", "served"))))
    return {
        "id": s.id, "name": s.name, "organizer": s.organizer,
        "location": s.location, "food_description": s.food_description,
        "total_portions": s.total_portions,
        "available_portions": max(0, s.total_portions - allocated),
        "opens_at": s.opens_at.isoformat(), "closes_at": s.closes_at.isoformat(),
        "is_active": s.is_active, "grace_period_minutes": s.grace_period_minutes
    }


def ticket_json(t):
    position, in_line = queue_position(t.id) if t.status == "waiting" else (None, None)
    return {
        "id": t.id, "ticket_number": t.ticket_number,
        "service_id": t.service_id, "service": t.service.name,
        "status": t.status, "position": position, "in_line": in_line,
        "created_at": t.created_at.isoformat(),
        "called_at": t.called_at.isoformat() if t.called_at else None,
        "claim_deadline_at": t.claim_deadline_at.isoformat() if t.claim_deadline_at else None
    }


def pagination():
    try:
        limit = int(request.args.get("limit", "20"))
        offset = int(request.args.get("offset", "0"))
    except ValueError:
        raise ValueError("Limit and offset must be integers.")
    if not 1 <= limit <= 100 or not 0 <= offset <= 2147483647:
        raise ValueError("Limit must be 1 to 100 and offset must be a non-negative integer within range.")
    return limit, offset


def paginated(base, ordering, serializer, options=()):
    limit, offset = pagination()
    total = db.session.scalar(db.select(func.count()).select_from(base.subquery()))
    rows = db.session.scalars(base.options(*options).order_by(*ordering)
                              .limit(limit).offset(offset)).all()
    return {"items": [serializer(row) for row in rows],
            "total": total, "limit": limit, "offset": offset}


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
        service_id = request.args.get("service_id")
        if service_id is not None:
            service_id = int(service_id)
            if not 1 <= service_id <= 2147483647:
                raise ValueError("Invalid service ID.")
            base = base.where(Ticket.service_id == service_id)
    except ValueError:
        return problem(400, "service_id must be a valid positive integer.")

    try:
        return paginated(base, (Ticket.created_at, Ticket.id),
                         ticket_json, (joinedload(Ticket.service),))
    except ValueError as e:
        return problem(400, str(e))


@api.get("/tickets/<int:ticket_id>")
def get_ticket(ticket_id):
    if not 1 <= ticket_id <= 2147483647:
        abort(404)
    return ticket_json(db.get_or_404(Ticket, ticket_id))