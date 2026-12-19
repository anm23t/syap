"""Полный пересчёт дневной витрины для небольшого учебного набора данных."""
import json
import os
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

import psycopg2
from airflow.decorators import dag, task


@dag(dag_id="poputno_etl", schedule="* * * * *", catchup=False, max_active_runs=1,
     start_date=datetime(2024, 1, 1, tzinfo=timezone.utc),
     default_args={"retries": 2, "retry_delay": timedelta(seconds=10)})
def pipeline():
    @task
    def extract():
        db = psycopg2.connect(os.environ["DATABASE_URL"], connect_timeout=5)
        try:
            with db.cursor() as cur:
                cur.execute("SELECT payload FROM analytics_inbox")
                return [row[0] for row in cur.fetchall()]
        finally:
            db.close()

    @task
    def transform(events):
        grouped = {}
        local_zone = ZoneInfo("Asia/Vladivostok")
        for event in events:
            day = datetime.fromisoformat(event["occurred_at"]).astimezone(local_zone).date().isoformat()
            origin, destination = (" ".join(event[k].split()) for k in ("origin", "destination"))
            group = grouped.setdefault((day, origin, destination), {
                "day": day, "origin": origin, "destination": destination, "trips": 0,
                "bookings": 0, "cancelled": 0, "seats_added": 0, "seats_released": 0, "events": 0,
            })
            group["trips"] += int(event["kind"] == "trip.created")
            group["bookings"] += int(event["kind"] == "booking.created")
            group["cancelled"] += int(event["kind"] == "booking.cancelled")
            group["seats_added"] += max(0, event["seats_delta"])
            group["seats_released"] += max(0, -event["seats_delta"])
            group["events"] += 1
        return list(grouped.values())

    @task
    def load(rows):
        if not rows:
            return 0
        # Журнал только дополняется. Число событий группы монотонно растёт.
        lines = [json.dumps({**row, "version": row["events"]}, ensure_ascii=False) for row in rows]
        payload = "INSERT INTO analytics.routes_daily FORMAT JSONEachRow\n" + "\n".join(lines)
        request = Request(os.environ["CLICKHOUSE_URL"], data=payload.encode(), headers={
            "X-ClickHouse-User": os.environ["CLICKHOUSE_USER"],
            "X-ClickHouse-Key": os.environ["CLICKHOUSE_PASSWORD"]})
        with urlopen(request, timeout=20) as response:
            response.read()
        return len(rows)

    load(transform(extract()))


poputno_dag = pipeline()
