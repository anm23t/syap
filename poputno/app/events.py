"""Доставка outbox → Kafka → inbox с повтором при сбоях."""
import json
import logging
import os
import time
from pathlib import Path

from confluent_kafka import Consumer, KafkaError, KafkaException, Producer
from confluent_kafka.admin import AdminClient, NewTopic
from pydantic import ValidationError

from app.db import transaction
from app.models import Event

TOPIC = os.getenv("KAFKA_TOPIC", "trips.v1")
CONFIG = {"bootstrap.servers": os.getenv("KAFKA_SERVERS", "kafka:9092")}
log = logging.getLogger("events")


def ensure_topic():
    admin = AdminClient(CONFIG)
    future = admin.create_topics([NewTopic(TOPIC, 1, 1)], request_timeout=15)[TOPIC]
    try:
        future.result()
    except KafkaException as exc:
        if exc.args[0].code() != KafkaError.TOPIC_ALREADY_EXISTS:
            raise


def publish(producer):
    errors = []

    def receipt(error, message):
        if error:
            errors.append(str(error))

    with transaction() as cur:
        cur.execute("SELECT id, payload FROM outbox WHERE sent_at IS NULL "
                    "ORDER BY id LIMIT 100 FOR UPDATE SKIP LOCKED")
        rows = cur.fetchall()
        if not rows:
            return
        for row in rows:
            data = row["payload"]
            producer.produce(TOPIC, key=str(data["trip_id"]), value=json.dumps(data),
                             on_delivery=receipt)
        if producer.flush(12) or errors:
            raise RuntimeError(f"Нет подтверждения от Kafka: {errors}")
        cur.execute("UPDATE outbox SET sent_at=now() WHERE id=ANY(%s)",
                    ([r["id"] for r in rows],))
        log.info("Отправлено событий: %d", len(rows))


def receive(value):
    try:
        if not value:
            raise ValueError("пустое сообщение")
        event = Event.model_validate_json(value)
    except (ValidationError, ValueError):
        log.warning("Пропущено некорректное сообщение Kafka")
        return False
    with transaction() as cur:
        cur.execute("INSERT INTO analytics_inbox(event_id, payload) VALUES (%s, %s) "
                    "ON CONFLICT (event_id) DO NOTHING", (str(event.event_id), event.model_dump_json()))
    return True


def run():
    ensure_topic()
    producer = Producer({**CONFIG, "enable.idempotence": True, "message.timeout.ms": 10000})
    consumer = Consumer({**CONFIG, "group.id": "analytics-v1", "auto.offset.reset": "earliest",
                         "enable.auto.commit": False})
    consumer.subscribe([TOPIC])
    try:
        while True:
            publish(producer)
            for msg in consumer.consume(100, timeout=1):
                if msg.error():
                    raise KafkaException(msg.error())
                receive(msg.value())
                consumer.commit(message=msg, asynchronous=False)
            Path("/tmp/events.alive").touch()
    finally:
        consumer.close()


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    while True:
        try:
            run()
        except Exception:
            log.exception("Ошибка обработки событий, повтор через 5 секунд")
            time.sleep(5)
