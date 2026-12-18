"""FastAPI API layer exports."""

from app.api.factory import create_fastapi_app
from app.api.routes import router

__all__ = ["create_fastapi_app", "router"]
