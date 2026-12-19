from datetime import date, time
from typing import Annotated, Literal

from fastapi import APIRouter, Query

from src.core.dependencies import Actor, Uow
from src.core.http import Identifier, Page, Paging
from src.modules.trips.application.interfaces import Search
from src.modules.trips.application.use_cases import (
    CancelTrip,
    CreateTrip,
    EditTrip,
    GetTrip,
    ListLocations,
    SearchTrips,
    day_bounds,
)
from src.modules.trips.domain.entities import Location
from src.modules.trips.presentation.schemas import TripInput, TripView
from src.shared.exceptions import Problem

router = APIRouter(tags=["Поездки"])
Filter = Annotated[str | None, Query(max_length=60, description="Точка или район Владивостока")]
Price = Annotated[int | None, Query(ge=0, le=100000)]


@router.get("/locations", summary="Справочник мест встречи")
async def locations(uow: Uow, paging: Paging) -> Page[Location]:
    points = await ListLocations(uow).execute()
    return Page[Location](
        items=points[paging.offset : paging.offset + paging.limit], meta=paging.meta(len(points))
    )


async def search_page(uow: Uow, paging: Paging, criteria: Search) -> Page[TripView]:
    rows, total = await SearchTrips(uow).execute(criteria, paging.offset, paging.limit)
    return Page[TripView](
        items=[TripView.from_trip(row, criteria.seats or 1) for row in rows],
        meta=paging.meta(total),
    )


@router.get("/trips", summary="Поиск свободных мест по Владивостоку")
async def search_trips(
    uow: Uow,
    paging: Paging,
    origin: Filter = None,
    destination: Filter = None,
    day: date | None = None,
    seats: int = Query(1, ge=1, le=8),
    min_price: Price = None,
    max_price: Price = None,
    after: time | None = None,
    before: time | None = None,
    sort: Literal["departure", "price"] = "departure",
) -> Page[TripView]:
    """День и интервал [after, before) указываются по местному времени без смещения."""
    if any(t and t.tzinfo for t in (after, before)):
        raise Problem(422, "INVALID_INTERVAL", "Укажите местное время Владивостока без смещения")
    start, end = day_bounds(day) if day else (None, None)
    criteria = Search(
        origin=origin.strip() if origin else None,
        destination=destination.strip() if destination else None,
        start=start,
        end=end,
        seats=seats,
        min_price=min_price,
        max_price=max_price,
        after=after,
        before=before,
        sort=sort,
    )
    return await search_page(uow, paging, criteria)


@router.get("/me/trips", summary="Мои предстоящие поездки за рулём")
async def driver_trips(actor: Actor, uow: Uow, paging: Paging) -> Page[TripView]:
    return await search_page(uow, paging, Search(driver_id=actor.id, seats=0))


@router.get("/trips/{trip_id}")
async def trip_details(trip_id: Identifier, uow: Uow) -> TripView:
    return TripView.from_trip(await GetTrip(uow).execute(trip_id))


@router.post("/trips", status_code=201)
async def create_trip(data: TripInput, actor: Actor, uow: Uow) -> TripView:
    return TripView.from_trip(await CreateTrip(uow).execute(actor.id, data.to_domain()))


@router.put("/trips/{trip_id}")
async def edit_trip(trip_id: Identifier, data: TripInput, actor: Actor, uow: Uow) -> TripView:
    return TripView.from_trip(await EditTrip(uow).execute(actor.id, trip_id, data.to_domain()))


@router.delete("/trips/{trip_id}", status_code=204)
async def cancel_trip(trip_id: Identifier, actor: Actor, uow: Uow) -> None:
    await CancelTrip(uow).execute(actor.id, trip_id)
