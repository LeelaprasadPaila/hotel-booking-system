"""Shared pytest fixtures for isolated SQLite and FastAPI tests."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api.factory import create_fastapi_app
from app.config import Settings
from app.infrastructure.database import DatabaseManager
from app.infrastructure.repository import HotelRepository
from app.services.hotel_service import HotelService


@pytest.fixture
def test_settings(tmp_path: Path) -> Settings:
    """Isolated settings pointing to a temporary SQLite database."""
    return Settings(
        db_path=tmp_path / "test_hotel.db",
        seed_sample_data=False,
        tax_rate=0.12,
    )


@pytest.fixture
def service(test_settings: Settings) -> Iterator[HotelService]:
    """Fresh unseeded HotelService backed by temporary SQLite."""
    db = DatabaseManager(test_settings.db_path)
    repo = HotelRepository(db)
    svc = HotelService(repo, test_settings)
    yield svc
    db.close()


@pytest.fixture
def seeded_service(tmp_path: Path) -> Iterator[HotelService]:
    """Seeded HotelService with the 5 demo guest reservations."""
    settings = Settings(
        db_path=tmp_path / "seeded_hotel.db",
        seed_sample_data=True,
        tax_rate=0.12,
    )
    db = DatabaseManager(settings.db_path)
    repo = HotelRepository(db)
    svc = HotelService(repo, settings)
    svc.seed_demo_data()
    yield svc
    db.close()


@pytest.fixture
def api_client(tmp_path: Path) -> Iterator[TestClient]:
    """FastAPI TestClient with seeded isolated database."""
    settings = Settings(
        db_path=tmp_path / "api_hotel.db",
        seed_sample_data=True,
        tax_rate=0.12,
    )
    app = create_fastapi_app(settings)
    with TestClient(app) as client:
        yield client
