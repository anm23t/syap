from typing import Annotated, Literal
from uuid import UUID

from pydantic import (
    AwareDatetime, BaseModel, ConfigDict, Field, StringConstraints,
    field_validator, model_validator,
)


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Credentials(Input):
    login: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-zA-Z0-9_]{3,32}$")]
    password: str = Field(min_length=8, max_length=128)


class Registration(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]


class Reservation(Input):
    seats: int = Field(strict=True, ge=1, le=8)


class Booking(Reservation):
    trip_id: int = Field(strict=True, gt=0, le=2**63 - 1)


City = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=60)]


class Route(Input):
    origin: City
    destination: City

    @field_validator("origin", "destination", mode="before")
    @classmethod
    def clean_city(cls, value):
        if isinstance(value, str):
            return " ".join(value.split())
        return value

    @model_validator(mode="after")
    def check_route(self):
        if self.origin.casefold() == self.destination.casefold():
            raise ValueError("Города отправления и прибытия должны отличаться")
        return self


class Trip(Route):
    departure: AwareDatetime
    capacity: int = Field(strict=True, ge=1, le=8)
    price: int = Field(strict=True, ge=0, le=100_000)


class Event(Route):
    event_id: UUID
    kind: Literal["trip.created", "trip.updated", "trip.cancelled",
                  "booking.created", "booking.updated", "booking.cancelled"]
    occurred_at: AwareDatetime
    trip_id: int = Field(gt=0)
    seats_delta: int = Field(strict=True, ge=-8, le=8)
