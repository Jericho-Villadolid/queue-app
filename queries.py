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


def waiting_list(service_id=None, include_history=False):
    return db.session.execute(WAITING_LIST, {
        "service_id": service_id,
        "include_history": include_history
    }).mappings().all()