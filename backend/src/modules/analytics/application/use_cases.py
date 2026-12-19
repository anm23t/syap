from dataclasses import dataclass
from typing import Protocol


class Reports(Protocol):
    async def query(self, name: str) -> list[dict]: ...


@dataclass
class Dashboard:
    reports: Reports

    async def execute(self) -> dict:
        return {
            "summary": (await self.reports.query("summary"))[0],
            "routes": await self.reports.query("routes"),
            "daily": await self.reports.query("daily"),
        }
