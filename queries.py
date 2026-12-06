"""Parameterized SQL queries for BiteLine."""
from datetime import datetime, timedelta, timezone
from sqlalchemy import text
from models import Ticket, db
from operations import lock_service, RuleError

WAITING_LIST = text("""
    SELECT t.id, t.ticket_number, t.user_id, t.service_id,
           u.name AS person, s.name AS service,
           t.status, t.created_at, t.called_at, t.claim_deadline_at,
           t.status = 'waiting' AND t.created_at < now() - (
               SELECT AVG(called_at - created_at)
               FROM tickets WHERE called_at IS NOT NULL
           ) AS waiting_long
    FROM tickets t
    JOIN users u ON u.id = t.user_id
    JOIN services s ON s.id = t.service_id
    WHERE (CAST(:service_id AS integer) IS NULL OR t.service_id = :service_id)
      AND (:include_history OR t.status IN ('waiting', 'called'))
    ORDER BY t.created_at, t.id
""")

POSITION = text("""
    WITH line AS (
        SELECT id,
               ROW_NUMBER() OVER (PARTITION BY service_id ORDER BY created_at, id) AS position,
               COUNT(*) OVER (PARTITION BY service_id) AS in_line
        FROM tickets WHERE status = 'waiting'
    )
    SELECT position, in_line FROM line WHERE id = :ticket_id
""")

DAILY_SUMMARY = text("""
    WITH daily AS (
        SELECT (created_at AT TIME ZONE 'Asia/Manila')::date AS day,
               COUNT(*) AS joined,
               COUNT(*) FILTER (WHERE status = 'served') AS served,
               COUNT(*) FILTER (WHERE status = 'no-show') AS no_show,
               COUNT(*) FILTER (WHERE status = 'left') AS left_queue
        FROM tickets GROUP BY 1
    )
    SELECT day, joined, served, no_show, left_queue,
           ROUND(100.0 * served / joined, 1) AS served_pct
    FROM daily ORDER BY day DESC LIMIT 7
""")

SERVICES_TODAY = text("""
    SELECT s.id, s.name, COUNT(t.id) AS tickets,
           AVG(t.called_at - t.created_at) AS avg_wait
    FROM services s
    LEFT JOIN tickets t ON t.service_id = s.id
        AND (t.created_at AT TIME ZONE 'Asia/Manila')::date
            = (now() AT TIME ZONE 'Asia/Manila')::date
    GROUP BY s.id, s.name ORDER BY tickets DESC, s.name, s.id
""")

FOOD_DISTRIBUTION = text("""
    WITH distribution AS (
        SELECT s.id, s.name, s.total_portions,
               COUNT(t.id) AS joined,
               COUNT(t.id) FILTER (WHERE t.status = 'waiting') AS waiting,
               COUNT(t.id) FILTER (WHERE t.status = 'called') AS called,
               COUNT(t.id) FILTER (WHERE t.status = 'served') AS served,
               COUNT(t.id) FILTER (WHERE t.status = 'no-show') AS no_show,
               COUNT(t.id) FILTER (WHERE t.status = 'left') AS left_queue
        FROM services s LEFT JOIN tickets t ON t.service_id = s.id
        GROUP BY s.id, s.name, s.total_portions
    )
    SELECT *, waiting + called + served AS allocated,
           GREATEST(0, total_portions - waiting - called - served) AS available,
           COALESCE(ROUND(100.0 * served / NULLIF(joined, 0), 1), 0.0) AS collection_pct,
           ROUND(100.0 * served / total_portions, 1) AS distribution_pct
    FROM distribution ORDER BY name, id
""")


def waiting_list(service_id=None, include_history=False):
    return db.session.execute(WAITING_LIST, {"service_id": service_id, "include_history": include_history}).mappings().all()


def queue_position(ticket_id):
    row = db.session.execute(POSITION, {"ticket_id": ticket_id}).first()
    return (row.position, row.in_line) if row else (None, None)


def daily_summary():
    return db.session.execute(DAILY_SUMMARY).mappings().all()


def services_today():
    return db.session.execute(SERVICES_TODAY).mappings().all()


def food_distribution():
    return db.session.execute(FOOD_DISTRIBUTION).mappings().all()


def call_next(service_id, expected_id=None):
    """Lock and call the oldest available ticket; caller commits or rolls back."""
    service = lock_service(service_id)
    stmt = (db.select(Ticket).filter_by(service_id=service_id, status="waiting")
            .order_by(Ticket.created_at, Ticket.id).limit(1)
            .with_for_update(skip_locked=True).execution_options(populate_existing=True))
    t = db.session.scalars(stmt).first()
    if t is None:
        raise RuleError(409, "No one is waiting for this service.")
    if expected_id is not None and t.id != expected_id:
        raise RuleError(409, "Call the earliest waiting ticket first.")
    t.status = "called"
    t.called_at = datetime.now(timezone.utc)
    t.claim_deadline_at = t.called_at + timedelta(minutes=service.grace_period_minutes)
    db.session.flush()
    return t
