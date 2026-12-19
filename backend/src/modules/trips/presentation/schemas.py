from datetime import datetime
from typing import Annotated

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints

from src.modules.trips.domain.entities import CITY, Trip, TripData

Point = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]


class TripInput(BaseModel):
    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "example": {
                "origin": "Ж/д вокзал",
                "destination": "Кампус ДВФУ",
                "departure": "2030-01-15T08:30:00+10:00",
                "capacity": 3,
                "price": 250,
            }
        },
    )
    origin: Point
    destination: Point
    departure: AwareDatetime
    capacity: int = Field(strict=True, ge=1, le=8)
    price: int = Field(strict=True, ge=0, le=100000)

    def to_domain(self) -> TripData:
        return TripData(**self.model_dump())


class TripView(BaseModel):
    id: int
    driver_id: int
    driver_name: str
    origin: str
    destination: str
    departure: datetime
    capacity: int
    price: int
    available: int
    total_price: int

    @classmethod
    def from_trip(cls, trip: Trip, seats: int = 1) -> TripView:
        first, *rest = trip.driver_name.split()
        name = f"{first} {rest[-1][0]}." if rest else first
        return cls(
            id=trip.id,
            driver_id=trip.driver_id,
            driver_name=name,
            origin=trip.origin,
            destination=trip.destination,
            departure=trip.departure.astimezone(CITY),
            capacity=trip.capacity,
            price=trip.price,
            available=trip.available,
            total_price=trip.price * seats,
        )
