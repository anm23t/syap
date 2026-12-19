"""Интеграционные тесты для отдельного экземпляра Docker Compose."""
import os
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from uuid import uuid4

import httpx
import pytest

BASE = os.getenv("TEST_URL", "http://127.0.0.1:8000") + "/api/"
TOMORROW = datetime.now(timezone(timedelta(hours=3))) + timedelta(days=2)
TRIP = dict(origin="Иваново", destination="Владимир", capacity=3, price=550,
            departure=TOMORROW.replace(hour=0, minute=15).isoformat())


@pytest.fixture
def client():
    clients = []

    def make_client():
        c = httpx.Client(base_url=BASE, timeout=10)
        clients.append(c)
        data = {"login": uuid4().hex, "name": "Проверка", "password": uuid4().hex}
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
        data = dict(login=uuid4().hex, password=uuid4().hex)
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
    params = {"origin": "ИВАНОВО", "destination": "Владимир", "day": TOMORROW.date().isoformat()}
    found = driver.get("trips", params=params).json()
    assert trip in {row["id"] for row in found}
    assert trip not in {row["id"] for row in driver.get("trips", params={**params, "seats": 4}).json()}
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
    assert passenger.get("bookings").json() == []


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


def test_pipeline(client):
    """Проверяем результат из ClickHouse после доставки Kafka и запуска DAG."""
    driver, passenger = client(), client()
    before = driver.get("analytics").json()["summary"]
    trip = create(driver, origin="Тула", destination="Орёл")
    assert passenger.post("bookings", json={"trip_id": trip, "seats": 2}).status_code == 201
    assert driver.delete(f"trips/{trip}").status_code == 204
    deadline = time.monotonic() + 180
    while time.monotonic() < deadline:
        report = driver.get("analytics").json()
        summary = report["summary"]
        if (summary["events"] >= before["events"] + 4
                and summary["seats_added"] >= before["seats_added"] + 2
                and summary["seats_released"] >= before["seats_released"] + 2
                and any(r["origin"] == "Тула" and r["destination"] == "Орёл"
                        and r["bookings"] > 0 for r in report["routes"])):
            assert report["daily"][-1]["cancelled"] > 0
            return
        time.sleep(3)
    pytest.fail("Проверьте журнал events и задачи Airflow: данные не дошли до ClickHouse")
