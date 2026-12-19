from dataclasses import dataclass

from src.shared.exceptions import Problem


@dataclass(frozen=True)
class Booking:
    id: int
    trip_id: int
    passenger_id: int
    seats: int

    def check_owner(self, user_id: int) -> None:
        if self.passenger_id != user_id:
            raise Problem(404, "BOOKING_NOT_FOUND", "Активная бронь не найдена")
