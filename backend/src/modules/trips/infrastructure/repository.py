from dataclasses import asdict

from sqlalchemy import Time, cast, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.models import LocationRow, TripRow
from src.core.database.read import as_trip, available, count, trip_query
from src.modules.trips.application.interfaces import Search
from src.modules.trips.domain.entities import CITY, Location, Trip, TripData


class TripRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(self, trip_id: int, *, lock: bool = False) -> Trip | None:
        if lock:
            # При READ COMMITTED подсчёт мест должен видеть бронь, из-за которой
            # запрос ждал блокировки. Для этого нужен новый снимок после FOR UPDATE.
            await self.session.execute(
                select(TripRow.id).where(TripRow.id == trip_id).with_for_update()
            )
        row = (await self.session.execute(trip_query.where(TripRow.id == trip_id))).one_or_none()
        return as_trip(*row) if row is not None else None

    async def locations(self) -> list[Location]:
        rows = await self.session.scalars(select(LocationRow).order_by(LocationRow.name))
        return [Location(row.name, row.district, row.address) for row in rows]

    async def search(self, criteria: Search, offset: int, limit: int) -> tuple[list[Trip], int]:
        query = trip_query.where(TripRow.departure > func.now(), available >= criteria.seats)
        for column, location in (
            (TripRow.origin, criteria.origin),
            (TripRow.destination, criteria.destination),
        ):
            if location:
                matches = select(LocationRow.name).where(
                    (func.lower(LocationRow.name) == location.lower())
                    | (func.lower(LocationRow.district) == location.lower())
                )
                query = query.where(column.in_(matches))

        if criteria.driver_id is not None:
            query = query.where(TripRow.driver_id == criteria.driver_id)
        if criteria.start is not None:
            query = query.where(TripRow.departure >= criteria.start)
        if criteria.end is not None:
            query = query.where(TripRow.departure < criteria.end)
        if criteria.min_price is not None:
            query = query.where(TripRow.price >= criteria.min_price)
        if criteria.max_price is not None:
            query = query.where(TripRow.price <= criteria.max_price)
        local_time = cast(func.timezone(CITY.key, TripRow.departure), Time)
        if criteria.after is not None:
            query = query.where(local_time >= criteria.after)
        if criteria.before is not None:
            query = query.where(local_time < criteria.before)

        total = await count(self.session, query)
        if criteria.sort == "price":
            query = query.order_by(TripRow.price)
        query = query.order_by(TripRow.departure, TripRow.id).offset(offset).limit(limit)
        rows = await self.session.execute(query)
        return [as_trip(*row) for row in rows], total

    async def create(self, driver_id: int, data: TripData) -> Trip:
        row = TripRow(driver_id=driver_id, **asdict(data))
        self.session.add(row)
        await self.session.flush()
        trip = await self.get(row.id)
        assert trip is not None
        return trip

    async def update(self, trip_id: int, data: TripData) -> Trip:
        await self.session.execute(
            update(TripRow).where(TripRow.id == trip_id).values(**asdict(data))
        )
        trip = await self.get(trip_id)
        assert trip is not None
        return trip

    async def cancel(self, trip_id: int) -> None:
        await self.session.execute(
            update(TripRow).where(TripRow.id == trip_id).values(cancelled_at=func.now())
        )
