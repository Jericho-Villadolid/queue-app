"""CCC181: BiteLine, a virtual queue for free food on campus.

Run it with:
    flask --app app run --debug
then open http://127.0.0.1:5000
"""

import os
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
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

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

# Demo events are open today; real schedules can be set in Staff settings.
DEMO_START = campus_now().replace(hour=0, minute=0, second=0, microsecond=0)
DEMO_END = DEMO_START + timedelta(days=1)

TICKETS = [
    {"number": 1, "name": "Ana", "email": "ana@school.edu", "service_id": 1, "status": "waiting"},
    {"number": 1, "name": "Ben", "email": "ben@school.edu", "service_id": 2, "status": "waiting"},
]

SERVICES = [
    {"id": 1, "name": "Free Ice Cream: by CCS SC", "capacity": 50, "host": "CCS SC", "food": "Ice cream", "location": "To be announced", "start": DEMO_START.isoformat(), "end": DEMO_END.isoformat()},
    {"id": 2, "name": "Free Pizza Slices: by CEBA SC", "capacity": 100, "host": "CEBA SC", "food": "Pizza slices", "location": "To be announced", "start": DEMO_START.isoformat(), "end": DEMO_END.isoformat()},
]


def find_ticket(service_id, ticket_id):
    return next((t for t in TICKETS
                 if t["service_id"] == service_id and t["number"] == ticket_id), None)


# Call these helpers while holding queue_lock.
def service_summary(service, now=None):
    tickets = [t for t in TICKETS if t["service_id"] == service["id"]]
    counts = {status: sum(t["status"] == status for t in tickets)
              for status in ("waiting", "called", "served")}
    # Waiting, called and served tickets each consume one portion.
    # Cancelled/no-show tickets release their portion.
    taken = counts["waiting"] + counts["called"] + counts["served"]
    available = max(0, service["capacity"] - taken)
    now = now or campus_now()
    start = datetime.fromisoformat(service["start"])
    end = datetime.fromisoformat(service["end"])
    state = "Upcoming" if now < start else "Queue closed" if now >= end else "Queue full" if available == 0 else "Queue open"
    schedule = f"{start.strftime('%b %d, %Y · %I:%M %p')} – {end.strftime('%b %d, %Y · %I:%M %p')} (PHT)"
    return {**service, **counts, "available": available, "taken": taken,
            "state": state, "can_join": state == "Queue open", "schedule": schedule,
            "start_local": start.strftime('%Y-%m-%dT%H:%M'),
            "end_local": end.strftime('%Y-%m-%dT%H:%M')}


def event_summaries():
    now = campus_now()
    return [service_summary(s, now) for s in SERVICES]


def render_join(form, errors=None, status=200):
    with queue_lock:
        services = event_summaries()
    selected = next((s for s in services if str(s["id"]) == str(form.get("service_id"))), services[0])
    return render_template("join.html", services=services, selected=selected,
                           form=form, errors=errors or {}), status


def ticket_snapshot(t):
    earlier = [x for x in TICKETS if x["service_id"] == t["service_id"]
               and x["number"] < t["number"]]
    ahead = sum(x["status"] in ("waiting", "called") for x in earlier)
    called = sorted(x["number"] for x in TICKETS if x["service_id"] == t["service_id"] and x["status"] == "called")
    return {"status": t["status"], "ahead": ahead, "called": called,
            "event": service_summary(next(s for s in SERVICES if s["id"] == t["service_id"])),
            "progress": round(100 * (len(earlier) - ahead) / len(earlier)) if earlier else 100}


@app.get("/events/status.json")
def events_status():
    with queue_lock:
        return {"services": event_summaries()}


@app.context_processor
def inject_current_ticket():
    number = session.get("ticket_number")
    current_ticket = find_ticket(session.get("ticket_service_id"), number)
    return {"current_ticket": current_ticket}


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/queue/<int:service_id>/<int:ticket_id>")
def ticket(service_id, ticket_id):
    with queue_lock:
        t = find_ticket(service_id, ticket_id)
        if t is None:
            abort(404)  # no ticket with that number
        t = t.copy()
        snapshot = ticket_snapshot(t)
        service = snapshot["event"]
    return render_template("ticket.html", ticket=t, service=service,
                           ahead=snapshot["ahead"], snapshot=snapshot)


@app.get("/queue/<int:service_id>/<int:ticket_id>/status.json")
def ticket_status(service_id, ticket_id):
    with queue_lock:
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

    # Never trust form input: check every field on the server,
    # even if the browser already did.
    errors = {}
    if not name:
        errors["name"] = "Enter your name."
    if "@" not in email:
        errors["email"] = "Enter a valid email address."
    if service_id not in [s["id"] for s in SERVICES]:
        errors["service_id"] = "Choose a service."

    if errors:
        flash("Please fix the highlighted fields.", "danger")
        return render_join(form, errors, 400)

    # Check capacity and assign the number atomically.
    with queue_lock:
        service = next(s for s in SERVICES if s["id"] == service_id)
        summary = service_summary(service)
        if summary["can_join"]:
            number = max((t["number"] for t in TICKETS
                          if t["service_id"] == service_id), default=0) + 1
            TICKETS.append({"number": number, "name": name, "email": email,
                            "service_id": service_id, "status": "waiting"})
    if not summary["can_join"]:
        message = {"Upcoming": "This queue has not opened yet. Return at the start time.",
                   "Queue closed": "This queue has closed. Choose another event.",
                   "Queue full": "No portions are available. Choose another event or check again later."}[summary["state"]]
        flash(message, "warning")
        return render_join(form, {"service_id": message}, 409)
    session["ticket_number"] = number
    session["ticket_service_id"] = service_id
    flash(f"You joined the queue. Your ticket is #{number}.", "success")
    return redirect(url_for("ticket", service_id=service_id, ticket_id=number))


@app.get("/staff")
def staff_dashboard():
    service_id = request.args.get("service_id", type=int)
    if service_id is None:
        service_id = SERVICES[0]["id"]
    if service_id not in [s["id"] for s in SERVICES]:
        abort(404)
    context = staff_context(service_id)
    return render_template("staff.html", **context)


def staff_context(service_id):
    with queue_lock:
        service = next((s for s in SERVICES if s["id"] == service_id), None)
        if service is None:
            abort(404)
        summary = service_summary(service)
        queue = sorted((t.copy() for t in TICKETS if t["service_id"] == service_id
                        and t["status"] in ("waiting", "called")), key=lambda t: t["number"])
        services = [s.copy() for s in SERVICES]
    return dict(queue=queue, services=services, selected=service_id, summary=summary,
                next_ticket=next((t for t in queue if t["status"] == "waiting"), None),
                called_tickets=[t for t in queue if t["status"] == "called"])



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
