
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Float, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(
            "role IN ('user', 'admin')",
            name="check_user_role",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
        nullable=False,
    )

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    role: Mapped[str] = mapped_column(
        String(10),
        default="user",
        nullable=False,
    )


class Event(Base):
    __tablename__ = "events"

    __table_args__ = (
        CheckConstraint(
            "total_tickets >= 1",
            name="check_event_total_tickets",
        ),
        CheckConstraint(
            "available_tickets >= 0",
            name="check_event_available_tickets",
        ),
        CheckConstraint(
            "available_tickets <= total_tickets",
            name="check_event_ticket_capacity",
        ),
        CheckConstraint(
            "price >= 0",
            name="check_event_price",
        ),
    )

    id: Mapped[int] = mapped_column(
        primary_key=True,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    description: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )

    date: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
    )

    venue: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    total_tickets: Mapped[int] = mapped_column(
        nullable=False,
    )

    available_tickets: Mapped[int] = mapped_column(
        nullable=False,
    )

    price: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )
