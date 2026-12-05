"""CCC181: BiteLine, a virtual queue for free food on campus.

Run it with:
    flask --app app run --debug
then open http://127.0.0.1:5000
"""
from flask import Flask, abort, flash, redirect, render_template, request, url_for

app = Flask(__name__)
app.secret_key = "dev-only-change-me"  # Week 11 moves this into an environment variable

TICKETS = [
    {"number": 1, "name": "Ana", "email": "ana@school.edu", "service_id": 1, "status": "waiting"},
    {"number": 2, "name": "Ben", "email": "ben@school.edu", "service_id": 2, "status": "waiting"},
]

SERVICES = [
    {"id": 1, "name": "Free Ice Cream: by CCS SC"},
    {"id": 2, "name": "Free Pizza Slices: by CEBA SC"},
]


@app.route("/")
def index():
    return render_template("index.html")


@app.get("/queue/<int:ticket_id>")
def ticket(ticket_id):
    t = next((t for t in TICKETS if t["number"] == ticket_id), None)
    if t is None:
        abort(404)  # no ticket with that number
    # Only people still waiting, in the same service, with a lower number.
    ahead = [x for x in TICKETS
             if x["service_id"] == t["service_id"]
             and x["status"] == "waiting"
             and x["number"] < t["number"]]
    service = next(s for s in SERVICES if s["id"] == t["service_id"])
    return render_template("ticket.html", ticket=t, service=service, ahead=len(ahead))

@app.get("/queue/<int:ticket_id>/status.json")
def ticket_status(ticket_id):
    t = next(
        (t for t in TICKETS if t["number"] == ticket_id),
        None
    )

    if t is None:
        abort(404)

    ahead = sum(
        1 for x in TICKETS
        if x["service_id"] == t["service_id"]
        and x["status"] == "waiting"
        and x["number"] < t["number"]
    )

    return {
        "status": t["status"],
        "ahead": ahead
    }

@app.post("/queue/<int:ticket_id>/leave")
def leave(ticket_id):
    t = next((t for t in TICKETS if t["number"] == ticket_id), None)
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

    number = TICKETS[-1]["number"] + 1 if TICKETS else 1
    TICKETS.append({"number": number, "name": name, "email": email,
                    "service_id": service_id, "status": "waiting"})
    flash(f"You joined the queue. Your ticket is #{number}.", "success")
    return redirect(url_for("ticket", ticket_id=number))


@app.get("/staff")
def staff_dashboard():
    service_id = request.args.get("service_id", type=int)

    # Only show active tickets.
    queue = [
        t for t in TICKETS
        if t["status"] in ("waiting", "called")
    ]

    # Filter by service when one is selected.
    if service_id:
        queue = [
            t for t in queue
            if t["service_id"] == service_id
        ]

    # Keep tickets in first-come, first-served order.
    queue.sort(key=lambda t: t["number"])

    names = {s["id"]: s["name"] for s in SERVICES}

    # Find the first ticket that has not been called.
    next_ticket = next(
        (t for t in queue if t["status"] == "waiting"),
        None
    )

    return render_template(
        "staff.html",
        queue=queue,
        services=SERVICES,
        names=names,
        selected=service_id,
        next_ticket=next_ticket
    )


@app.post("/staff/tickets/<int:ticket_id>/<action>")
def staff_action(ticket_id, action):
    new_status = {
        "call": "called",
        "serve": "served",
        "no-show": "no-show"
    }.get(action)

    t = next(
        (t for t in TICKETS if t["number"] == ticket_id),
        None
    )

    if t is None or new_status is None:
        abort(404)

    service_id = request.form.get("service_id", type=int)

    # Prevent closed tickets from being modified again.
    if t["status"] not in ("waiting", "called"):
        flash("This ticket is already closed.", "warning")

    elif action == "call" and t["status"] != "waiting":
        flash("This ticket has already been called.", "warning")

    else:
        t["status"] = new_status
        flash(
            f"Ticket #{ticket_id} marked {new_status}.",
            "info"
        )

    return redirect(
        url_for("staff_dashboard", service_id=service_id)
    )


@app.route("/hello")
def hello():
    return "Hello, CCC181!"


if __name__ == "__main__":
    app.run(debug=True)