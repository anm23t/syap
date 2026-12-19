"""Доставка outbox в Kafka и запись проверенных событий в журнал PostgreSQL."""

import asyncio
import json
from pathlib import Path
from typing import Literal
from uuid import UUID

import structlog
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer  # type: ignore[import-untyped]
from aiokafka.admin import AIOKafkaAdminClient, NewTopic  # type: ignore[import-untyped]
from aiokafka.errors import TopicAlreadyExistsError  # type: ignore[import-untyped]
from pydantic import AwareDatetime, BaseModel, Field, ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.config import settings
from src.core.database.models import InboxRow, OutboxRow
from src.core.database.session import create_engine

log = structlog.get_logger()
TOPIC = settings.kafka_topic
DLQ = f"{TOPIC}.dlq"
HEARTBEAT = Path("/tmp/events.alive")


class Message(BaseModel):
    event_id: UUID
    kind: Literal[
        "trip.created",
        "trip.updated",
        "trip.cancelled",
        "booking.created",
        "booking.updated",
        "booking.cancelled",
    ]
    trip_id: int = Field(strict=True, gt=0)
    origin: str = Field(min_length=2, max_length=60)
    destination: str = Field(min_length=2, max_length=60)
    occurred_at: AwareDatetime
    seats_delta: int = Field(strict=True, ge=-8, le=8)


async def ensure_topics() -> None:
    admin = AIOKafkaAdminClient(bootstrap_servers=settings.kafka_servers)
    try:
        await admin.start()
        result = await admin.create_topics([NewTopic(name, 1, 1) for name in (TOPIC, DLQ)])
        for topic, code, *_ in result.topic_errors:
            if code not in (0, TopicAlreadyExistsError.errno):
                raise RuntimeError(f"Ошибка создания топика {topic}, код Kafka {code}")
    finally:
        await admin.close()


async def publish(factory: async_sessionmaker[AsyncSession], producer: AIOKafkaProducer) -> None:
    # Не удерживаем подключение или блокировку БД во время ожидания брокера.
    # Повтор между подтверждением и UPDATE безопасен благодаря уникальному event_id.
    async with factory() as session:
        rows = (
            await session.execute(
                select(OutboxRow.id, OutboxRow.payload)
                .where(OutboxRow.sent_at.is_(None))
                .order_by(OutboxRow.id)
                .limit(100)
            )
        ).all()
    if not rows:
        return
    async with asyncio.timeout(30):
        for _, payload in rows:
            await producer.send_and_wait(
                TOPIC, key=str(payload["trip_id"]).encode(), value=json.dumps(payload).encode()
            )
    async with factory.begin() as session:
        await session.execute(
            update(OutboxRow)
            .where(OutboxRow.id.in_([row.id for row in rows]), OutboxRow.sent_at.is_(None))
            .values(sent_at=func.now())
        )
    log.info("outbox.published", count=len(rows))


async def consume(
    factory: async_sessionmaker[AsyncSession],
    producer: AIOKafkaProducer,
    consumer: AIOKafkaConsumer,
) -> None:
    batches = await consumer.getmany(timeout_ms=1000, max_records=100)
    for partition, messages in batches.items():
        valid = []
        for message in messages:
            try:
                event = Message.model_validate_json(message.value or b"")
            except ValidationError:
                # Диагностика указывает на исходную запись, не копируя потенциально секретный ввод.
                diagnostic = {
                    "topic": TOPIC,
                    "partition": partition.partition,
                    "offset": message.offset,
                    "error": "INVALID_EVENT",
                }
                await producer.send_and_wait(DLQ, value=json.dumps(diagnostic).encode())
                log.warning("inbox.invalid", **diagnostic)
                continue
            valid.append({"event_id": event.event_id, "payload": event.model_dump(mode="json")})
        if valid:
            async with factory.begin() as session:
                await session.execute(
                    insert(InboxRow)
                    .values(valid)
                    .on_conflict_do_nothing(index_elements=[InboxRow.event_id])
                )
        if messages:
            await consumer.commit({partition: messages[-1].offset + 1})


async def run(factory: async_sessionmaker[AsyncSession]) -> None:
    await ensure_topics()
    async with (
        AIOKafkaProducer(
            bootstrap_servers=settings.kafka_servers, enable_idempotence=True
        ) as producer,
        AIOKafkaConsumer(
            TOPIC,
            bootstrap_servers=settings.kafka_servers,
            group_id="analytics-v1",
            auto_offset_reset="earliest",
            enable_auto_commit=False,
        ) as consumer,
    ):
        while True:
            await publish(factory, producer)
            await consume(factory, producer, consumer)
            HEARTBEAT.touch()


async def main() -> None:
    engine = create_engine(settings.database_url)
    try:
        factory = async_sessionmaker(engine)
        while True:
            try:
                await run(factory)
            except Exception:
                log.exception("events.restart")
                await asyncio.sleep(5)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
