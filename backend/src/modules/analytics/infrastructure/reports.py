from pathlib import Path

import httpx

from src.core.config import settings

QUERIES = Path(__file__).resolve().parents[5] / "analytics" / "clickhouse" / "queries"


class ClickHouseReports:
    def __init__(self) -> None:
        self.sql = {
            name: (QUERIES / f"{name}.sql").read_text(encoding="utf-8")
            for name in ("schema", "summary", "routes", "daily")
        }

    async def query(self, name: str) -> list[dict]:
        sql = self.sql[name]
        if name != "schema":
            sql += " FORMAT JSON"
        async with httpx.AsyncClient(timeout=8, trust_env=False) as client:
            response = await client.post(
                settings.clickhouse_url,
                content=sql.encode(),
                headers={
                    "X-ClickHouse-User": settings.clickhouse_user,
                    "X-ClickHouse-Key": settings.clickhouse_password,
                },
                params={"output_format_json_quote_64bit_integers": 0},
            )
            response.raise_for_status()
            return response.json()["data"] if name != "schema" else []
