import logging
import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Annotated
from urllib.error import URLError

import psycopg2
from fastapi import Cookie, Depends, FastAPI, Path, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app import accounts, demo, reports, service
from app.db import ROOT, migrate, transaction
from app.models import Booking, Credentials, Registration, Reservation, Trip

logging.basicConfig(level=logging.INFO)
STATIC = ROOT / "app" / "static"


@asynccontextmanager
async def startup(app):
    migrate()
    reports.query("schema")
    if os.getenv("DEMO_DATA", "false").lower() == "true":
        demo.seed()
    yield


app = FastAPI(title="Попутно", version="1.0.0", lifespan=startup,
              description="Войдите через /api/login или /api/register. Браузер сохранит cookie. "
                          "Дата поиска указывается по Москве, время отправления — с часовым поясом.")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
Identifier = Annotated[int, Path(gt=0, le=2**63 - 1)]


@app.exception_handler(service.Problem)
async def business_error(request: Request, error):
    return JSONResponse({"detail": str(error)}, status_code=error.status)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error):
    # Не возвращаем введённые пароли в теле ошибки.
    details = [{"loc": e["loc"], "msg": e["msg"], "type": e["type"]} for e in error.errors()]
    return JSONResponse({"detail": details}, status_code=422)


@app.exception_handler(URLError)
@app.exception_handler(TimeoutError)
@app.exception_handler(psycopg2.OperationalError)
async def storage_error(request: Request, error):
    logging.exception("Ошибка хранилища")
    return JSONResponse({"detail": "Хранилище временно недоступно"}, status_code=503)


def current_user(session: str = Cookie(default="")):
    user = accounts.lookup(session)
    if not user:
        raise service.Problem(401, "Необходимо войти в аккаунт")
    return user


User = Annotated[dict, Depends(current_user)]


@app.get("/", include_in_schema=False)
def index():
    return FileResponse(STATIC / "index.html")


@app.get("/health", tags=["Сервис"])
def health():
    with transaction() as cur:
        cur.execute("SELECT 1")
    reports.query("summary")
    return {"status": "ok"}


def sign_in(data, response, register=False):
    user, token = accounts.authenticate(data, register)
    response.set_cookie("session", token, max_age=604800, httponly=True, samesite="strict")
    return user


@app.post("/api/register", status_code=201, tags=["Аккаунт"])
def register(data: Registration, response: Response):
    return sign_in(data, response, True)


@app.post("/api/login", tags=["Аккаунт"])
def login(data: Credentials, response: Response):
    return sign_in(data, response)


@app.post("/api/logout", status_code=204, tags=["Аккаунт"])
def logout(response: Response, session: str = Cookie(default="")):
    accounts.logout(session)
    response.delete_cookie("session")


@app.get("/api/me", tags=["Аккаунт"])
def profile(session: str = Cookie(default="")):
    return accounts.lookup(session)


@app.get("/api/trips", tags=["Поездки"], summary="Поиск свободных мест по маршруту и дате")
def trips(origin: str = Query("", max_length=60), destination: str = Query("", max_length=60),
          day: date | None = None, seats: int = Query(1, ge=1, le=8)):
    if day == date.max:
        raise service.Problem(422, "Недопустимая дата")
    return service.search(origin, destination, day, seats)


@app.get("/api/me/trips", tags=["Поездки"])
def driver_trips(user: User):
    return service.search(seats=0, driver_id=user["id"])


@app.get("/api/trips/{trip_id}", tags=["Поездки"])
def trip_details(trip_id: Identifier):
    with transaction() as cur:
        return service.get_trip(cur, trip_id)


@app.post("/api/trips", status_code=201, tags=["Поездки"])
def new_trip(data: Trip, user: User):
    with transaction() as cur:
        return service.create_trip(cur, user["id"], data)


@app.put("/api/trips/{trip_id}", tags=["Поездки"])
def edit_trip(trip_id: Identifier, data: Trip, user: User):
    return service.change_trip(user["id"], trip_id, data)


@app.delete("/api/trips/{trip_id}", status_code=204, tags=["Поездки"])
def cancel_trip(trip_id: Identifier, user: User):
    service.change_trip(user["id"], trip_id)


@app.get("/api/bookings", tags=["Бронирования"])
def bookings(user: User):
    return service.my_bookings(user["id"])


@app.post("/api/bookings", status_code=201, tags=["Бронирования"])
def book(data: Booking, user: User):
    return service.book(user["id"], data)


@app.patch("/api/bookings/{booking_id}", tags=["Бронирования"])
def change_seats(booking_id: Identifier, data: Reservation, user: User):
    return service.change_booking(user["id"], booking_id, data.seats)


@app.delete("/api/bookings/{booking_id}", status_code=204, tags=["Бронирования"])
def cancel_booking(booking_id: Identifier, user: User):
    service.change_booking(user["id"], booking_id)


@app.get("/api/analytics", tags=["Аналитика"])
def analytics():
    return {"summary": reports.query("summary")[0],
            "routes": reports.query("routes"), "daily": reports.query("daily")}
