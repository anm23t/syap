from typing import Annotated

from fastapi import APIRouter, Cookie, Response
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from src.core.config import settings
from src.core.dependencies import Uow
from src.core.security import hash_password, verify_password
from src.modules.auth.application.use_cases import (
    SESSION_LIFETIME,
    Login,
    Logout,
    Profile,
    Register,
)

router = APIRouter(tags=["Аккаунт"])


class Credentials(BaseModel):
    model_config = ConfigDict(extra="forbid")
    login: Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^[a-zA-Z0-9_]{3,32}$")]
    password: str = Field(min_length=8, max_length=128, repr=False)


class Registration(Credentials):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=50)]


class Account(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    login: str
    name: str


def set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        "syap_session",
        token,
        max_age=int(SESSION_LIFETIME.total_seconds()),
        secure=settings.secure_cookie,
        httponly=True,
        samesite="strict",
        path="/api/v1",
    )


@router.post("/register", status_code=201, response_model=Account)
async def register(data: Registration, response: Response, uow: Uow):
    user, token = await Register(uow, hash_password).execute(data.login, data.name, data.password)
    set_cookie(response, token)
    return user


@router.post("/login", response_model=Account)
async def login(data: Credentials, response: Response, uow: Uow):
    user, token = await Login(uow, verify_password).execute(data.login, data.password)
    set_cookie(response, token)
    return user


@router.post("/logout", status_code=204)
async def logout(response: Response, uow: Uow, syap_session: str = Cookie(default="")):
    await Logout(uow).execute(syap_session)
    response.delete_cookie("syap_session", path="/api/v1")


@router.get("/me", response_model=Account | None)
async def profile(uow: Uow, syap_session: str = Cookie(default="")):
    return await Profile(uow).execute(syap_session)
