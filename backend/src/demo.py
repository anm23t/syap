"""Синтетические поездки без доступных для входа демонстрационных аккаунтов."""

from datetime import datetime, timedelta

from src.modules.trips.application.interfaces import Search
from src.modules.trips.domain.entities import CITY, TripData
from src.shared.application.uow import UnitOfWork


async def seed(uow: UnitOfWork) -> None:
    now = datetime.now(CITY).replace(second=0, microsecond=0)
    async with uow:
        for index, name in enumerate(("Анна М.", "Илья К.", "София В.")):
            login = f"demo-{index}"
            driver = await uow.auth.register(login, name, None) or await uow.auth.find(login)
            assert driver is not None
            _, total = await uow.trips.search(Search(driver_id=driver.id, seats=0), 0, 1)
            if total:
                continue
            origin = "Семёновская" if index == 1 else "Ж/д вокзал"
            for departure in (
                now + timedelta(minutes=45 + index * 60),
                (now + timedelta(days=1)).replace(hour=8 + index, minute=30),
            ):
                data = TripData(origin, "Кампус ДВФУ", departure, index + 2, 150 + 50 * index)
                trip = await uow.trips.create(driver.id, data)
                await uow.emit(trip.event("trip.created"))
        await uow.commit()
