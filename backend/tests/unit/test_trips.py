from datetime import UTC, date, datetime, timedelta

import pytest

from src.modules.trips.application.use_cases import day_bounds
from src.modules.trips.domain.entities import Location, Trip, TripData
from src.shared.exceptions import Problem


def test_midnight_is_previous_day_in_utc():
    start, end = day_bounds(date(2030, 1, 1))
    assert start.astimezone(UTC) == datetime(2029, 12, 31, 14, tzinfo=UTC)
    assert end.astimezone(UTC) == datetime(2030, 1, 1, 14, tzinfo=UTC)


@pytest.mark.parametrize(
    "destination,code", [("Москва", "UNKNOWN_LOCATION"), ("Ж/д вокзал", "SAME_LOCATION")]
)
def test_location_catalog(destination, code):
    trip = TripData("Ж/д вокзал", destination, datetime.now(UTC) + timedelta(hours=1), 3, 200)
    with pytest.raises(Problem) as ex:
        trip.validate([Location("Ж/д вокзал", "Центр", "ул. Алеутская, 2")])
    assert ex.value.code == code


def test_cannot_reuse_someone_elses_seats():
    trip = Trip(
        1, 1, "Анна", "Ж/д вокзал", "Кампус ДВФУ", datetime.now(UTC) + timedelta(days=1), 4, 0, 1
    )
    trip.check_seats(3, previous=2)
    with pytest.raises(Problem) as ex:
        trip.check_seats(4, previous=2)
    assert ex.value.code == "NO_AVAILABLE_SEATS"


def test_departure_is_not_future():
    data = TripData("Вокзал", "Кампус", datetime.now(UTC), 1, 0)
    with pytest.raises(Problem) as ex:
        data.validate([Location(n, "Центр", "Адрес") for n in ("Вокзал", "Кампус")])
    assert ex.value.code == "TRIP_DEPARTED"
