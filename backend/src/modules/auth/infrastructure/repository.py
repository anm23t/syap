from datetime import datetime

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from src.core.database.models import SessionRow, UserRow
from src.modules.auth.domain.entities import User


def as_user(row: UserRow | None) -> User | None:
    return User(row.id, row.login, row.name, row.password_hash) if row is not None else None


class AuthRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def find(self, login: str) -> User | None:
        return as_user(await self.session.scalar(select(UserRow).where(UserRow.login == login)))

    async def register(self, login: str, name: str, password_hash: str | None) -> User | None:
        query = (
            insert(UserRow)
            .values(login=login, name=name, password_hash=password_hash)
            .on_conflict_do_nothing(index_elements=[UserRow.login])
            .returning(UserRow)
        )
        return as_user(await self.session.scalar(query))

    async def lookup(self, token_hash: str) -> User | None:
        query = (
            select(UserRow)
            .join(SessionRow)
            .where(SessionRow.token_hash == token_hash, SessionRow.expires_at > func.now())
        )
        return as_user(await self.session.scalar(query))

    async def start_session(self, user_id: int, token_hash: str, expires_at: datetime) -> None:
        await self.session.execute(delete(SessionRow).where(SessionRow.expires_at <= func.now()))
        self.session.add(SessionRow(user_id=user_id, token_hash=token_hash, expires_at=expires_at))

    async def logout(self, token_hash: str) -> None:
        await self.session.execute(delete(SessionRow).where(SessionRow.token_hash == token_hash))
