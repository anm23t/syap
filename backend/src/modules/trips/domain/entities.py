from dataclasses import dataclass
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from src.shared.domain.events import Event
from src.shared.exceptions import Problem

CITY = ZoneInfo("Asia/Vladivostok")


@dataclass(frozen=True)
class Location:
    name: str
    district: str
    address: str


@dataclass(frozen=True)
class TripData:
    origin: str
    destination: str
    departure: datetime
    capacity: int
    price: int

    def validate(self, locations: list[Location]) -> None:
        names = {location.name for location in locations}
        if self.origin not in names or self.destination not in names:
            raise Problem(422, "UNKNOWN_LOCATION", "Выберите точки из справочника Владивостока")
        if self.origin == self.destination:
            raise Problem(422, "SAME_LOCATION", "Выберите две разные точки")
        if not 1 <= self.capacity <= 8 or not 0 <= self.price <= 100_000:
            raise Problem(422, "INVALID_TRIP", "Проверьте цену и число мест")
        check_departure(self.departure)


def check_departure(departure: datetime) -> None:
    if departure.utcoffset() is None:
        raise Problem(422, "TIMEZONE_REQUIRED", "Укажите часовой пояс")
    if departure <= datetime.now(UTC):
        raise Problem(409, "TRIP_DEPARTED", "Время отправления уже прошло")


@dataclass(frozen=True)
class Trip:
    id: int
    driver_id: int
    driver_name: str
    origin: str
    destination: str
    departure: datetime
    capacity: int
    price: int
    available: int

    def event(self, kind: str, delta: int = 0) -> Event:
        return Event(kind, self.id, self.origin, self.destination, delta)

    def check_driver(self, user_id: int) -> None:
        if self.driver_id != user_id:
            raise Problem(403, "NOT_DRIVER", "Только водитель может изменить поездку")
        check_departure(self.departure)

    def check_seats(self, requested: int, previous: int = 0) -> None:
        if requested < 1:
            raise Problem(422, "INVALID_SEATS", "Укажите число мест")
        if requested > self.available + previous:
            raise Problem(409, "NO_AVAILABLE_SEATS", "Не хватает свободных мест")

    def check_change(self, data: TripData) -> None:
        reserved = self.capacity - self.available
        if data.capacity < reserved:
            raise Problem(409, "NO_AVAILABLE_SEATS", "Уже забронировано больше мест")
        if reserved and (self.origin, self.destination, self.departure, self.price) != (
            data.origin,
            data.destination,
            data.departure,
            data.price,
        ):
            raise Problem(409, "TRIP_LOCKED", "При наличии броней можно менять только число мест")
