"""Application configuration backed by environment variables."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings for Aurelia Grand Hotel."""

    model_config = SettingsConfigDict(
        env_prefix="HOTEL_",
        env_file=".env",
        extra="ignore",
    )

    app_name: str = "Aurelia Grand Hotel"
    app_tagline: str = "Luxury Hospitality & Pure-Python Reservation Suite"
    currency_symbol: str = "Rs."
    tax_rate: float = Field(default=0.12, ge=0.0, le=0.5)
    db_path: Path = Path("data/hotel.db")
    seed_sample_data: bool = True
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
