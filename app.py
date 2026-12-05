"""CCC181: BiteLine, a virtual queue for free food on campus.

Run it with:
    flask --app app run --debug
then open http://127.0.0.1:5000
"""
from threading import Lock

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for

app = Flask(__name__)
app.secret_key = "dev-only-change-me"  # Week 11 moves this into an environment variable
queue_lock = Lock()

TICKETS = [
    {"number": 1, "name": "Ana", "email": "ana@school.edu", "service_id": 1, "status": "waiting"},
    {"number": 1, "name": "Ben", "email": "ben@school.edu", "service_id": 2, "status": "waiting"},
]

SERVICES = [
    {"id": 1, "name": "Free Ice Cream: by CCS SC"},
    {"id": 2, "name": "Free Pizza Slices: by CEBA SC"},
]


def find_ticket(service_id, ticket_id):
    return next((t for t in TICKETS
                 if t["service_id"] == service_id and t["number"] == ticket_id), None)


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
        # Only people still waiting, in the same service, with a lower number.
        ahead = [x for x in TICKETS
                 if x["service_id"] == t["service_id"]
                 and x["status"] == "waiting"
                 and x["number"] < t["number"]]
        service = next(s for s in SERVICES if s["id"] == t["service_id"])
    return render_template("ticket.html", ticket=t, service=service, ahead=len(ahead))


@app.get("/queue/<int:service_id>/<int:ticket_id>/status.json")
def ticket_status(service_id, ticket_id):
    with queue_lock:
        t = find_ticket(service_id, ticket_id)
        if t is None:
            abort(404)
        t = t.copy()
        ahead = sum(1 for x in TICKETS
                    if x["service_id"] == t["service_id"]
                    and x["status"] == "waiting" and x["number"] < t["number"])
    return {"status": t["status"], "ahead": ahead}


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
    return render_template("join.html", services=SERVICES, form={})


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
        return render_template("join.html", services=SERVICES, form=form, errors=errors), 400

    # Include closed tickets so numbers are never reused within an event.
    with queue_lock:
        number = max((t["number"] for t in TICKETS
                      if t["service_id"] == service_id), default=0) + 1
        TICKETS.append({"number": number, "name": name, "email": email,
                        "service_id": service_id, "status": "waiting"})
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
    with queue_lock:
        queue = [t.copy() for t in TICKETS
                 if t["service_id"] == service_id
                 and t["status"] in ("waiting", "called")]
    queue.sort(key=lambda t: t["number"])
    names = {s["id"]: s["name"] for s in SERVICES}
    next_ticket = next((t for t in queue if t["status"] == "waiting"), None)
    return render_template("staff.html", queue=queue, services=SERVICES,
                           names=names, selected=service_id, next_ticket=next_ticket)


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


if __name__ == "__main__":
    app.run(debug=True)
