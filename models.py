from datetime import datetime

from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

db = SQLAlchemy()


class User(db.Model):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(
        Identity(always=True), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(120))
    email: Mapped[str] = mapped_column(
        String(120), unique=True
    )
    role: Mapped[str] = mapped_column(
        String(20),
        default="student",
        server_default="student",
    )

    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="user",
        passive_deletes="all",
    )

    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0",
            name="ck_users_name",
        ),
        CheckConstraint(
            "email = lower(trim(email)) AND length(email) > 0",
            name="ck_users_email_normalized",
        ),
        CheckConstraint(
            r"email ~ '^[^[:space:]@]+@[^[:space:]@]+\.[^[:space:]@]+$'",
            name="ck_users_email_format",
        ),
        CheckConstraint(
            "role IN ('student', 'staff')",
            name="ck_users_role",
        ),
    )


class Service(db.Model):
    __tablename__ = "services"

    id: Mapped[int] = mapped_column(
        Identity(always=True), primary_key=True
    )
    name: Mapped[str] = mapped_column(String(120))
    organizer: Mapped[str] = mapped_column(String(120))
    location: Mapped[str] = mapped_column(String(200))
    food_description: Mapped[str] = mapped_column(Text)

    total_portions: Mapped[int] = mapped_column()

    opens_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )
    closes_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True)
    )

    grace_period_minutes: Mapped[int] = mapped_column(
        default=5,
        server_default=text("5"),
    )
    next_ticket_number: Mapped[int] = mapped_column(
        default=1,
        server_default=text("1"),
    )

    # is_active will be introduced in Part 9
    # through the second migration.

    tickets: Mapped[list["Ticket"]] = relationship(
        back_populates="service",
        passive_deletes="all",
    )

    __table_args__ = (
        CheckConstraint(
            "length(trim(name)) > 0",
            name="ck_services_name",
        ),
        CheckConstraint(
            "length(trim(organizer)) > 0",
            name="ck_services_organizer",
        ),
        CheckConstraint(
            "length(trim(location)) > 0",
            name="ck_services_location",
        ),
        CheckConstraint(
            "length(trim(food_description)) > 0",
            name="ck_services_food_description",
        ),
        CheckConstraint(
            "total_portions > 0",
            name="ck_services_total_portions",
        ),
        CheckConstraint(
            "closes_at > opens_at",
            name="ck_services_schedule",
        ),
        CheckConstraint(
            "grace_period_minutes BETWEEN 1 AND 60",
            name="ck_services_grace_period",
        ),
        CheckConstraint(
            "next_ticket_number > 0",
            name="ck_services_next_ticket_number",
        ),
    )


class Ticket(db.Model):
    __tablename__ = "tickets"

    id: Mapped[int] = mapped_column(
        Identity(always=True), primary_key=True
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT")
    )
    service_id: Mapped[int] = mapped_column(
        ForeignKey("services.id", ondelete="RESTRICT")
    )

    ticket_number: Mapped[int] = mapped_column()

    status: Mapped[str] = mapped_column(
        String(20),
        default="waiting",
        server_default="waiting",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
    )
    called_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )
    claim_deadline_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True)
    )

    user: Mapped["User"] = relationship(
        back_populates="tickets"
    )
    service: Mapped["Service"] = relationship(
        back_populates="tickets"
    )

    __table_args__ = (
        UniqueConstraint(
            "service_id",
            "ticket_number",
            name="uq_tickets_service_number",
        ),
        CheckConstraint(
            "ticket_number > 0",
            name="ck_tickets_number",
        ),
        CheckConstraint(
            "status IN ('waiting', 'called', 'served', 'no-show', 'left')",
            name="ck_tickets_status",
        ),
        CheckConstraint(
            "called_at >= created_at",
            name="ck_tickets_called_at",
        ),
        CheckConstraint(
            "claim_deadline_at > called_at",
            name="ck_tickets_claim_deadline",
        ),
        CheckConstraint(
            "(called_at IS NULL) = (claim_deadline_at IS NULL)",
            name="ck_tickets_call_timestamps",
        ),
        CheckConstraint(
            "status NOT IN ('called', 'served', 'no-show') "
            "OR called_at IS NOT NULL",
            name="ck_tickets_called_status",
        ),
        CheckConstraint(
            "status <> 'waiting' OR called_at IS NULL",
            name="ck_tickets_waiting_status",
        ),
        Index(
            "uq_ticket_user_service_active",
            "user_id",
            "service_id",
            unique=True,
            postgresql_where=text(
                "status IN ('waiting', 'called')"
            ),
        ),
    )
