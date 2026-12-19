import os
from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.config import settings
from src.core.database.models import OutboxRow
from src.core.database.session import create_engine
from src.core.database.uow import SqlUnitOfWork
from src.modules.trips.domain.entities import TripData


@pytest.mark.skipif(
    not os.getenv("DATABASE_URL"), reason="Требуется отдельная БД тестового Compose"
)
async def test_error_rolls_back_both_business_rows_and_outbox() -> None:
    engine = create_engine(settings.database_url)
    factory = async_sessionmaker(engine)
    login = uuid7().hex
    try:
        with pytest.raises(RuntimeError, match="сбой перед commit"):
            async with SqlUnitOfWork(factory) as uow:
                driver = await uow.auth.register(login, "Тест", None)
                assert driver is not None
                data = TripData(
                    "Ж/д вокзал", "Кампус ДВФУ", datetime.now(UTC) + timedelta(days=1), 2, 150
                )
                trip = await uow.trips.create(driver.id, data)
                event = trip.event("trip.created")
                await uow.emit(event)
                await uow.session.flush()
                raise RuntimeError("сбой перед commit")

        async with SqlUnitOfWork(factory) as check:
            assert await check.auth.find(login) is None
            assert await check.trips.get(trip.id) is None
            query = select(OutboxRow).where(OutboxRow.event_id == event.event_id)
            assert await check.session.scalar(query) is None
    finally:
        await engine.dispose()
