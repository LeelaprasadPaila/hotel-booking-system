"""Pydantic v2 domain and API data contracts."""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator, model_validator

from app.data.catalog import MENU_CATALOG, ROOM_CATALOG
from app.domain.enums import BookingStatus, MenuCategory, PaymentMethod, RoomType

_PHONE_CLEAN_RE = re.compile(r"[\s\-\(\)\+]")


def parse_flexible_date(raw: Any) -> date:
    """Parse either ISO `YYYY-MM-DD` or `DD/MM/YYYY` strings into a date object."""
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    if not isinstance(raw, str):
        raise ValueError("Date must be a string in YYYY-MM-DD or DD/MM/YYYY format")

    text = raw.strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError("Invalid date format; expected YYYY-MM-DD or DD/MM/YYYY")


class BookingCreate(BaseModel):
    """Input payload for creating a new room reservation."""

    model_config = ConfigDict(str_strip_whitespace=True)

    guest_name: str = Field(min_length=2, max_length=100, description="Primary guest full name")
    phone: str = Field(min_length=7, max_length=20, description="Contact phone number")
    address: str = Field(min_length=3, max_length=200, description="Guest city or street address")
    check_in: date
    check_out: date
    room_type: RoomType
    guests: int = Field(default=1, ge=1, le=4)
    special_requests: str = Field(default="", max_length=300)

    @field_validator("phone")
    @classmethod
    def normalize_phone(cls, value: str) -> str:
        digits = _PHONE_CLEAN_RE.sub("", value)
        if not digits.isdigit() or not (10 <= len(digits) <= 15):
            raise ValueError("Phone number must contain 10 to 15 digits")
        return digits

    @field_validator("check_in", "check_out", mode="before")
    @classmethod
    def coerce_date(cls, value: Any) -> date:
        return parse_flexible_date(value)

    @model_validator(mode="after")
    def validate_stay_and_capacity(self) -> BookingCreate:
        nights = (self.check_out - self.check_in).days
        if nights <= 0:
            raise ValueError("Check-out date must be after check-in date")
        if nights > 60:
            raise ValueError("Single reservation cannot exceed 60 nights")
        spec = ROOM_CATALOG[self.room_type]
        if self.guests > spec.capacity:
            raise ValueError(
                f"{spec.name} accommodates up to {spec.capacity} guests (requested {self.guests})"
            )
        return self


class OrderItemRequest(BaseModel):
    """Single dish selection with quantity."""

    item_id: int = Field(ge=1)
    quantity: int = Field(default=1, ge=1, le=20)

    @field_validator("item_id")
    @classmethod
    def check_menu_item_exists(cls, value: int) -> int:
        if value not in MENU_CATALOG:
            raise ValueError(f"Unknown menu item ID: {value}")
        return value


class DiningOrderCreate(BaseModel):
    """Restaurant order payload attached to an active stay."""

    items: list[OrderItemRequest] = Field(min_length=1)


class PaymentRequest(BaseModel):
    """Settlement request for finalizing an active stay."""

    model_config = ConfigDict(str_strip_whitespace=True)

    method: PaymentMethod
    notes: str = Field(default="", max_length=200)


class RoomInfo(BaseModel):
    """Public room catalog entry enriched with live availability."""

    model_config = ConfigDict(from_attributes=True)

    room_type: RoomType
    name: str
    nightly_rate: int
    capacity: int
    floor_label: str
    tagline: str
    description: str
    amenities: list[str]
    accent_color: str
    total_rooms: int
    available_rooms: int


class MenuItemOut(BaseModel):
    """Serializable restaurant menu entry."""

    item_id: int
    name: str
    category: MenuCategory
    price: int
    is_popular: bool


class DiningOrderItemRecord(BaseModel):
    """Persisted dining order line item."""

    item_id: int
    item_name: str
    category: MenuCategory
    unit_price: int
    quantity: int
    line_total: int


class DiningOrderRecord(BaseModel):
    """Persisted restaurant order."""

    id: int
    booking_id: int
    total_amount: int
    created_at: str
    items: list[DiningOrderItemRecord]


class PaymentRecord(BaseModel):
    """Persisted payment receipt."""

    id: int
    booking_id: int
    method: PaymentMethod
    room_charges: int
    dining_charges: int
    tax_amount: int
    total_amount: int
    reference_code: str
    notes: str
    paid_at: str


class BookingRecord(BaseModel):
    """Full reservation record returned by repository, service, and API."""

    id: int
    customer_code: str
    guest_name: str
    phone: str
    address: str
    check_in: date
    check_out: date
    nights: int
    room_type: RoomType
    room_label: str
    room_no: int
    nightly_rate: int
    guests: int
    status: BookingStatus
    dining_charges: int = 0
    special_requests: str = ""
    created_at: str

    @computed_field
    @property
    def room_charges(self) -> int:
        """Total room tariff before dining and taxes."""
        return self.nightly_rate * self.nights

    @computed_field
    @property
    def subtotal(self) -> int:
        """Pre-tax sum of room and restaurant charges."""
        return self.room_charges + self.dining_charges


class BillSummary(BaseModel):
    """Itemized folio summary for guest checkout and receipts."""

    booking: BookingRecord
    dining_orders: list[DiningOrderRecord]
    room_charges: int
    dining_charges: int
    subtotal: int
    tax_rate: float
    tax_amount: int
    total_amount: int
    payment: PaymentRecord | None = None


class RoomRevenueStat(BaseModel):
    """Revenue and booking metrics grouped by room category."""

    room_type: RoomType
    room_label: str
    bookings_count: int
    revenue: int


class TopDishStat(BaseModel):
    """Top ordered restaurant dish metric."""

    item_id: int
    item_name: str
    category: MenuCategory
    units_sold: int
    revenue: int


class HotelAnalytics(BaseModel):
    """Live hotel operational KPIs."""

    total_bookings: int
    active_stays: int
    paid_stays: int
    cancelled_stays: int
    occupied_rooms: int
    total_rooms: int
    occupancy_rate: float
    total_room_revenue: int
    total_dining_revenue: int
    total_tax_collected: int
    total_revenue: int
    revenue_by_room_type: list[RoomRevenueStat]
    top_menu_items: list[TopDishStat]
