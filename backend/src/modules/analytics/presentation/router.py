from fastapi import APIRouter
from pydantic import BaseModel

from src.core.dependencies import AnalyticsReports
from src.modules.analytics.application.use_cases import Dashboard

router = APIRouter(tags=["Аналитика"])


class Summary(BaseModel):
    trips: int
    bookings: int
    cancelled: int
    events: int
    seats_added: int
    seats_released: int


class Route(BaseModel):
    origin: str
    destination: str
    trips: int
    bookings: int


class Daily(BaseModel):
    day: str
    trips: int
    bookings: int
    cancelled: int


class DashboardView(BaseModel):
    summary: Summary
    routes: list[Route]
    daily: list[Daily]


@router.get("/analytics", response_model=DashboardView)
async def analytics(reports: AnalyticsReports):
    return await Dashboard(reports).execute()
