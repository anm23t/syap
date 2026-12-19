from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


def create_engine(url: str) -> AsyncEngine:
    database = make_url(url).set(drivername="postgresql+asyncpg")
    return create_async_engine(
        database,
        pool_pre_ping=True,
        connect_args={"timeout": 5, "server_settings": {"timezone": "UTC"}},
    )
