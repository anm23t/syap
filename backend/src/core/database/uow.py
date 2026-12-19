from dataclasses import asdict
from types import TracebackType
from typing import Self

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.core.database.models import OutboxRow
from src.modules.auth.infrastructure.repository import AuthRepository
from src.modules.bookings.infrastructure.repository import BookingRepository
from src.modules.trips.infrastructure.repository import TripRepository
from src.shared.domain.events import Event


class SqlUnitOfWork:
    def __init__(self, factory: async_sessionmaker[AsyncSession]):
        self.factory = factory

    async def __aenter__(self) -> Self:
        self.session = self.factory()
        self.auth = AuthRepository(self.session)
        self.trips = TripRepository(self.session)
        self.bookings = BookingRepository(self.session)
        return self

    async def emit(self, event: Event) -> None:
        payload = asdict(event)
        payload.update(event_id=str(event.event_id), occurred_at=event.occurred_at.isoformat())
        self.session.add(OutboxRow(event_id=event.event_id, payload=payload))

    async def commit(self) -> None:
        await self.session.commit()

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        # close откатывает незавершённую транзакцию и возвращает подключение в пул.
        await self.session.close()
