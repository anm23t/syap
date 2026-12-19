from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from app.events import receive
from app.models import Route
from app.service import Problem, check_capacity, check_future


def test_capacity_exact_fit_and_overflow():
    check_capacity(4, 2, 2)
    with pytest.raises(Problem) as exc:
        check_capacity(4, 2, 3)
    assert exc.value.status == 409


def test_past_departure():
    with pytest.raises(Problem, match="уже прошло"):
        check_future(datetime.now(timezone.utc) - timedelta(minutes=1))


def test_route_normalizes_spaces():
    route = Route(origin="  Нижний   Новгород ", destination="Казань")
    assert route.origin == "Нижний Новгород"


def test_same_city_is_invalid():
    with pytest.raises(ValidationError):
        Route(origin="  ПСКОВ", destination="Псков")


@pytest.mark.parametrize("value", [b"bad json", b'{"kind":"invalid"}', None])
def test_consumer_rejects_bad_messages(value):
    assert receive(value) is False
