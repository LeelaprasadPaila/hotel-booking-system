"""Strongly typed enumerations for hotel operations."""

from __future__ import annotations

from enum import StrEnum


class RoomType(StrEnum):
    """Supported suite and room tiers."""

    STANDARD_NON_AC = "standard_non_ac"
    STANDARD_AC = "standard_ac"
    THREE_BED_NON_AC = "three_bed_non_ac"
    THREE_BED_AC = "three_bed_ac"


class BookingStatus(StrEnum):
    """Lifecycle states of a guest reservation."""

    ACTIVE = "active"
    PAID = "paid"
    CANCELLED = "cancelled"


class PaymentMethod(StrEnum):
    """Accepted settlement channels."""

    CARD = "Credit / Debit Card"
    UPI = "UPI"
    WALLET = "Paytm / PhonePe"
    CASH = "Cash"


class MenuCategory(StrEnum):
    """Restaurant culinary sections."""

    BEVERAGES = "Beverages"
    SOUPS = "Soups"
    MAIN_COURSE = "Main Course"
    ROTI = "Roti"
    RICE = "Rice"
    SOUTH_INDIAN = "South Indian"
    ICE_CREAM = "Ice Cream"
