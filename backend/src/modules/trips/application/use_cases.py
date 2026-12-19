from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

from src.modules.trips.application.interfaces import Search
from src.modules.trips.domain.entities import CITY, Location, Trip, TripData
from src.shared.application.uow import UnitOfWork
from src.shared.exceptions import Problem


def day_bounds(day: date) -> tuple[datetime, datetime]:
    if day in (date.min, date.max):
        raise Problem(422, "INVALID_DATE", "Недопустимая дата")
    start = datetime.combine(day, time.min, tzinfo=CITY)
    return start, start + timedelta(days=1)


async def require_trip(uow: UnitOfWork, trip_id: int, *, lock: bool = False) -> Trip:
    trip = await uow.trips.get(trip_id, lock=lock)
    if not trip:
        raise Problem(404, "TRIP_NOT_FOUND", "Поездка не найдена или отменена")
    return trip


@dataclass
class ListLocations:
    uow: UnitOfWork

    async def execute(self) -> list[Location]:
        async with self.uow:
            return await self.uow.trips.locations()


@dataclass
class SearchTrips:
    uow: UnitOfWork

    async def execute(self, criteria: Search, offset: int, limit: int) -> tuple[list[Trip], int]:
        if (
            criteria.min_price is not None
            and criteria.max_price is not None
            and criteria.min_price > criteria.max_price
        ):
            raise Problem(422, "INVALID_PRICE_RANGE", "Минимальная цена выше максимальной")
        if criteria.after and criteria.before and criteria.after >= criteria.before:
            raise Problem(422, "INVALID_INTERVAL", "Проверьте интервал времени")
        async with self.uow:
            return await self.uow.trips.search(criteria, offset, limit)


@dataclass
class GetTrip:
    uow: UnitOfWork

    async def execute(self, trip_id: int) -> Trip:
        async with self.uow:
            return await require_trip(self.uow, trip_id)


@dataclass
class CreateTrip:
    uow: UnitOfWork

    async def execute(self, driver_id: int, data: TripData) -> Trip:
        async with self.uow:
            data.validate(await self.uow.trips.locations())
            trip = await self.uow.trips.create(driver_id, data)
            await self.uow.emit(trip.event("trip.created"))
            await self.uow.commit()
            return trip


@dataclass
class EditTrip:
    uow: UnitOfWork

    async def execute(self, driver_id: int, trip_id: int, data: TripData) -> Trip:
        async with self.uow:
            trip = await require_trip(self.uow, trip_id, lock=True)
            trip.check_driver(driver_id)
            data.validate(await self.uow.trips.locations())
            trip.check_change(data)
            updated = await self.uow.trips.update(trip_id, data)
            await self.uow.emit(updated.event("trip.updated"))
            await self.uow.commit()
            return updated


@dataclass
class CancelTrip:
    uow: UnitOfWork

    async def execute(self, driver_id: int, trip_id: int) -> None:
        async with self.uow:
            trip = await require_trip(self.uow, trip_id, lock=True)
            trip.check_driver(driver_id)
            for booking in await self.uow.bookings.cancel_all(trip_id):
                await self.uow.emit(trip.event("booking.cancelled", -booking.seats))
            await self.uow.trips.cancel(trip_id)
            await self.uow.emit(trip.event("trip.cancelled"))
            await self.uow.commit()
