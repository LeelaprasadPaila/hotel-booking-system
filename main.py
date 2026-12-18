"""Main application entrypoint running FastAPI + NiceGUI in pure Python."""

from __future__ import annotations

import logging

import uvicorn

from app.api.factory import create_fastapi_app
from app.config import get_settings
from app.ui.pages import register_ui

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)

settings = get_settings()
app = create_fastapi_app(settings)
register_ui(app, settings)


def main() -> None:
    """Start the Uvicorn server hosting both the NiceGUI UI and FastAPI REST API."""
    uvicorn.run(
        app,
        host=settings.host,
        port=settings.port,
        log_level="info",
    )


if __name__ == "__main__":
    main()
