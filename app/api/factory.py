"""FastAPI application factory assembling DB, services, routes, and error handlers."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routes import router
from app.config import Settings, get_settings
from app.domain.exceptions import HotelError
from app.infrastructure.database import DatabaseManager
from app.infrastructure.repository import HotelRepository
from app.services.hotel_service import HotelService


def create_fastapi_app(settings: Settings | None = None) -> FastAPI:
    """Build a configured FastAPI instance with lifecycle-managed SQLite storage."""
    resolved_settings = settings or get_settings()
    db_manager = DatabaseManager(resolved_settings.db_path)
    repository = HotelRepository(db_manager)
    service = HotelService(repository, resolved_settings)
    service.seed_demo_data()

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        yield
        db_manager.close()

    fastapi_app = FastAPI(
        title=resolved_settings.app_name,
        description=(
            "Pure-Python Hotel Management & Reservation API powered by FastAPI, "
            "Pydantic v2, and SQLite."
        ),
        version="2.0.0",
        lifespan=lifespan,
    )
    fastapi_app.state.settings = resolved_settings
    fastapi_app.state.db_manager = db_manager
    fastapi_app.state.hotel_service = service

    @fastapi_app.exception_handler(HotelError)
    async def hotel_error_handler(_request: Request, exc: HotelError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_type": exc.__class__.__name__},
        )

    fastapi_app.include_router(router)
    return fastapi_app
