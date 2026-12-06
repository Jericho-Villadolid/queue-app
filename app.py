"""CCC181: BiteLine, a virtual queue for free food on campus.

Run it with:
    flask --app app run --debug
then open http://127.0.0.1:5000
"""

import os, re
from threading import Lock
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
from flask import (
    Flask,
    abort,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)
from flask_migrate import Migrate
from sqlalchemy import and_, func, or_
from sqlalchemy.orm import joinedload
from sqlalchemy.exc import IntegrityError
from sqlalchemy.dialects.postgresql import insert

from models import Service, Ticket, User, db

load_dotenv()

app = Flask(__name__)
app.secret_key = "dev-only-change-me"  # Week 11 moves this into an environment variable

app.config["SQLALCHEMY_DATABASE_URI"] = os.environ["DATABASE_URL"]
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["SQLALCHEMY_ECHO"] = (
    os.environ.get("SQLALCHEMY_ECHO") == "1"
)

db.init_app(app)
migrate = Migrate(app, db)

queue_lock = Lock()

# Campus schedules use Philippine Standard Time (UTC+08:00).
CAMPUS_TZ = timezone(timedelta(hours=8))

def campus_now():
    return datetime.now(CAMPUS_TZ)

@app.template_filter("local")
def local_time(value):
    """Display a database timestamp in Philippine time."""

    if value is None:
        return ""

    return value.astimezone(CAMPUS_TZ).strftime(
        "%b %d, %I:%M %p"
    )


ACTIVE_STATUSES = ("waiting", "called")
ALLOCATED_STATUSES = ("waiting", "called", "served")

def find_ticket(service_id, ticket_id):
    return db.session.scalar(
        db.select(Ticket).where(
            Ticket.service_id == service_id,
            Ticket.ticket_number == ticket_id,
        )
    )



def all_services():
    return db.session.scalars(
        db.select(Service).order_by(Service.id)
    ).all()


def service_summary(service, now=None):
    now = now or campus_now()

    rows = db.session.execute(
        db.select(
            Ticket.status,
            func.count(Ticket.id),
        )
        .where(Ticket.service_id == service.id)
        .group_by(Ticket.status)
    ).all()

    counts = {
        status: 0
        for status in (
            "waiting", "called", "served", "no-show", "left"
        )
    }

    counts.update(dict(rows))

    taken = sum(
        counts[status]
        for status in ALLOCATED_STATUSES
    )

    available = max(
        0, service.total_portions - taken
    )

    start = service.opens_at.astimezone(CAMPUS_TZ)
    end = service.closes_at.astimezone(CAMPUS_TZ)

    if now < start:
        state = "Upcoming"
    elif now >= end:
        state = "Queue closed"
    elif available == 0:
        state = "Queue full"
    else:
        state = "Queue open"

    schedule = (
        f"{start.strftime('%b %d, %Y · %I:%M %p')}"
        f" – {end.strftime('%b %d, %Y · %I:%M %p')}"
        " (PHT)"
    )

    return {
        "id": service.id,
        "name": service.name,
        "host": service.organizer,
        "food": service.food_description,
        "location": service.location,
        "capacity": service.total_portions,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "start_local": start.strftime("%Y-%m-%dT%H:%M"),
        "end_local": end.strftime("%Y-%m-%dT%H:%M"),
        "schedule": schedule,
        "grace_period_minutes": service.grace_period_minutes,
        **counts,
        "taken": taken,
        "available": available,
        "state": state,
        "can_join": state == "Queue open",
    }


def event_summaries():
    now = campus_now()

    return [
        service_summary(service, now)
        for service in all_services()
    ]



def render_join(form, errors=None, status=200):
    services = event_summaries()

    selected = next(
        (
            service
            for service in services
            if str(service["id"]) == str(
                form.get("service_id")
            )
        ),
        services[0] if services else None,
    )

    return render_template(
        "join.html",
        services=services,
        selected=selected,
        form=form,
        errors=errors or {},
    ), status

def earlier_ticket_condition(t):
    """Identify tickets that joined before this ticket."""
    return and_(
        Ticket.service_id == t.service_id,
        or_(
            Ticket.created_at < t.created_at,
            and_(
                Ticket.created_at == t.created_at,
                Ticket.id < t.id,
            ),
        ),
    )


def people_ahead(t):
    """Count earlier active tickets for the same event."""

    if t.status != "waiting":
        return 0

    stmt = (
        db.select(func.count())
        .select_from(Ticket)
        .where(
            earlier_ticket_condition(t),
            Ticket.status.in_(ACTIVE_STATUSES),
        )
    )

    return db.session.scalar(stmt)


def ticket_snapshot(t):
    """Build the live status of a database-backed ticket."""

    ahead = people_ahead(t)

    earlier_count = db.session.scalar(
        db.select(func.count())
        .select_from(Ticket)
        .where(earlier_ticket_condition(t))
    )

    called = db.session.scalars(
        db.select(Ticket.ticket_number)
        .where(
            Ticket.service_id == t.service_id,
            Ticket.status == "called",
        )
        .order_by(Ticket.ticket_number)
    ).all()

    if t.status != "waiting":
        progress = 100
    elif earlier_count:
        progress = round(
            100 * (earlier_count - ahead) / earlier_count
        )
    else:
        progress = 100

    return {
        "status": t.status,
        "ahead": ahead,
        "called": list(called),
        "event": service_summary(t.service),
        "progress": progress,
        "created_at": t.created_at.isoformat(),
        "called_at": (
            t.called_at.isoformat()
            if t.called_at else None
        ),
        "claim_deadline_at": (
            t.claim_deadline_at.isoformat()
            if t.claim_deadline_at else None
        ),
    }



@app.get("/events/status.json")
def events_status():
    return {"services": event_summaries()}



@app.context_processor
def inject_current_ticket():
    number = session.get("ticket_number")
    service_id = session.get("ticket_service_id")

    if number is None or service_id is None:
        return {"current_ticket": None}

    ticket = find_ticket(service_id, number)

    if ticket is None:
        return {"current_ticket": None}

    return {
        "current_ticket": {
            "number": ticket.ticket_number,
            "service_id": ticket.service_id,
            "status": ticket.status,
        }
    }



@app.route("/")
def index():
    return render_template("index.html")


@app.get("/queue/<int:service_id>/<int:ticket_id>")
def ticket(service_id, ticket_id):
    t = find_ticket(service_id, ticket_id)

    if t is None:
        abort(404)

    snapshot = ticket_snapshot(t)

    return render_template(
        "ticket.html",
        ticket=t,
        service=snapshot["event"],
        ahead=snapshot["ahead"],
        snapshot=snapshot,
    )


@app.get("/queue/<int:service_id>/<int:ticket_id>/status.json")
def ticket_status(service_id, ticket_id):
    t = find_ticket(service_id, ticket_id)

    if t is None:
        abort(404)

    return ticket_snapshot(t)


@app.post("/queue/<int:service_id>/<int:ticket_id>/leave")
def leave(service_id, ticket_id):
    with queue_lock:
        t = find_ticket(service_id, ticket_id)
        if t is None:
            abort(404)
        if t["status"] in ("waiting", "called"):
            t["status"] = "no-show"
            flash(f"You left the queue. Ticket #{t['number']} was cancelled.", "info")
        else:
            flash("This ticket is already closed.", "warning")
    return redirect(url_for("index"))


@app.get("/join")
def join_form():
    return render_join(request.args)


@app.post("/join")
def join():
    form = request.form

    name = form.get("name", "").strip()
    email = form.get("email", "").strip().lower()
    service_id = form.get("service_id", type=int)

    errors = {}

    # Validate all submitted fields.
    if not name or len(name) > 120:
        errors["name"] = (
            "Enter your name (up to 120 characters)."
        )

    if (
        len(email) > 120
        or not re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+", email
        )
    ):
        errors["email"] = "Enter a valid email address."

    if service_id is None or not (
        1 <= service_id <= 2147483647
    ):
        errors["service_id"] = "Choose a service."

    if errors:
        flash(
            "Please fix the highlighted fields.",
            "danger",
        )
        return render_join(form, errors, 400)

    try:
        # Lock the event so concurrent joins cannot
        # overbook portions or reuse ticket numbers.
        service = db.session.scalar(
            db.select(Service)
            .where(Service.id == service_id)
            .with_for_update()
        )

        if service is None:
            db.session.rollback()

            flash("Choose a valid food event.", "danger")

            return render_join(
                form,
                {"service_id": "Choose a service."},
                400,
            )

        # Check registration schedule and availability.
        summary = service_summary(service)

        if not summary["can_join"]:
            messages = {
                "Upcoming": (
                    "This queue has not opened yet. "
                    "Return at the start time."
                ),
                "Queue closed": (
                    "This queue has closed. "
                    "Choose another event."
                ),
                "Queue full": (
                    "No portions are available. "
                    "Choose another event or check again later."
                ),
            }

            message = messages[summary["state"]]

            db.session.rollback()
            flash(message, "warning")

            return render_join(
                form,
                {"service_id": message},
                409,
            )

        # Insert a user only if the email is new.
        statement = (
            insert(User)
            .values(
                name=name,
                email=email,
                role="student",
            )
            .on_conflict_do_nothing(
                index_elements=["email"]
            )
        )

        db.session.execute(statement)

        # Retrieve the existing or newly created user.
        user = db.session.scalar(
            db.select(User).where(User.email == email)
        )

        # Prevent duplicate active reservations.
        existing = db.session.scalar(
            db.select(Ticket).where(
                Ticket.user_id == user.id,
                Ticket.service_id == service.id,
                Ticket.status.in_(ACTIVE_STATUSES),
            )
        )

        if existing is not None:
            db.session.rollback()

            message = (
                "You already have an active ticket "
                "for this event."
            )

            flash(message, "warning")

            return render_join(
                form,
                {"service_id": message},
                409,
            )

        # Allocate an event-specific ticket number.
        number = service.next_ticket_number
        service.next_ticket_number += 1

        ticket = Ticket(
            user=user,
            service=service,
            ticket_number=number,
            status="waiting",
            created_at=campus_now(),
        )

        db.session.add(ticket)

        # Save the user, ticket and number allocation
        # in the same transaction.
        db.session.commit()

    except IntegrityError:
        db.session.rollback()

        flash(
            "Something went wrong saving your ticket. "
            "Please try again.",
            "danger",
        )

        return render_join(form, {}, 409)

    # Preserve the existing My place navigation.
    session["ticket_number"] = number
    session["ticket_service_id"] = service_id

    flash(
        f"You joined the queue. Your ticket is #{number}.",
        "success",
    )

    return redirect(
        url_for(
            "ticket",
            service_id=service_id,
            ticket_id=number,
        ),
        code=303,
    )



@app.get("/staff")
def staff_dashboard():
    services = all_services()

    if not services:
        return render_template("staff.html", services=[])

    service_id = request.args.get("service_id", type=int)

    if service_id is None:
        service_id = services[0].id

    context = staff_context(service_id)

    return render_template(
        "staff.html",
        **context,
    )



def staff_context(service_id):
    service = db.session.get(Service, service_id)

    if service is None:
        abort(404)

    stmt = (
        db.select(Ticket)
        .options(joinedload(Ticket.user))
        .where(
            Ticket.service_id == service_id,
            Ticket.status.in_(ACTIVE_STATUSES),
        )
        .order_by(
            Ticket.created_at,
            Ticket.id,
        )
    )

    queue = db.session.scalars(stmt).all()

    next_ticket = next(
        (
            t for t in queue
            if t.status == "waiting"
        ),
        None,
    )

    called_tickets = [
        t for t in queue
        if t.status == "called"
    ]

    return {
        "queue": queue,
        "services": all_services(),
        "selected": service_id,
        "summary": service_summary(service),
        "next_ticket": next_ticket,
        "called_tickets": called_tickets,
    }




@app.post("/staff/events/create")
@app.post("/staff/events/<int:service_id>/edit")
def save_event(service_id=None):
    form = request.form
    errors = {}
    values = {key: form.get(key, "").strip() for key in
              ("name", "location", "host", "food", "capacity", "start", "end")}
    for key in ("name", "location", "host", "food"):
        if not values[key] or len(values[key]) > 200:
            errors[key] = "Enter a value of 1 to 200 characters."
    capacity = form.get("capacity", type=int)
    if capacity is None or capacity < 1:
        errors["capacity"] = "Enter a positive whole number of portions."
    dates = {}
    for key in ("start", "end"):
        try:
            dates[key] = datetime.strptime(values[key], "%Y-%m-%dT%H:%M").replace(tzinfo=CAMPUS_TZ)
        except ValueError:
            errors[key] = "Choose a valid date and time (PHT)."
    if len(dates) == 2 and dates["end"] <= dates["start"]:
        errors["end"] = "End time must be later than start time."
    with queue_lock:
        existing = next((s for s in SERVICES if s["id"] == service_id), None)
        if service_id is not None and existing is None:
            abort(404)
        if existing and capacity is not None and capacity < service_summary(existing)["taken"]:
            errors["capacity"] = "Capacity cannot be lower than the number of waiting, called and served tickets."
        if not errors:
            event = {key: values[key] for key in ("name", "location", "host", "food")}
            event.update(capacity=capacity, start=dates["start"].isoformat(), end=dates["end"].isoformat())
            if existing:
                existing.update(event)
                saved_id = service_id
            else:
                saved_id = max((s["id"] for s in SERVICES), default=0) + 1
                SERVICES.append(dict(event, id=saved_id))
        fallback = SERVICES[0]["id"]
    if errors:
        context = staff_context(service_id if service_id is not None else fallback)
        return render_template("staff.html", **context, settings_errors=errors,
                               settings_values=values, settings_mode="edit" if service_id is not None else "create"), 400
    flash("Event updated." if service_id is not None else "Event created.", "success")
    return redirect(url_for("staff_dashboard", service_id=saved_id))

@app.get("/staff/<int:service_id>/live")
def staff_live(service_id):
    return render_template("_staff_live.html", **staff_context(service_id))


@app.post("/staff/tickets/<int:service_id>/<int:ticket_id>/<action>")
def staff_action(service_id, ticket_id, action):
    new_status = {"call": "called", "serve": "served", "no-show": "no-show"}.get(action)
    with queue_lock:
        t = find_ticket(service_id, ticket_id)
        if t is None or new_status is None:
            abort(404)
        if t["status"] not in ("waiting", "called"):
            flash("This ticket is already closed.", "warning")
        elif action == "call" and t["status"] != "waiting":
            flash("This ticket has already been called.", "warning")
        elif action in ("serve", "no-show") and t["status"] != "called":
            flash("Call this ticket before marking it as served or no-show.", "warning")
        elif action == "call" and any(
            x["service_id"] == service_id and x["status"] == "waiting"
            and x["number"] < ticket_id for x in TICKETS
        ):
            flash("Call the earliest waiting ticket first.", "warning")
        else:
            t["status"] = new_status
            flash(f"Ticket #{ticket_id} marked {new_status}.", "info")
    return redirect(url_for("staff_dashboard", service_id=service_id))


@app.route("/hello")
def hello():
    return "Hello, CCC181!"


@app.cli.command("seed")
def seed():
    """Add BiteLine's starting food events if they do not exist."""

    start = campus_now().replace(
        hour=0,
        minute=0,
        second=0,
        microsecond=0,
    )
    end = start + timedelta(days=1)

    starting = [
        {
            "name": "Free Ice Cream: by CCS SC",
            "organizer": "CCS SC",
            "location": "To be announced",
            "food_description": "Ice cream",
            "total_portions": 50,
            "opens_at": start,
            "closes_at": end,
            "grace_period_minutes": 5,
        },
        {
            "name": "Free Pizza Slices: by CEBA SC",
            "organizer": "CEBA SC",
            "location": "To be announced",
            "food_description": "Pizza slices",
            "total_portions": 100,
            "opens_at": start,
            "closes_at": end,
            "grace_period_minutes": 5,
        },
    ]

    added = 0

    try:
        for event in starting:
            exists = db.session.scalar(
                db.select(Service).filter_by(
                    name=event["name"]
                )
            )

            if exists is None:
                db.session.add(Service(**event))
                added += 1

        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        raise

    print(f"Services are ready. Added {added} event(s).")


if __name__ == "__main__":
    app.run(debug=True)
