import asyncio
import hashlib
import secrets
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from src.modules.auth.domain.entities import User
from src.shared.application.uow import UnitOfWork
from src.shared.exceptions import Problem

SESSION_LIFETIME = timedelta(days=7)


def token_hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def issue_session(uow: UnitOfWork, user: User) -> tuple[User, str]:
    token = secrets.token_urlsafe(32)
    await uow.auth.start_session(user.id, token_hash(token), datetime.now(UTC) + SESSION_LIFETIME)
    await uow.commit()
    return user, token


@dataclass
class Register:
    uow: UnitOfWork
    hash_password: Callable[[str], str]

    async def execute(self, login: str, name: str, password: str) -> tuple[User, str]:
        stored = await asyncio.to_thread(self.hash_password, password)
        async with self.uow:
            user = await self.uow.auth.register(login.lower(), name, stored)
            if not user:
                raise Problem(409, "LOGIN_TAKEN", "Этот логин уже занят")
            return await issue_session(self.uow, user)


@dataclass
class Login:
    uow: UnitOfWork
    verify_password: Callable[[str, str], bool]

    async def execute(self, login: str, password: str) -> tuple[User, str]:
        async with self.uow:
            user = await self.uow.auth.find(login.lower())
            if (
                not user
                or not user.password_hash
                or not await asyncio.to_thread(self.verify_password, password, user.password_hash)
            ):
                raise Problem(401, "INVALID_CREDENTIALS", "Неверный логин или пароль")
            return await issue_session(self.uow, user)


@dataclass
class Profile:
    uow: UnitOfWork

    async def execute(self, token: str) -> User | None:
        if not token:
            return None
        async with self.uow:
            return await self.uow.auth.lookup(token_hash(token))


@dataclass
class Logout:
    uow: UnitOfWork

    async def execute(self, token: str) -> None:
        async with self.uow:
            await self.uow.auth.logout(token_hash(token))
            await self.uow.commit()
