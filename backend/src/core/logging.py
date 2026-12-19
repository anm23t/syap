import logging
from uuid import uuid7

import structlog
from fastapi import FastAPI, Request


def configure_logging(app: FastAPI, level: str) -> None:
    structlog.configure(
        wrapper_class=structlog.make_filtering_bound_logger(logging.getLevelName(level.upper())),
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.JSONRenderer(),
        ],
    )

    @app.middleware("http")
    async def access_log(request: Request, call_next):
        request_id = str(uuid7())
        structlog.contextvars.clear_contextvars()
        structlog.contextvars.bind_contextvars(request_id=request_id)
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        if request.url.path != "/health" or response.status_code >= 400:
            structlog.get_logger().info(
                "http.request",
                method=request.method,
                route=getattr(request.scope.get("route"), "path", "unknown"),
                status=response.status_code,
            )
        return response
