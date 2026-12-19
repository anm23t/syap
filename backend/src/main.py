from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.ext.asyncio import async_sessionmaker

from src.core.config import settings
from src.core.database.session import create_engine
from src.core.database.uow import SqlUnitOfWork
from src.core.errors import ProblemDetails, install_errors
from src.core.logging import configure_logging
from src.demo import seed
from src.modules.analytics.infrastructure.reports import ClickHouseReports
from src.modules.analytics.presentation import router as analytics
from src.modules.auth.presentation import router as auth
from src.modules.bookings.presentation import router as bookings
from src.modules.trips.presentation import router as trips

STATIC = Path(__file__).resolve().parents[2] / "frontend" / "legacy"


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_engine(settings.database_url)
    try:
        app.state.sessions = async_sessionmaker(engine, expire_on_commit=False)
        app.state.reports = ClickHouseReports()
        await app.state.reports.query("schema")
        if settings.demo_data:
            await seed(SqlUnitOfWork(app.state.sessions))
        yield
    finally:
        await engine.dispose()


app = FastAPI(
    title="Попутно • Владивосток",
    version="1.0.0",
    lifespan=lifespan,
    description="Выберите точки из /api/v1/locations. Даты и время поиска относятся к Владивостоку. "
    "Для публикации войдите через /api/v1/register или /api/v1/login.",
)
configure_logging(app, settings.log_level)
install_errors(app)

api = APIRouter(
    prefix="/api/v1",
    responses={
        code: {
            "description": description,
            "content": {
                "application/problem+json": {
                    "schema": {"$ref": "#/components/schemas/ProblemDetails"}
                }
            },
        }
        for code, description in {
            401: "Требуется вход",
            403: "Нет доступа",
            404: "Объект не найден",
            409: "Конфликт состояния",
            422: "Недопустимые параметры",
            503: "Хранилище недоступно",
        }.items()
    },
)
for module in (auth, trips, bookings, analytics):
    api.include_router(module.router)
app.include_router(api)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/", include_in_schema=False)
async def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health", tags=["Сервис"])
async def health(request: Request):
    async with request.app.state.sessions() as session:
        await session.execute(text("SELECT 1"))
    await request.app.state.reports.query("summary")
    return {"status": "ok"}


# Общая схема ошибок используется всеми методами и клиентом Orval.
app.openapi()["components"]["schemas"]["ProblemDetails"] = ProblemDetails.model_json_schema()
