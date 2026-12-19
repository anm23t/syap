from typing import Annotated

from fastapi import Cookie, Depends, Request

from src.core.database.uow import SqlUnitOfWork
from src.modules.analytics.application.use_cases import Reports
from src.modules.auth.application.use_cases import Profile
from src.modules.auth.domain.entities import User
from src.shared.application.uow import UnitOfWork
from src.shared.exceptions import Problem


def get_uow(request: Request) -> UnitOfWork:
    return SqlUnitOfWork(request.app.state.sessions)


def get_reports(request: Request) -> Reports:
    return request.app.state.reports


AnalyticsReports = Annotated[Reports, Depends(get_reports)]
Uow = Annotated[UnitOfWork, Depends(get_uow)]


async def current_user(uow: Uow, syap_session: str = Cookie(default="")) -> User:
    user = await Profile(uow).execute(syap_session)
    if not user:
        raise Problem(401, "AUTH_REQUIRED", "Необходимо войти в аккаунт")
    return user


Actor = Annotated[User, Depends(current_user)]
