from dataclasses import dataclass
from datetime import datetime, time
from typing import Protocol

from src.modules.trips.domain.entities import Location, Trip, TripData


@dataclass(frozen=True)
class Search:
    origin: str | None = None
    destination: str | None = None
    start: datetime | None = None
    end: datetime | None = None
    seats: int = 1
    driver_id: int | None = None
    min_price: int | None = None
    max_price: int | None = None
    after: time | None = None
    before: time | None = None
    sort: str = "departure"


class TripRepository(Protocol):
    async def get(self, trip_id: int, *, lock: bool = False) -> Trip | None: ...
    async def locations(self) -> list[Location]: ...
    async def search(self, criteria: Search, offset: int, limit: int) -> tuple[list[Trip], int]: ...
    async def create(self, driver_id: int, data: TripData) -> Trip: ...
    async def update(self, trip_id: int, data: TripData) -> Trip: ...
    async def cancel(self, trip_id: int) -> None: ...
