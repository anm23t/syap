"""Бизнес-операции. Для изменений всегда сначала блокируем строку поездки."""
import logging
from datetime import datetime, time, timedelta, timezone
from uuid import uuid4

from app.db import transaction
from app.models import Event

MSK = timezone(timedelta(hours=3))
log = logging.getLogger("poputno")


class Problem(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def check_capacity(capacity, reserved, requested):
    if reserved + requested > capacity:
        raise Problem(409, "Не хватает свободных мест")


def check_future(departure):
    if departure <= datetime.now(timezone.utc):
        raise Problem(409, "Время отправления уже прошло")


def emit(cur, trip, kind, delta=0):
    event = Event(event_id=uuid4(), kind=kind, trip_id=trip["id"],
                  origin=trip["origin"], destination=trip["destination"],
                  occurred_at=datetime.now(timezone.utc), seats_delta=delta)
    cur.execute("INSERT INTO outbox(event_id, payload) VALUES (%s, %s)",
                (str(event.event_id), event.model_dump_json()))
    log.info("%s trip=%s seats_delta=%s", kind, trip["id"], delta)


# Подзапрос возвращает одну строку даже для поездки без бронирований.
TRIP_COLUMNS = "t.*, u.name AS driver_name, t.capacity - taken.seats AS available"
TRIP_FROM = """
      FROM trips t JOIN users u ON u.id=t.driver_id
      CROSS JOIN LATERAL (
          SELECT coalesce(sum(seats), 0)::int AS seats
          FROM bookings WHERE trip_id=t.id AND cancelled_at IS NULL
      ) taken
"""


TRIP_SQL = "SELECT " + TRIP_COLUMNS + TRIP_FROM


def search(origin=None, destination=None, day=None, seats=1, driver_id=None):
    filters = ["t.cancelled_at IS NULL", "t.departure > now()", "t.capacity - taken.seats >= %s"]
    params = [seats]
    for column, city in (("t.origin", origin), ("t.destination", destination)):
        if city and city.strip():
            filters.append(f"lower({column})=lower(%s)")
            params.append(" ".join(city.split()))
    if day:
        start = datetime.combine(day, time.min, tzinfo=MSK)
        filters.append("t.departure >= %s AND t.departure < %s")
        params.extend([start, start + timedelta(days=1)])
    if driver_id:
        filters.append("t.driver_id=%s")
        params.append(driver_id)
    with transaction() as cur:
        cur.execute(TRIP_SQL + " WHERE " + " AND ".join(filters) + " ORDER BY t.departure, t.id", params)
        return cur.fetchall()


def get_trip(cur, trip_id):
    cur.execute(TRIP_SQL + " WHERE t.id=%s AND t.cancelled_at IS NULL", (trip_id,))
    row = cur.fetchone()
    if not row:
        raise Problem(404, "Поездка не найдена или отменена")
    return row


def lock_trip(cur, trip_id):
    # Отдельный SELECT после ожидания блокировки видит уже совершённые бронирования.
    cur.execute("SELECT id FROM trips WHERE id=%s FOR UPDATE", (trip_id,))
    trip = get_trip(cur, trip_id)
    check_future(trip["departure"])
    return trip


def create_trip(cur, user_id, data):
    check_future(data.departure)
    cur.execute("""
        INSERT INTO trips(driver_id, origin, destination, departure, capacity, price)
        VALUES (%s, %s, %s, %s, %s, %s) RETURNING id
    """, (user_id, data.origin, data.destination, data.departure, data.capacity, data.price))
    trip = get_trip(cur, cur.fetchone()["id"])
    emit(cur, trip, "trip.created")
    return trip


def change_trip(user_id, trip_id, data=None):
    with transaction() as cur:
        trip = lock_trip(cur, trip_id)
        if trip["driver_id"] != user_id:
            raise Problem(403, "Только водитель может изменить поездку")
        if data is None:
            cur.execute("UPDATE trips SET cancelled_at=now() WHERE id=%s", (trip_id,))
            cur.execute("UPDATE bookings SET cancelled_at=now() WHERE trip_id=%s "
                        "AND cancelled_at IS NULL RETURNING seats", (trip_id,))
            for row in cur.fetchall():
                emit(cur, trip, "booking.cancelled", -row["seats"])
            emit(cur, trip, "trip.cancelled")
            return
        check_future(data.departure)
        reserved = trip["capacity"] - trip["available"]
        check_capacity(data.capacity, reserved, 0)
        if reserved and any(trip[k] != getattr(data, k)
                            for k in ("origin", "destination", "departure", "price")):
            raise Problem(409, "При наличии броней можно менять только число мест")
        cur.execute("""
            UPDATE trips SET origin=%s, destination=%s, departure=%s, capacity=%s, price=%s
            WHERE id=%s
        """, (data.origin, data.destination, data.departure, data.capacity, data.price, trip_id))
        updated = get_trip(cur, trip_id)
        emit(cur, updated, "trip.updated")
        return updated


def my_bookings(user_id):
    with transaction() as cur:
        cur.execute("SELECT b.id AS booking_id, b.seats, " + TRIP_COLUMNS + TRIP_FROM + """
            JOIN bookings b ON t.id=b.trip_id
            WHERE b.passenger_id=%s AND b.cancelled_at IS NULL
              AND t.cancelled_at IS NULL AND t.departure>now() ORDER BY t.departure
        """, (user_id,))
        return cur.fetchall()


def book(user_id, data):
    with transaction() as cur:
        trip = lock_trip(cur, data.trip_id)
        if trip["driver_id"] == user_id:
            raise Problem(409, "Водитель не может забронировать свою поездку")
        cur.execute("SELECT id FROM bookings WHERE trip_id=%s AND passenger_id=%s "
                    "AND cancelled_at IS NULL", (data.trip_id, user_id))
        if cur.fetchone():
            raise Problem(409, "У вас уже есть бронь. Измените её в разделе «Мои поездки»")
        check_capacity(trip["available"], 0, data.seats)
        cur.execute("INSERT INTO bookings(trip_id, passenger_id, seats) VALUES (%s, %s, %s) "
                    "RETURNING *", (data.trip_id, user_id, data.seats))
        booking = cur.fetchone()
        emit(cur, trip, "booking.created", data.seats)
        return booking


def change_booking(user_id, booking_id, seats=None):
    with transaction() as cur:
        cur.execute("SELECT trip_id FROM bookings WHERE id=%s AND passenger_id=%s "
                    "AND cancelled_at IS NULL", (booking_id, user_id))
        ref = cur.fetchone()
        if not ref:
            raise Problem(404, "Активная бронь не найдена")
        trip = lock_trip(cur, ref["trip_id"])
        cur.execute("SELECT seats FROM bookings WHERE id=%s AND cancelled_at IS NULL", (booking_id,))
        booking = cur.fetchone()
        if not booking:
            raise Problem(404, "Бронь уже отменена")
        old = booking["seats"]
        if seats is None:
            cur.execute("UPDATE bookings SET cancelled_at=now() WHERE id=%s", (booking_id,))
            emit(cur, trip, "booking.cancelled", -old)
            return
        check_capacity(trip["available"] + old, 0, seats)
        cur.execute("UPDATE bookings SET seats=%s WHERE id=%s RETURNING *", (seats, booking_id))
        result = cur.fetchone()
        emit(cur, trip, "booking.updated", seats - old)
        return result
