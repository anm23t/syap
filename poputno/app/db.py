"""Одна транзакция на операцию. Исключение откатывает и данные, и событие."""
import os
from contextlib import contextmanager
from pathlib import Path

import psycopg2
from psycopg2.extras import RealDictCursor

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def transaction():
    connection = psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=5)
    try:
        with connection, connection.cursor(cursor_factory=RealDictCursor) as cursor:
            yield cursor
    finally:
        connection.close()


def migrate():
    with transaction() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(7052)")
        cur.execute("CREATE TABLE IF NOT EXISTS migrations (name text PRIMARY KEY)")
        for file in sorted((ROOT / "migrations").glob("*.sql")):
            cur.execute("SELECT 1 FROM migrations WHERE name = %s", (file.name,))
            if not cur.fetchone():
                cur.execute(file.read_text(encoding="utf-8"))
                cur.execute("INSERT INTO migrations VALUES (%s)", (file.name,))
