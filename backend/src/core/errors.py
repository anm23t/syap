from http import HTTPStatus

import httpx
import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy.exc import SQLAlchemyError
from starlette.exceptions import HTTPException

from src.shared.exceptions import Problem


class ProblemDetails(BaseModel):
    type: str = "about:blank"
    title: str
    status: int
    detail: str
    instance: str
    code: str


def problem_response(request: Request, status: int, code: str, detail: str) -> JSONResponse:
    payload = ProblemDetails(
        title=HTTPStatus(status).phrase,
        status=status,
        code=code,
        detail=detail,
        instance=request.url.path,
    )
    return JSONResponse(
        payload.model_dump(), status_code=status, media_type="application/problem+json"
    )


def install_errors(app: FastAPI) -> None:
    @app.exception_handler(Problem)
    async def business_error(request: Request, exc: Problem):
        return problem_response(request, exc.status, exc.code, str(exc))

    @app.exception_handler(RequestValidationError)
    async def invalid_input(request: Request, exc: RequestValidationError):
        return problem_response(request, 422, "VALIDATION_ERROR", "Проверьте параметры запроса")

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        response = problem_response(request, exc.status_code, "HTTP_ERROR", exc.detail)
        response.headers.update(exc.headers or {})
        return response

    @app.exception_handler(SQLAlchemyError)
    @app.exception_handler(OSError)
    @app.exception_handler(httpx.HTTPError)
    async def unavailable(request: Request, exc: Exception):
        structlog.get_logger().error("storage.error", error=type(exc).__name__)
        return problem_response(
            request, 503, "STORAGE_UNAVAILABLE", "Хранилище временно недоступно"
        )
