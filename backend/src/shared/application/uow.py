from types import TracebackType
from typing import Protocol, Self

from src.modules.auth.application.interfaces import AuthRepository
from src.modules.bookings.application.interfaces import BookingRepository
from src.modules.trips.application.interfaces import TripRepository
from src.shared.domain.events import Event


class UnitOfWork(Protocol):
    @property
    def auth(self) -> AuthRepository: ...
    @property
    def trips(self) -> TripRepository: ...
    @property
    def bookings(self) -> BookingRepository: ...
    async def emit(self, event: Event) -> None: ...
    async def commit(self) -> None: ...
    async def __aenter__(self) -> Self: ...
    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None: ...
