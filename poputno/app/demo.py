"""Демонстрационные водители не имеют паролей и не могут войти в систему."""
from datetime import datetime, timedelta

from app.db import transaction
from app.models import Trip
from app.service import MSK, create_trip

EXAMPLES = [
    ("Анна М.", "Москва", "Санкт-Петербург", 8, 30, 3, 1500),
    ("Илья К.", "Казань", "Самара", 10, 0, 2, 900),
    ("София В.", "Москва", "Нижний Новгород", 12, 15, 1, 1100),
    ("Артём Л.", "Тверь", "Москва", 14, 30, 2, 650),
    ("Лидия Р.", "Санкт-Петербург", "Псков", 16, 0, 3, 800),
    ("Максим А.", "Москва", "Казань", 19, 45, 4, 1700),
]


def seed():
    with transaction() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(7053)")
        cur.execute("SELECT 1 FROM trips t JOIN users u ON u.id=t.driver_id "
                    "WHERE u.password_hash IS NULL AND t.departure>now() LIMIT 1")
        if cur.fetchone():
            return
        tomorrow = datetime.now(MSK) + timedelta(days=1)
        for i, (name, origin, destination, hour, minute, capacity, price) in enumerate(EXAMPLES, 1):
            cur.execute("INSERT INTO users(name, login) VALUES (%s, %s) "
                        "ON CONFLICT (login) DO UPDATE SET name=excluded.name RETURNING id",
                        (name, f"demo-{i}"))
            create_trip(cur, cur.fetchone()["id"], Trip(
                origin=origin, destination=destination, capacity=capacity, price=price,
                departure=tomorrow.replace(hour=hour, minute=minute, second=0, microsecond=0)))
