"""Общая проекция поездки для выдачи поиска и кабинета пассажира."""

from sqlalchemy import Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.models import BookingRow, TripRow, UserRow
from src.modules.trips.domain.entities import Trip

taken = (
    select(func.coalesce(func.sum(BookingRow.seats), 0))
    .where(BookingRow.trip_id == TripRow.id, BookingRow.cancelled_at.is_(None))
    .correlate(TripRow)
    .scalar_subquery()
)
available = (TripRow.capacity - taken).label("available")
trip_query = (
    select(TripRow, UserRow.name, available)
    .join(UserRow, TripRow.driver_id == UserRow.id)
    .where(TripRow.cancelled_at.is_(None))
    .execution_options(populate_existing=True)
)


def as_trip(row: TripRow, driver_name: str, remaining: int) -> Trip:
    return Trip(
        row.id,
        row.driver_id,
        driver_name,
        row.origin,
        row.destination,
        row.departure,
        row.capacity,
        row.price,
        remaining,
    )


async def count(session: AsyncSession, query: Select) -> int:
    return await session.scalar(select(func.count()).select_from(query.subquery())) or 0
