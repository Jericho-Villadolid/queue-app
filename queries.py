"""Parameterized SQL queries for BiteLine."""
from sqlalchemy import text
from models import db

WAITING_LIST = text("""
    SELECT t.id, t.ticket_number, t.user_id, t.service_id,
           u.name AS person, s.name AS service,
           t.status, t.created_at, t.called_at, t.claim_deadline_at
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
        FROM tickets
        WHERE status = 'waiting'
    )
    SELECT position, in_line FROM line WHERE id = :ticket_id
""")


def waiting_list(service_id=None, include_history=False):
    return db.session.execute(WAITING_LIST, {
        "service_id": service_id, "include_history": include_history
    }).mappings().all()


def queue_position(ticket_id):
    """Return position and total waiting, or (None, None)."""
    row = db.session.execute(POSITION, {"ticket_id": ticket_id}).first()
    return (row.position, row.in_line) if row else (None, None)