"""Интеграционные тесты для отдельного экземпляра Docker Compose."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest

pytestmark = pytest.mark.skipif(
    not os.getenv("TEST_URL"), reason="Укажите TEST_URL отдельного Compose"
)
BASE = os.getenv("TEST_URL", "").rstrip("/") + "/api/v1/"
TOMORROW = datetime.now(timezone(timedelta(hours=10))) + timedelta(days=2)
TRIP = {
    "origin": "Ж/д вокзал",
    "destination": "Кампус ДВФУ",
    "capacity": 3,
    "price": 550,
    "departure": TOMORROW.replace(hour=0, minute=15).isoformat(),
}


@pytest.fixture
def client():
    clients = []

    def make_client():
        c = httpx.Client(base_url=BASE, timeout=10)
        clients.append(c)
        data = {"login": uuid4().hex, "name": "Иван Петров", "password": uuid4().hex}
        assert c.post("register", json=data).status_code == 201
        return c

    yield make_client
    for item in clients:
        item.close()


def create(c, **changes):
    response = c.post("trips", json={**TRIP, **changes})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def test_credentials_and_validation():
    with httpx.Client(base_url=BASE, timeout=10) as c:
        assert c.post("trips", json=TRIP).status_code == 401
        data = {"login": uuid4().hex, "password": uuid4().hex}
        assert c.post("register", json={**data, "name": "Тест"}).status_code == 201
        assert c.post("register", json={**data, "name": "Тест"}).status_code == 409
        assert c.post("logout").status_code == 204
        assert c.get("me").json() is None
        assert c.post("login", json={**data, "password": "abcdefgh"}).status_code == 401
        assert c.post("login", json=data).status_code == 200
        assert c.get("me").json()["login"] == data["login"]
        assert c.post("trips", json={**TRIP, "capacity": 9}).status_code == 422
        assert c.get("trips/9223372036854775807").status_code == 404


def test_trip_crud_search_and_rights(client):
    driver, other = client(), client()
    trip = create(driver)
    path = f"trips/{trip}"
    params = {"origin": "ЦЕНТР", "destination": "Кампус ДВФУ", "day": TOMORROW.date().isoformat()}
    found = driver.get("trips", params=params).json()
    assert trip in {row["id"] for row in found["items"]}
    assert trip not in {
        row["id"] for row in driver.get("trips", params={**params, "seats": 4}).json()["items"]
    }
    assert found["items"][0]["driver_name"] == "Иван П."
    assert driver.get("me/trips").json()["items"][0]["id"] == trip
    assert other.delete(path).status_code == 403
    assert driver.put(path, json={**TRIP, "price": 700}).json()["price"] == 700
    assert driver.get(path).json()["price"] == 700
    assert driver.delete(path).status_code == 204
    assert driver.get(path).status_code == 404


def test_booking_lifecycle_and_driver_cancellation(client):
    driver, passenger = client(), client()
    trip = create(driver)
    path = f"trips/{trip}"
    data = {"trip_id": trip, "seats": 2}
    assert driver.post("bookings", json=data).status_code == 409
    booking = passenger.post("bookings", json=data).json()
    book_path = f"bookings/{booking['id']}"
    assert passenger.post("bookings", json=data).status_code == 409
    assert driver.get(path).json()["available"] == 1
    mine = passenger.get("bookings").json()["items"][0]
    assert mine["booking_id"] == booking["id"] and mine["total_price"] == 1100
    assert driver.delete(book_path).status_code == 404
    assert driver.put(path, json={**TRIP, "capacity": 1}).status_code == 409
    assert driver.put(path, json={**TRIP, "price": 800}).status_code == 409
    assert passenger.patch(book_path, json={"seats": 4}).status_code == 409
    assert passenger.patch(book_path, json={"seats": 3}).status_code == 200
    assert driver.get(path).json()["available"] == 0
    assert passenger.delete(book_path).status_code == 204
    assert driver.get(path).json()["available"] == 3
    assert passenger.post("bookings", json=data).status_code == 201
    assert driver.delete(path).status_code == 204
    assert passenger.get("bookings").json()["items"] == []


def test_last_seat_race(client):
    driver = client()
    trip = create(driver, capacity=1)
    passengers = [client(), client()]

    def book(passenger):
        return passenger.post("bookings", json={"trip_id": trip, "seats": 1}).status_code

    with ThreadPoolExecutor(max_workers=2) as pool:
        assert sorted(pool.map(book, passengers)) == [201, 409]
    assert driver.get(f"trips/{trip}").json()["available"] == 0
    assert driver.delete(f"trips/{trip}").status_code == 204


@pytest.mark.pipeline
def test_pipeline(client):
    """Проверяем результат из ClickHouse после доставки Kafka и запуска DAG."""
    driver, passenger = client(), client()
    before = driver.get("analytics").json()["summary"]
    trip = create(driver, origin="Семёновская", destination="Ж/д вокзал")
    assert passenger.post("bookings", json={"trip_id": trip, "seats": 2}).status_code == 201
    assert driver.delete(f"trips/{trip}").status_code == 204
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        report = driver.get("analytics").json()
        summary = report["summary"]
        if (
            summary["events"] >= before["events"] + 4
            and summary["seats_added"] >= before["seats_added"] + 2
            and summary["seats_released"] >= before["seats_released"] + 2
            and any(
                r["origin"] == "Семёновская"
                and r["destination"] == "Ж/д вокзал"
                and r["bookings"] > 0
                for r in report["routes"]
            )
        ):
            assert sum(r["cancelled"] for r in report["daily"]) > 0
            return
        time.sleep(3)
    pytest.fail("Проверьте журнал events и задачи Airflow: данные не дошли до ClickHouse")


def test_vladivostok_day_price_seats_and_privacy(client):
    driver = client()
    trip_ids = [create(driver, price=499 - i) for i in range(2)]
    params = {
        "day": TOMORROW.date().isoformat(),
        "origin": "Центр",
        "destination": "Остров Русский",
        "after": "00:00",
        "before": "00:16",
        "min_price": 498,
        "max_price": 499,
        "seats": 2,
        "pageSize": 1,
    }
    with httpx.Client(base_url=BASE) as guest:
        assert guest.get("locations").json()["meta"]["total"] == 3
        first = guest.get("trips", params=params).json()
        assert first["meta"] == {"page": 1, "pageSize": 1, "total": 2}
        item = first["items"][0]
        assert item["id"] == trip_ids[0] and item["total_price"] == 998
        assert item["departure"].endswith("+10:00")
        assert "Петров" not in str(item)
        assert not {"phone", "email", "password_hash", "login", "passengers", "plate"} & item.keys()
        assert (
            guest.get("trips", params=dict(params, page=2)).json()["items"][0]["id"] == trip_ids[1]
        )
        assert (
            guest.get("trips", params=dict(params, sort="price")).json()["items"][0]["id"]
            == trip_ids[1]
        )
        for extra in (
            {"before": "00:15"},
            {"seats": 4},
            {"min_price": 500, "max_price": 501},
            {"day": (TOMORROW.date() - timedelta(days=1)).isoformat()},
        ):
            assert guest.get("trips", params={**params, **extra}).json()["items"] == []
    for trip_id in trip_ids:
        assert driver.delete(f"trips/{trip_id}").status_code == 204


def test_problem_details_and_request_ids(client):
    driver, passenger = client(), client()
    trip = create(driver, capacity=1)
    error = passenger.post("bookings", json={"trip_id": trip, "seats": 2})
    assert error.status_code == 409
    assert error.headers["content-type"] == "application/problem+json"
    assert error.json()["code"] == "NO_AVAILABLE_SEATS"
    assert error.json()["status"] == 409
    assert error.json()["instance"] == "/api/v1/bookings"
    invalid = driver.post("trips", json={**TRIP, "origin": "Москва"})
    assert invalid.status_code == 422 and invalid.json()["code"] == "UNKNOWN_LOCATION"
    assert error.headers["X-Request-ID"] != invalid.headers["X-Request-ID"]
    secret = uuid4().hex
    invalid = driver.post("login", json={"login": "?", "password": secret})
    assert invalid.status_code == 422 and secret not in invalid.text
    assert driver.delete(f"trips/{trip}").status_code == 204
