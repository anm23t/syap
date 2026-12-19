"""D0–D2. Схема для отдельной БД приложения и точки Владивостока."""

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB

revision = "0001_vladivostok"
down_revision = None


def primary_key() -> sa.Column:
    return sa.Column("id", sa.BigInteger, sa.Identity(always=True), primary_key=True)


def timestamp(name: str) -> sa.Column:
    return sa.Column(name, sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now())


def upgrade() -> None:
    op.create_table(
        "users",
        primary_key(),
        sa.Column("login", sa.String(32), nullable=False, unique=True),
        sa.Column("name", sa.String(50), nullable=False),
        sa.Column("password_hash", sa.Text),
        timestamp("created_at"),
        sa.CheckConstraint("login = lower(login)"),
        sa.CheckConstraint("length(trim(name)) > 0"),
    )
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.CHAR(64), primary_key=True),
        sa.Column(
            "user_id", sa.BigInteger, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    locations = op.create_table(
        "locations",
        sa.Column("name", sa.String(60), primary_key=True),
        sa.Column("district", sa.String(60), nullable=False),
        sa.Column("address", sa.Text, nullable=False),
    )
    op.bulk_insert(
        locations,
        [
            {"name": "Ж/д вокзал", "district": "Центр", "address": "ул. Алеутская, 2"},
            {"name": "Кампус ДВФУ", "district": "Остров Русский", "address": "пос. Аякс, 10"},
            {
                "name": "Семёновская",
                "district": "Центр",
                "address": "остановка «Семёновская», ул. Алеутская",
            },
        ],
    )
    op.create_table(
        "trips",
        primary_key(),
        sa.Column("driver_id", sa.BigInteger, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("origin", sa.String(60), sa.ForeignKey("locations.name"), nullable=False),
        sa.Column("destination", sa.String(60), sa.ForeignKey("locations.name"), nullable=False),
        sa.Column("departure", sa.DateTime(timezone=True), nullable=False),
        sa.Column("capacity", sa.SmallInteger, nullable=False),
        sa.Column("price", sa.Integer, nullable=False),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("origin <> destination"),
        sa.CheckConstraint("capacity BETWEEN 1 AND 8"),
        sa.CheckConstraint("price BETWEEN 0 AND 100000"),
    )
    op.create_table(
        "bookings",
        primary_key(),
        sa.Column("trip_id", sa.BigInteger, sa.ForeignKey("trips.id"), nullable=False),
        sa.Column("passenger_id", sa.BigInteger, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("seats", sa.SmallInteger, nullable=False),
        timestamp("created_at"),
        sa.Column("cancelled_at", sa.DateTime(timezone=True)),
        sa.CheckConstraint("seats BETWEEN 1 AND 8"),
    )
    active = sa.text("cancelled_at IS NULL")
    op.create_index(
        "one_active_booking",
        "bookings",
        ["trip_id", "passenger_id"],
        unique=True,
        postgresql_where=active,
    )
    op.create_index("passenger_bookings", "bookings", ["passenger_id"], postgresql_where=active)
    # Ускоряет диапазон по местному дню и стабильную выдачу без отменённых поездок.
    op.create_index("upcoming_trips", "trips", ["departure", "id"], postgresql_where=active)
    op.create_table(
        "outbox",
        primary_key(),
        sa.Column("event_id", sa.Uuid, unique=True, nullable=False),
        sa.Column("payload", JSONB, nullable=False),
        sa.Column("sent_at", sa.DateTime(timezone=True)),
    )
    op.create_index("pending_events", "outbox", ["id"], postgresql_where=sa.text("sent_at IS NULL"))
    op.create_table(
        "analytics_inbox",
        sa.Column("event_id", sa.Uuid, primary_key=True),
        sa.Column("payload", JSONB, nullable=False),
        timestamp("received_at"),
    )


def downgrade() -> None:
    for table in (
        "analytics_inbox",
        "outbox",
        "bookings",
        "trips",
        "locations",
        "sessions",
        "users",
    ):
        op.drop_table(table)
