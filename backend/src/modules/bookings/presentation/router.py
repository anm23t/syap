from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from src.core.dependencies import Actor, Uow
from src.core.http import Identifier, Page, Paging
from src.modules.bookings.application.use_cases import Book, ChangeBooking, MyBookings
from src.modules.bookings.domain.entities import Booking
from src.modules.trips.presentation.schemas import TripView

router = APIRouter(tags=["Бронирования"])


class Reservation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    seats: int = Field(strict=True, ge=1, le=8)


class BookingInput(Reservation):
    trip_id: int = Field(strict=True, gt=0, le=2**63 - 1)


class BookedTrip(TripView):
    booking_id: int
    seats: int


@router.get("/bookings")
async def bookings(actor: Actor, uow: Uow, paging: Paging) -> Page[BookedTrip]:
    records, total = await MyBookings(uow).execute(actor.id, paging.offset, paging.limit)
    return Page[BookedTrip](
        items=[
            BookedTrip(
                **TripView.from_trip(trip, booking.seats).model_dump(),
                booking_id=booking.id,
                seats=booking.seats,
            )
            for booking, trip in records
        ],
        meta=paging.meta(total),
    )


@router.post("/bookings", status_code=201)
async def book(data: BookingInput, actor: Actor, uow: Uow) -> Booking:
    return await Book(uow).execute(actor.id, data.trip_id, data.seats)


@router.patch("/bookings/{booking_id}")
async def change_seats(
    booking_id: Identifier, data: Reservation, actor: Actor, uow: Uow
) -> Booking:
    result = await ChangeBooking(uow).execute(actor.id, booking_id, data.seats)
    assert result is not None
    return result


@router.delete("/bookings/{booking_id}", status_code=204)
async def cancel_booking(booking_id: Identifier, actor: Actor, uow: Uow) -> None:
    await ChangeBooking(uow).execute(actor.id, booking_id, None)
