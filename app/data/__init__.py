"""Static hotel catalogs (room tiers and restaurant menu)."""

from app.data.catalog import (
    MENU_CATALOG,
    ROOM_CATALOG,
    TOTAL_ROOMS,
    MenuItem,
    RoomSpec,
    get_menu_by_category,
)

__all__ = [
    "MENU_CATALOG",
    "ROOM_CATALOG",
    "TOTAL_ROOMS",
    "MenuItem",
    "RoomSpec",
    "get_menu_by_category",
]
