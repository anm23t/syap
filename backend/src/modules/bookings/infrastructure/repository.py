from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.models import BookingRow, TripRow
from src.core.database.read import as_trip, count, trip_query
from src.modules.bookings.domain.entities import Booking
from src.modules.trips.domain.entities import Trip


def as_booking(row: BookingRow) -> Booking:
    return Booking(row.id, row.trip_id, row.passenger_id, row.seats)


class BookingRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, booking_id: int, *, lock: bool = False) -> Booking | None:
        query = select(BookingRow).where(
            BookingRow.id == booking_id, BookingRow.cancelled_at.is_(None)
        )
        if lock:
            query = query.with_for_update().execution_options(populate_existing=True)
        row = await self.session.scalar(query)
        return as_booking(row) if row is not None else None

    async def active(self, trip_id: int, passenger_id: int) -> Booking | None:
        row = await self.session.scalar(
            select(BookingRow).where(
                BookingRow.trip_id == trip_id,
                BookingRow.passenger_id == passenger_id,
                BookingRow.cancelled_at.is_(None),
            )
        )
        return as_booking(row) if row is not None else None

    async def create(self, trip_id: int, passenger_id: int, seats: int) -> Booking:
        row = BookingRow(trip_id=trip_id, passenger_id=passenger_id, seats=seats)
        self.session.add(row)
        await self.session.flush()
        return as_booking(row)

    async def update(self, booking_id: int, seats: int) -> Booking:
        query = update(BookingRow).where(BookingRow.id == booking_id).values(seats=seats)
        row = (await self.session.scalars(query.returning(BookingRow))).one()
        return as_booking(row)

    async def cancel(self, booking_id: int) -> None:
        await self.session.execute(
            update(BookingRow).where(BookingRow.id == booking_id).values(cancelled_at=func.now())
        )

    async def cancel_all(self, trip_id: int) -> list[Booking]:
        rows = await self.session.scalars(
            update(BookingRow)
            .where(BookingRow.trip_id == trip_id, BookingRow.cancelled_at.is_(None))
            .values(cancelled_at=func.now())
            .returning(BookingRow)
        )
        return [as_booking(row) for row in rows]

    async def mine(
        self, passenger_id: int, offset: int, limit: int
    ) -> tuple[list[tuple[Booking, Trip]], int]:
        query = (
            trip_query.add_columns(BookingRow)
            .join(BookingRow, BookingRow.trip_id == TripRow.id)
            .where(
                BookingRow.passenger_id == passenger_id,
                BookingRow.cancelled_at.is_(None),
                TripRow.departure > func.now(),
            )
        )
        total = await count(self.session, query)
        rows = await self.session.execute(
            query.order_by(TripRow.departure, TripRow.id).offset(offset).limit(limit)
        )
        return [
            (as_booking(booking), as_trip(trip, name, remaining))
            for trip, name, remaining, booking in rows
        ], total
