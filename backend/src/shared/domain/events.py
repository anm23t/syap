from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid7


@dataclass(frozen=True)
class Event:
    kind: str
    trip_id: int
    origin: str
    destination: str
    seats_delta: int = 0
    event_id: UUID = field(default_factory=uuid7)
    occurred_at: datetime = field(default_factory=lambda: datetime.now(UTC))
