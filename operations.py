"""Shared validation and transactional business rules for web and API."""
import re
from datetime import datetime, timezone
from sqlalchemy import func
from sqlalchemy.dialects.postgresql import insert
from models import Service, Ticket, User, db

MAX_ID = 2147483647
ACTIVE_STATUSES = ("waiting", "called")
ALLOCATED_STATUSES = (*ACTIVE_STATUSES, "served")
STATUSES = {*ACTIVE_STATUSES, "served", "no-show", "left"}
NEXT = {"waiting": {"called", "left"}, "called": {"served", "no-show", "left"}}


class RuleError(Exception):
    def __init__(self, status, title, errors=None):
        super().__init__(title)
        self.status, self.title, self.errors = status, title, errors or {}


def valid_id(value):
    return type(value) is int and 1 <= value <= MAX_ID


def validate_ticket(data):
    errors = {}
    name, email, sid = data.get("name"), data.get("email"), data.get("service_id")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 120 or "\x00" in name:
        errors["name"] = "Enter your name (up to 120 characters)."
    if not isinstance(email, str) or len(email.strip().lower()) > 120 or "\x00" in email or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email.strip().lower()):
        errors["email"] = "Enter a valid email address."
    if not valid_id(sid):
        errors["service_id"] = "Choose a valid service ID."
    else:
        s = db.session.get(Service, sid)
        if s is None or not s.is_active:
            errors["service_id"] = "Choose a valid active food event."
    return errors


def lock_service(service_id):
    if not valid_id(service_id):
        raise RuleError(404, "Service not found.")
    s = db.session.scalar(db.select(Service).where(Service.id == service_id)
                          .with_for_update().execution_options(populate_existing=True))
    if s is None:
        raise RuleError(404, "Service not found.")
    return s


def lock_ticket(service_id, *, ticket_id=None, number=None):
    # Caller must hold the service lock before locking a ticket.
    key = Ticket.id == ticket_id if ticket_id is not None else Ticket.ticket_number == number
    t = db.session.scalar(db.select(Ticket).where(Ticket.service_id == service_id, key)
                          .with_for_update().execution_options(populate_existing=True))
    if t is None:
        raise RuleError(404, "Ticket not found.")
    return t


def lock_ticket_by_id(ticket_id):
    if not valid_id(ticket_id):
        raise RuleError(404, "Ticket not found.")
    sid = db.session.scalar(db.select(Ticket.service_id).where(Ticket.id == ticket_id))
    if sid is None:
        raise RuleError(404, "Ticket not found.")
    lock_service(sid)
    return lock_ticket(sid, ticket_id=ticket_id)


def allocated_count(service_id):
    return db.session.scalar(db.select(func.count(Ticket.id)).where(
        Ticket.service_id == service_id, Ticket.status.in_(ALLOCATED_STATUSES)))


def register_ticket(data):
    errors = validate_ticket(data)
    if errors:
        raise RuleError(422, "Invalid ticket.", errors)
    try:
        s = lock_service(data["service_id"])
    except RuleError:
        raise RuleError(422, "Invalid ticket.", {"service_id": "Choose a valid active food event."})
    if not s.is_active:
        raise RuleError(422, "Invalid ticket.", {"service_id": "Choose a valid active food event."})
    now = datetime.now(timezone.utc)
    if now < s.opens_at:
        raise RuleError(409, "This queue has not opened yet.")
    if now >= s.closes_at:
        raise RuleError(409, "This queue has closed.")
    if allocated_count(s.id) >= s.total_portions:
        raise RuleError(409, "No portions are available.")
    email = data["email"].strip().lower()
    db.session.execute(insert(User).values(name=data["name"].strip(), email=email, role="student")
                       .on_conflict_do_nothing(index_elements=["email"]))
    user = db.session.scalar(db.select(User).where(User.email == email))
    existing = db.session.scalar(db.select(Ticket.id).where(Ticket.user_id == user.id,
        Ticket.service_id == s.id, Ticket.status.in_(ACTIVE_STATUSES)))
    if existing is not None:
        raise RuleError(409, "You already have an active ticket for this event.")
    if s.next_ticket_number >= MAX_ID:
        raise RuleError(409, "Ticket numbering limit reached.")
    t = Ticket(user=user, service=s, ticket_number=s.next_ticket_number, status="waiting", created_at=now)
    s.next_ticket_number += 1
    db.session.add(t)
    db.session.flush()
    return t


def change_status(t, new):
    # Calling is handled by queries.call_next, which enforces FIFO.
    if new not in NEXT.get(t.status, set()) or new == "called":
        raise RuleError(409, f"Cannot go from {t.status} to {new}.")
    if new == "no-show" and (t.claim_deadline_at is None or datetime.now(timezone.utc) < t.claim_deadline_at):
        raise RuleError(409, "The student's claiming period has not expired.")
    t.status = new
    return t


def remove_ticket(t):
    if t.status == "served":
        raise RuleError(409, "Served tickets cannot be deleted because their portions were consumed.")
    db.session.delete(t)


EVENT_FIELDS = {"name", "organizer", "location", "food_description", "total_portions",
                "opens_at", "closes_at", "grace_period_minutes", "is_active"}


def validate_service(data, existing=None):
    errors, values = {}, {}
    unknown = set(data) - EVENT_FIELDS
    for key in unknown:
        errors[key] = "Unknown field."
    for key in EVENT_FIELDS:
        if key in data:
            values[key] = data[key]
        elif existing is not None:
            values[key] = getattr(existing, key)
        elif key == "grace_period_minutes":
            values[key] = 5
        elif key == "is_active":
            values[key] = True
        else:
            values[key] = None
    for key, limit in {"name": 120, "organizer": 120, "location": 200, "food_description": 200}.items():
        v = values[key]
        if not isinstance(v, str) or not 1 <= len(v.strip()) <= limit or "\x00" in v:
            errors[key] = f"Enter 1 to {limit} characters."
        else:
            values[key] = v.strip()
    for key, high in (("total_portions", MAX_ID), ("grace_period_minutes", 60)):
        v = values[key]
        if type(v) is not int or not 1 <= v <= high:
            errors[key] = f"Enter an integer from 1 to {high}."
    if type(values["is_active"]) is not bool:
        errors["is_active"] = "Must be true or false."
    for key in ("opens_at", "closes_at"):
        v = values[key]
        try:
            if isinstance(v, str):
                v = datetime.fromisoformat(v.replace("Z", "+00:00"))
            if not isinstance(v, datetime) or v.utcoffset() is None:
                raise ValueError
            values[key] = v
        except (ValueError, OverflowError):
            errors[key] = "Enter an ISO 8601 date and time with timezone."
    if not ({"opens_at", "closes_at"} & errors.keys()) and values["closes_at"] <= values["opens_at"]:
        errors["closes_at"] = "Closing time must be later than opening time."
    if errors:
        raise RuleError(422, "Invalid food event.", errors)
    return values


def save_service(data, service_id=None):
    s = lock_service(service_id) if service_id is not None else None
    values = validate_service(data, s)
    if s is None:
        s = Service(**values)
        db.session.add(s)
    else:
        if values["total_portions"] < allocated_count(s.id):
            raise RuleError(409, "Capacity cannot be lower than allocated portions.")
        for key, value in values.items():
            setattr(s, key, value)
    db.session.flush()
    return s


def remove_service(service_id):
    s = lock_service(service_id)
    if db.session.scalar(db.select(func.count(Ticket.id)).where(Ticket.service_id == s.id)):
        raise RuleError(409, "This event has tickets and cannot be deleted. Turn it off instead.")
    db.session.delete(s)
