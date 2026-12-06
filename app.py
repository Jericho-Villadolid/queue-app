"""BiteLine — PostgreSQL-backed campus food queues."""
import os
import re
from datetime import datetime, timedelta, timezone
from dotenv import load_dotenv
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from flask_migrate import Migrate
from sqlalchemy import and_, func, or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.dialects.postgresql import insert
from models import Service, Ticket, User, db
from queries import (waiting_list, queue_position, daily_summary,
                     services_today, food_distribution, call_next as call_next_ticket)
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
ACTIVE_STATUSES = ("waiting", "called")
ALLOCATED_STATUSES = (*ACTIVE_STATUSES, "served")


def campus_now():
    return datetime.now(CAMPUS_TZ)


@app.template_filter("local")
def local_time(value):
    return value.astimezone(CAMPUS_TZ).strftime("%b %d, %I:%M %p") if value else ""


@app.template_filter("datetime_input")
def datetime_input(value):
    return value.astimezone(CAMPUS_TZ).strftime("%Y-%m-%dT%H:%M") if value else ""


def find_ticket(service_id, ticket_id):
    if not (1 <= service_id <= 2147483647 and 1 <= ticket_id <= 2147483647):
        return None
    return db.session.scalar(db.select(Ticket).where(Ticket.service_id == service_id,
                                                    Ticket.ticket_number == ticket_id))


def lock_service(service_id):
    if not 1 <= service_id <= 2147483647:
        abort(404)
    service = db.session.scalar(db.select(Service).where(Service.id == service_id).with_for_update())
    if service is None:
        abort(404)
    return service


def lock_ticket(service_id, ticket_id):
    if not 1 <= ticket_id <= 2147483647:
        abort(404)
    t = db.session.scalar(db.select(Ticket).where(Ticket.service_id == service_id,
                                                Ticket.ticket_number == ticket_id).with_for_update())
    if t is None:
        abort(404)
    return t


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
    start, end = (service.opens_at.astimezone(CAMPUS_TZ), service.closes_at.astimezone(CAMPUS_TZ))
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
                event=service_summary(t.service),
                progress=max(0, round(100 * (earlier - active_earlier) / earlier))
                if earlier and t.status == "waiting" else 100,
                created_at=t.created_at.isoformat(),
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


@app.post("/queue/<int:service_id>/<int:ticket_id>/leave")
def leave(service_id, ticket_id):
    try:
        lock_service(service_id)
        t = lock_ticket(service_id, ticket_id)
        if t.status not in ACTIVE_STATUSES:
            db.session.rollback()
            flash("This ticket is already closed.", "warning")
        else:
            t.status = "left"
            db.session.commit()
            flash(f"You left the queue. Ticket #{ticket_id} was cancelled.", "info")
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
    name, email = form.get("name", "").strip(), form.get("email", "").strip().lower()
    service_id = form.get("service_id", type=int)
    errors = {}
    if not name or len(name) > 120:
        errors["name"] = "Enter your name (up to 120 characters)."
    if len(email) > 120 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
        errors["email"] = "Enter a valid email address."
    if service_id is None or not 1 <= service_id <= 2147483647:
        errors["service_id"] = "Choose a service."
    if errors:
        flash("Please fix the highlighted fields.", "danger")
        return render_join(form, errors, 400)
    try:
        service = db.session.scalar(db.select(Service).where(Service.id == service_id).with_for_update())
        if service is None or not service.is_active:
            db.session.rollback()
            message = "Choose a valid active food event."
            flash(message, "danger")
            return render_join(form, {"service_id": message}, 400)
        summary = service_summary(service)
        if not summary["can_join"]:
            message = {"Upcoming": "This queue has not opened yet.", "Queue closed": "This queue has closed.",
                       "Queue full": "No portions are available."}[summary["state"]]
            db.session.rollback()
            flash(message, "warning")
            return render_join(form, {"service_id": message}, 409)
        db.session.execute(insert(User).values(name=name, email=email, role="student")
                           .on_conflict_do_nothing(index_elements=["email"]))
        user = db.session.scalar(db.select(User).where(User.email == email))
        existing = db.session.scalar(db.select(Ticket).where(Ticket.user_id == user.id,
                                     Ticket.service_id == service.id, Ticket.status.in_(ACTIVE_STATUSES)))
        if existing is not None:
            db.session.rollback()
            message = "You already have an active ticket for this event."
            flash(message, "warning")
            return render_join(form, {"service_id": message}, 409)
        number = service.next_ticket_number
        service.next_ticket_number += 1
        db.session.add(Ticket(user=user, service=service, ticket_number=number, status="waiting", created_at=campus_now()))
        db.session.commit()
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
    return render_template("reports.html", days=daily_summary(),
                           services=services_today(), distribution=food_distribution())


@app.post("/staff/call-next")
def call_next():
    service_id = request.form.get("service_id", type=int)
    if service_id is None or not 1 <= service_id <= 2147483647:
        abort(400)

    try:
        number = call_next_ticket(service_id)
        if number is None:
            flash("No one is waiting for that service.", "info")
        else:
            flash(f"Ticket #{number} called.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("The next ticket could not be called.", "danger")

    return redirect(url_for("staff_dashboard", service_id=service_id), code=303)


@app.post("/staff/tickets/<int:service_id>/<int:ticket_id>/<action>")
def staff_action(service_id, ticket_id, action):
    if action not in ("serve", "no-show"):
        abort(404)
    try:
        lock_service(service_id)
        t = lock_ticket(service_id, ticket_id)
        error = None

        if t.status != "called":
            error = "Only called tickets can be served or marked as no-show."
        elif action == "no-show" and (t.claim_deadline_at is None or campus_now() < t.claim_deadline_at):
            error = "The student's claiming period has not expired."
        else:
            t.status = "served" if action == "serve" else "no-show"
        if error:
            db.session.rollback()
            flash(error, "warning")
        else:
            status = t.status
            db.session.commit()
            flash(f"Ticket #{ticket_id} marked {status}.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("The ticket could not be updated.", "danger")
    return redirect(url_for("staff_dashboard", service_id=service_id), code=303)


@app.post("/staff/tickets/<int:service_id>/<int:ticket_id>/delete")
def delete_ticket(service_id, ticket_id):
    try:
        lock_service(service_id)
        t = lock_ticket(service_id, ticket_id)
        if t.status == "served":
            db.session.rollback()
            flash("Served tickets cannot be deleted because their portions were consumed.", "danger")
        else:
            db.session.delete(t)
            db.session.commit()
            flash(f"Ticket #{ticket_id} was permanently deleted.", "warning")
    except IntegrityError:
        db.session.rollback()
        flash("The ticket could not be deleted.", "danger")
    return redirect(url_for("staff_dashboard", service_id=service_id), code=303)


def validate_event(form):
    errors, values, dates = {}, {}, {}
    for key, limit in {"name": 120, "host": 120, "location": 200, "food": 200}.items():
        values[key] = form.get(key, "").strip()
        if not 1 <= len(values[key]) <= limit:
            errors[key] = f"{key.capitalize()}: enter 1 to {limit} characters."
    capacity, grace = form.get("capacity", type=int), form.get("grace_period_minutes", type=int)
    if capacity is None or not 1 <= capacity <= 2147483647:
        errors["capacity"] = "Enter a positive whole number of portions."
    if grace is None or not 1 <= grace <= 60:
        errors["grace_period_minutes"] = "Enter a grace period from 1 to 60 minutes."
    for key in ("start", "end"):
        try:
            dates[key] = datetime.strptime(form.get(key, ""), "%Y-%m-%dT%H:%M").replace(tzinfo=CAMPUS_TZ)
        except ValueError:
            errors[key] = f"Choose a valid {key} time (PHT)."
    if len(dates) == 2 and dates["end"] <= dates["start"]:
        errors["end"] = "End time must be later than start time."
    if errors:
        return None, errors
    return dict(name=values["name"], organizer=values["host"], location=values["location"],
                food_description=values["food"], total_portions=capacity, opens_at=dates["start"],
                closes_at=dates["end"], grace_period_minutes=grace, is_active=form.get("is_active") == "on"), {}


@app.get("/staff/services")
def services_list():
    counts = dict(db.session.execute(db.select(Ticket.service_id, func.count(Ticket.id)).group_by(Ticket.service_id)).all())
    return render_template("services.html", services=all_services(), ticket_counts=counts)


@app.post("/staff/events/create")
@app.post("/staff/events/<int:service_id>/edit")
@app.post("/staff/services")
@app.post("/staff/services/<int:service_id>/edit")
def save_event(service_id=None):
    data, errors = validate_event(request.form)
    if errors:
        for message in errors.values():
            flash(message, "danger")
        return redirect(url_for("services_list"), code=303)
    try:
        if service_id is None:
            db.session.add(Service(**data))
        else:
            service = lock_service(service_id)
            if data["total_portions"] < service_summary(service)["taken"]:
                db.session.rollback()
                flash("Capacity cannot be lower than allocated portions.", "danger")
                return redirect(url_for("services_list"), code=303)
            for key, value in data.items():
                setattr(service, key, value)
        db.session.commit()
        flash("Event created." if service_id is None else "Event updated.", "success")
    except IntegrityError:
        db.session.rollback()
        flash("The event could not be saved.", "danger")
    return redirect(url_for("services_list"), code=303)


@app.post("/staff/services/<int:service_id>/delete")
def service_delete(service_id):
    try:
        service = lock_service(service_id)
        count = db.session.scalar(db.select(func.count(Ticket.id)).where(Ticket.service_id == service_id))
        if count:
            db.session.rollback()
            flash("This event has tickets and cannot be deleted. Turn it off instead.", "danger")
        else:
            db.session.delete(service)
            db.session.commit()
            flash("Event deleted.", "warning")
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