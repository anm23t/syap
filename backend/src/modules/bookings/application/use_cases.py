"""Сохраняем мгновенное бронирование прототипа до перехода на статусы B4."""

from dataclasses import dataclass

from src.modules.bookings.domain.entities import Booking
from src.modules.trips.application.use_cases import require_trip
from src.modules.trips.domain.entities import Trip, check_departure
from src.shared.application.uow import UnitOfWork
from src.shared.exceptions import Problem


@dataclass
class Book:
    uow: UnitOfWork

    async def execute(self, passenger_id: int, trip_id: int, seats: int) -> Booking:
        async with self.uow:
            trip = await require_trip(self.uow, trip_id, lock=True)
            check_departure(trip.departure)
            if trip.driver_id == passenger_id:
                raise Problem(409, "OWN_TRIP", "Водитель не может забронировать свою поездку")
            if await self.uow.bookings.active(trip_id, passenger_id):
                raise Problem(409, "ALREADY_BOOKED", "У вас уже есть бронь на эту поездку")
            trip.check_seats(seats)
            booking = await self.uow.bookings.create(trip_id, passenger_id, seats)
            await self.uow.emit(trip.event("booking.created", seats))
            await self.uow.commit()
            return booking


@dataclass
class ChangeBooking:
    uow: UnitOfWork

    async def execute(
        self, passenger_id: int, booking_id: int, seats: int | None
    ) -> Booking | None:
        async with self.uow:
            repo = self.uow.bookings
            ref = await repo.get(booking_id)
            if not ref:
                raise Problem(404, "BOOKING_NOT_FOUND", "Активная бронь не найдена")
            ref.check_owner(passenger_id)
            trip = await require_trip(self.uow, ref.trip_id, lock=True)
            booking = await repo.get(booking_id, lock=True)
            if not booking:
                raise Problem(404, "BOOKING_NOT_FOUND", "Бронь уже отменена")
            booking.check_owner(passenger_id)
            check_departure(trip.departure)
            if seats is None:
                await repo.cancel(booking_id)
                await self.uow.emit(trip.event("booking.cancelled", -booking.seats))
                result = None
            else:
                trip.check_seats(seats, booking.seats)
                if seats == booking.seats:
                    return booking
                result = await repo.update(booking_id, seats)
                await self.uow.emit(trip.event("booking.updated", seats - booking.seats))
            await self.uow.commit()
            return result


@dataclass
class MyBookings:
    uow: UnitOfWork

    async def execute(
        self, passenger_id: int, offset: int, limit: int
    ) -> tuple[list[tuple[Booking, Trip]], int]:
        async with self.uow:
            return await self.uow.bookings.mine(passenger_id, offset, limit)
