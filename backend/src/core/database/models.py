"""Общие метаданные PostgreSQL для Alembic и адаптеров хранения."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from sqlalchemy import (
    CHAR,
    BigInteger,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Identity,
    Index,
    SmallInteger,
    String,
    Text,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


IdentityKey = Annotated[int, mapped_column(BigInteger, Identity(always=True), primary_key=True)]
Created = Annotated[datetime, mapped_column(DateTime(timezone=True), server_default=func.now())]
Instant = Annotated[datetime, mapped_column(DateTime(timezone=True))]


class UserRow(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("login = lower(login)"),
        CheckConstraint("length(trim(name)) > 0"),
    )

    id: Mapped[IdentityKey]
    login: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(50))
    password_hash: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[Created]


class SessionRow(Base):
    __tablename__ = "sessions"

    token_hash: Mapped[str] = mapped_column(CHAR(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[Instant]


class LocationRow(Base):
    __tablename__ = "locations"

    name: Mapped[str] = mapped_column(String(60), primary_key=True)
    district: Mapped[str] = mapped_column(String(60))
    address: Mapped[str] = mapped_column(Text)


class TripRow(Base):
    __tablename__ = "trips"
    __table_args__ = (
        CheckConstraint("origin <> destination"),
        CheckConstraint("capacity BETWEEN 1 AND 8"),
        CheckConstraint("price BETWEEN 0 AND 100000"),
        Index("upcoming_trips", "departure", "id", postgresql_where=text("cancelled_at IS NULL")),
    )

    id: Mapped[IdentityKey]
    driver_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    origin: Mapped[str] = mapped_column(ForeignKey("locations.name"))
    destination: Mapped[str] = mapped_column(ForeignKey("locations.name"))
    departure: Mapped[Instant]
    capacity: Mapped[int] = mapped_column(SmallInteger)
    price: Mapped[int]
    cancelled_at: Mapped[Instant | None]


class BookingRow(Base):
    __tablename__ = "bookings"
    __table_args__ = (
        CheckConstraint("seats BETWEEN 1 AND 8"),
        Index(
            "one_active_booking",
            "trip_id",
            "passenger_id",
            unique=True,
            postgresql_where=text("cancelled_at IS NULL"),
        ),
        Index("passenger_bookings", "passenger_id", postgresql_where=text("cancelled_at IS NULL")),
    )

    id: Mapped[IdentityKey]
    trip_id: Mapped[int] = mapped_column(ForeignKey("trips.id"))
    passenger_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    seats: Mapped[int] = mapped_column(SmallInteger)
    created_at: Mapped[Created]
    cancelled_at: Mapped[Instant | None]


class OutboxRow(Base):
    __tablename__ = "outbox"
    __table_args__ = (Index("pending_events", "id", postgresql_where=text("sent_at IS NULL")),)

    id: Mapped[IdentityKey]
    event_id: Mapped[UUID] = mapped_column(unique=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    sent_at: Mapped[Instant | None]


class InboxRow(Base):
    __tablename__ = "analytics_inbox"

    event_id: Mapped[UUID] = mapped_column(primary_key=True)
    payload: Mapped[dict[str, Any]] = mapped_column(JSONB)
    received_at: Mapped[Created]
