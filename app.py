"""BiteLine — PostgreSQL-backed campus food queues."""
import os
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_migrate import Migrate
from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError
from models import Service, Ticket, db
from queries import (waiting_list, queue_position, daily_summary, services_today,
                     food_distribution, call_next as call_next_ticket)
from operations import (ACTIVE_STATUSES, ALLOCATED_STATUSES, RuleError, valid_id,
                        register_ticket, lock_service, lock_ticket, change_status,
                        remove_ticket, save_service, remove_service)
from api import api

load_dotenv()
app = Flask(__name__)
app.secret_key = "dev-only-change-me"  # Week 11: move to environment
app.config.update(SQLALCHEMY_DATABASE_URI=os.environ["DATABASE_URL"],
                  SQLALCHEMY_TRACK_MODIFICATIONS=False,
                  SQLALCHEMY_ECHO=os.environ.get("SQLALCHEMY_ECHO") == "1")
db.init_app(app)
migrate = Migrate(app, db)
app.register_blueprint(api)
CAMPUS_TZ = timezone(timedelta(hours=8))


def campus_now():
    return datetime.now(CAMPUS_TZ)


@app.template_filter("local")
def local_time(value):
    return value.astimezone(CAMPUS_TZ).strftime("%b %d, %I:%M %p") if value else ""


@app.template_filter("datetime_input")
def datetime_input(value):
    return value.astimezone(CAMPUS_TZ).strftime("%Y-%m-%dT%H:%M") if value else ""


def find_ticket(service_id, ticket_id):
    if not valid_id(service_id) or not valid_id(ticket_id):
        return None
    return db.session.scalar(db.select(Ticket).where(Ticket.service_id == service_id,
                                                    Ticket.ticket_number == ticket_id))


def all_services():
    return db.session.scalars(db.select(Service).order_by(Service.id)).all()


def active_services():
    return db.session.scalars(db.select(Service).where(Service.is_active.is_(True)).order_by(Service.id)).all()


def service_summary(service, now=None, counts=None):
    now = now or campus_now()
    totals = dict.fromkeys(("waiting", "called", "served", "no-show", "left"), 0)
    if counts is None:
        counts = dict(db.session.execute(db.select(Ticket.status, func.count(Ticket.id))
                      .where(Ticket.service_id == service.id).group_by(Ticket.status)).all())
    totals.update(counts)
    taken = sum(totals[s] for s in ALLOCATED_STATUSES)
    available = max(0, service.total_portions - taken)
    start, end = service.opens_at.astimezone(CAMPUS_TZ), service.closes_at.astimezone(CAMPUS_TZ)
    if not service.is_active:
        state = "Inactive"
    elif now < start:
        state = "Upcoming"
    elif now >= end:
        state = "Queue closed"
    elif available == 0:
        state = "Queue full"
    else:
        state = "Queue open"
    return dict(id=service.id, name=service.name, host=service.organizer, food=service.food_description,
                location=service.location, capacity=service.total_portions, start=start.isoformat(),
                end=end.isoformat(), start_local=datetime_input(start), end_local=datetime_input(end),
                schedule=f"{start:%b %d, %Y · %I:%M %p} – {end:%b %d, %Y · %I:%M %p} (PHT)",
                grace_period_minutes=service.grace_period_minutes, is_active=service.is_active,
                taken=taken, available=available, state=state, can_join=state == "Queue open", **totals)


def event_summaries(active_only=False):
    now = campus_now()
    return [service_summary(s, now) for s in (active_services() if active_only else all_services())]


def render_join(form, errors=None, status=200):
    services = event_summaries(active_only=True)
    selected = next((s for s in services if str(s["id"]) == str(form.get("service_id"))),
                    services[0] if services else None)
    return render_template("join.html", services=services, selected=selected, form=form, errors=errors or {}), status


def earlier_ticket_condition(t):
    return and_(Ticket.service_id == t.service_id, or_(Ticket.created_at < t.created_at,
                and_(Ticket.created_at == t.created_at, Ticket.id < t.id)))


def ticket_snapshot(t):
    position, in_line = queue_position(t.id)
    earlier = db.session.scalar(db.select(func.count()).select_from(Ticket).where(earlier_ticket_condition(t)))
    active_earlier = db.session.scalar(db.select(func.count()).select_from(Ticket).where(
        earlier_ticket_condition(t), Ticket.status.in_(ACTIVE_STATUSES)))
    called = db.session.scalars(db.select(Ticket.ticket_number).where(
        Ticket.service_id == t.service_id, Ticket.status == "called").order_by(Ticket.ticket_number)).all()
    return dict(status=t.status, position=position, in_line=in_line, called=list(called),
                event=service_summary(t.service), progress=max(0, round(100 * (earlier - active_earlier) / earlier))
                if earlier and t.status == "waiting" else 100, created_at=t.created_at.isoformat(),
                called_at=t.called_at.isoformat() if t.called_at else None,
                claim_deadline_at=t.claim_deadline_at.isoformat() if t.claim_deadline_at else None)


@app.get("/events/status.json")
def events_status():
    return {"services": event_summaries(request.args.get("active_only") == "1")}


@app.context_processor
def inject_current_ticket():
    number, service_id = session.get("ticket_number"), session.get("ticket_service_id")
    t = find_ticket(service_id, number) if number is not None and service_id is not None else None
    return {"current_ticket": dict(number=t.ticket_number, service_id=t.service_id, status=t.status) if t else None}


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/queue/<int:service_id>/<int:ticket_id>")
def ticket(service_id, ticket_id):
    t = find_ticket(service_id, ticket_id)
    if t is None:
        abort(404)
    snapshot = ticket_snapshot(t)
    return render_template("ticket.html", ticket=t, service=snapshot["event"],
                           position=snapshot["position"], in_line=snapshot["in_line"], snapshot=snapshot)


@app.get("/queue/<int:service_id>/<int:ticket_id>/status.json")
def ticket_status(service_id, ticket_id):
    t = find_ticket(service_id, ticket_id)
    if t is None:
        abort(404)
    return ticket_snapshot(t)


def web_rule_error(e):
    db.session.rollback()
    if e.status == 404:
        abort(404)
    for message in (e.errors.values() if e.errors else [e.title]):
        flash(message, "warning" if e.status == 409 else "danger")


def web_locked_ticket(service_id, number):
    if not valid_id(number):
        abort(404)
    lock_service(service_id)
    return lock_ticket(service_id, number=number)


@app.post("/queue/<int:service_id>/<int:ticket_id>/leave")
def leave(service_id, ticket_id):
    try:
        change_status(web_locked_ticket(service_id, ticket_id), "left")
        db.session.commit()
        flash(f"You left the queue. Ticket #{ticket_id} was cancelled.", "info")
    except RuleError as e:
        web_rule_error(e)
    except IntegrityError:
        db.session.rollback()
        flash("The ticket could not be cancelled.", "danger")
    return redirect(url_for("index"), code=303)


@app.get("/join")
def join_form():
    return render_join(request.args)


@app.post("/join")
def join():
    form = request.form
    data = {"name": form.get("name"), "email": form.get("email"), "service_id": form.get("service_id", type=int)}
    try:
        t = register_ticket(data)
        number, service_id = t.ticket_number, t.service_id
        db.session.commit()
    except RuleError as e:
        db.session.rollback()
        flash(e.title, "warning" if e.status == 409 else "danger")
        return render_join(form, e.errors or {"service_id": e.title}, 400 if e.status == 422 else e.status)
    except IntegrityError:
        db.session.rollback()
        flash("Something went wrong saving your ticket. Please try again.", "danger")
        return render_join(form, {}, 409)
    session.update(ticket_number=number, ticket_service_id=service_id)
    flash(f"You joined the queue. Your ticket is #{number}.", "success")
    return redirect(url_for("ticket", service_id=service_id, ticket_id=number), code=303)


def staff_context(service_id, services=None):
    services = all_services() if services is None else services
    service = next((s for s in services if s.id == service_id), None)
    if service is None:
        abort(404)
    tickets = waiting_list(service_id, include_history=True)
    queue = [t for t in tickets if t.status in ACTIVE_STATUSES]
    counts = dict.fromkeys(("waiting", "called", "served", "no-show", "left"), 0)
    for t in tickets:
        counts[t.status] += 1
    now = campus_now()
    return dict(queue=queue, history=[t for t in tickets if t.status not in ACTIVE_STATUSES],
                services=services, selected=service_id, summary=service_summary(service, now, counts),
                now=now, next_ticket=next((t for t in queue if t.status == "waiting"), None),
                called_tickets=[t for t in queue if t.status == "called"])


@app.get("/staff")
def staff_dashboard():
    services = all_services()
    if not services:
        return render_template("staff.html", services=[])
    service_id = request.args.get("service_id", services[0].id, type=int)
    return render_template("staff.html", **staff_context(service_id, services))


@app.get("/staff/<int:service_id>/live")
def staff_live(service_id):
    return render_template("_staff_live.html", **staff_context(service_id))


@app.get("/staff/reports")
def staff_reports():
    return render_template("reports.html", days=daily_summary(), services=services_today(), distribution=food_distribution())


@app.post("/staff/call-next")
def call_next():
    service_id = request.form.get("service_id", type=int)
    if not valid_id(service_id):
        abort(400)
    try:
        t = call_next_ticket(service_id)
        number = t.ticket_number
        db.session.commit()
        flash(f"Ticket #{number} called.", "success")
    except RuleError as e:
        web_rule_error(e)
    except IntegrityError:
        db.session.rollback()
        flash("The next ticket could not be called.", "danger")
    return redirect(url_for("staff_dashboard", service_id=service_id), code=303)


@app.post("/staff/tickets/<int:service_id>/<int:ticket_id>/<action>")
def staff_action(service_id, ticket_id, action):
    if action not in ("serve", "no-show"):
        abort(404)
    try:
        status = "served" if action == "serve" else "no-show"
        change_status(web_locked_ticket(service_id, ticket_id), status)
        db.session.commit()
        flash(f"Ticket #{ticket_id} marked {status}.", "success")
    except RuleError as e:
        web_rule_error(e)
    except IntegrityError:
        db.session.rollback()
        flash("The ticket could not be updated.", "danger")
    return redirect(url_for("staff_dashboard", service_id=service_id), code=303)


@app.post("/staff/tickets/<int:service_id>/<int:ticket_id>/delete")
def delete_ticket(service_id, ticket_id):
    try:
        remove_ticket(web_locked_ticket(service_id, ticket_id))
        db.session.commit()
        flash(f"Ticket #{ticket_id} was permanently deleted.", "warning")
    except RuleError as e:
        web_rule_error(e)
    except IntegrityError:
        db.session.rollback()
        flash("The ticket could not be deleted.", "danger")
    return redirect(url_for("staff_dashboard", service_id=service_id), code=303)


def event_form_data(form):
    data = dict(name=form.get("name"), organizer=form.get("host"), location=form.get("location"),
                food_description=form.get("food"), total_portions=form.get("capacity", type=int),
                grace_period_minutes=form.get("grace_period_minutes", type=int), is_active=form.get("is_active") == "on")
    for key, field in (("opens_at", "start"), ("closes_at", "end")):
        try:
            data[key] = datetime.strptime(form.get(field, ""), "%Y-%m-%dT%H:%M").replace(tzinfo=CAMPUS_TZ)
        except ValueError:
            data[key] = None
    return data


@app.get("/staff/services")
def services_list():
    counts = dict(db.session.execute(db.select(Ticket.service_id, func.count(Ticket.id)).group_by(Ticket.service_id)).all())
    return render_template("services.html", services=all_services(), ticket_counts=counts)


@app.post("/staff/events/create")
@app.post("/staff/events/<int:service_id>/edit")
@app.post("/staff/services")
@app.post("/staff/services/<int:service_id>/edit")
def save_event(service_id=None):
    try:
        save_service(event_form_data(request.form), service_id)
        db.session.commit()
        flash("Event created." if service_id is None else "Event updated.", "success")
    except RuleError as e:
        web_rule_error(e)
    except IntegrityError:
        db.session.rollback()
        flash("The event could not be saved.", "danger")
    return redirect(url_for("services_list"), code=303)


@app.post("/staff/services/<int:service_id>/delete")
def service_delete(service_id):
    try:
        remove_service(service_id)
        db.session.commit()
        flash("Event deleted.", "warning")
    except RuleError as e:
        web_rule_error(e)
    except IntegrityError:
        db.session.rollback()
        flash("The event cannot be deleted because other records reference it.", "danger")
    return redirect(url_for("services_list"), code=303)


@app.get("/hello")
def hello():
    return "Hello, CCC181!"


@app.cli.command("seed")
def seed():
    start = campus_now().replace(hour=0, minute=0, second=0, microsecond=0)
    end = start + timedelta(days=1)
    added = 0
    try:
        for name, host, food, capacity in [("Free Ice Cream: by CCS SC", "CCS SC", "Ice cream", 50),
                                           ("Free Pizza Slices: by CEBA SC", "CEBA SC", "Pizza slices", 100)]:
            if db.session.scalar(db.select(Service).filter_by(name=name)) is None:
                db.session.add(Service(name=name, organizer=host, food_description=food, total_portions=capacity,
                                       location="To be announced", opens_at=start, closes_at=end, grace_period_minutes=5))
                added += 1
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        raise
    print(f"Services are ready. Added {added} event(s).")


if __name__ == "__main__":
    app.run(debug=True)
