"""FastAPI REST endpoints with OpenAPI documentation and typed dependency injection."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Request, status

from app.domain.enums import BookingStatus, MenuCategory, RoomType
from app.domain.models import (
    BillSummary,
    BookingCreate,
    BookingRecord,
    DiningOrderCreate,
    DiningOrderRecord,
    HotelAnalytics,
    MenuItemOut,
    PaymentRequest,
    RoomInfo,
)
from app.services.hotel_service import HotelService

router = APIRouter(prefix="/api", tags=["Hotel Operations"])


def get_hotel_service(request: Request) -> HotelService:
    """Resolve the shared HotelService instance from application state."""
    return request.app.state.hotel_service


@router.get("/health", summary="Health check")
def health_check() -> dict[str, str]:
    """Return service liveness metadata."""
    return {"status": "ok", "service": "aurelia-grand-hotel"}


@router.get("/rooms", response_model=list[RoomInfo], summary="List rooms with availability")
def list_rooms(
    check_in: date | None = Query(default=None),
    check_out: date | None = Query(default=None),
    service: HotelService = Depends(get_hotel_service),
) -> list[RoomInfo]:
    """Return all room categories and available room counts for the given dates."""
    return service.list_rooms(check_in=check_in, check_out=check_out)


@router.get(
    "/menu",
    response_model=dict[MenuCategory, list[MenuItemOut]],
    summary="List restaurant menu",
)
def list_menu(
    service: HotelService = Depends(get_hotel_service),
) -> dict[MenuCategory, list[MenuItemOut]]:
    """Return the complete 46-item fine dining menu grouped by category."""
    return service.list_menu()


@router.get("/bookings", response_model=list[BookingRecord], summary="List reservations")
def list_bookings(
    status_filter: BookingStatus | None = Query(default=None, alias="status"),
    room_type: RoomType | None = Query(default=None),
    search: str | None = Query(default=None),
    service: HotelService = Depends(get_hotel_service),
) -> list[BookingRecord]:
    """Return reservations filtered by status, room category, or search term."""
    return service.list_bookings(status=status_filter, room_type=room_type, search=search)


@router.post(
    "/bookings",
    response_model=BookingRecord,
    status_code=status.HTTP_201_CREATED,
    summary="Create reservation",
)
def create_booking(
    payload: BookingCreate,
    service: HotelService = Depends(get_hotel_service),
) -> BookingRecord:
    """Validate guest details, allocate an available physical room, and save booking."""
    return service.create_booking(payload)


@router.get("/bookings/lookup", response_model=BookingRecord, summary="Lookup reservation")
def lookup_booking(
    q: str = Query(min_length=1, description="Customer code (AG-1001), phone, room no, or ID"),
    service: HotelService = Depends(get_hotel_service),
) -> BookingRecord:
    """Locate a guest reservation by customer code, phone, room number, or booking ID."""
    return service.lookup_booking(q)


@router.get("/bookings/{booking_id}", response_model=BookingRecord, summary="Get reservation")
def get_booking(
    booking_id: int,
    service: HotelService = Depends(get_hotel_service),
) -> BookingRecord:
    """Fetch a single reservation by numeric ID."""
    return service.get_booking(booking_id)


@router.post(
    "/bookings/{booking_id}/orders",
    response_model=DiningOrderRecord,
    status_code=status.HTTP_201_CREATED,
    summary="Place restaurant order",
)
def create_dining_order(
    booking_id: int,
    payload: DiningOrderCreate,
    service: HotelService = Depends(get_hotel_service),
) -> DiningOrderRecord:
    """Record an itemized restaurant order against an active reservation."""
    return service.place_dining_order(booking_id, payload)


@router.get("/bookings/{booking_id}/bill", response_model=BillSummary, summary="Get itemized bill")
def get_bill(
    booking_id: int,
    service: HotelService = Depends(get_hotel_service),
) -> BillSummary:
    """Calculate itemized room charges, dining orders, GST, and payment status."""
    return service.get_bill_summary(booking_id)


@router.post("/bookings/{booking_id}/pay", response_model=BillSummary, summary="Process payment")
def pay_booking(
    booking_id: int,
    payload: PaymentRequest,
    service: HotelService = Depends(get_hotel_service),
) -> BillSummary:
    """Settle an active reservation and return the finalized folio summary."""
    return service.process_payment(booking_id, payload)


@router.post(
    "/bookings/{booking_id}/cancel",
    response_model=BookingRecord,
    summary="Cancel reservation",
)
def cancel_booking(
    booking_id: int,
    service: HotelService = Depends(get_hotel_service),
) -> BookingRecord:
    """Cancel an unpaid reservation and release its assigned room."""
    return service.cancel_booking(booking_id)


@router.get("/analytics", response_model=HotelAnalytics, summary="Operational analytics")
def get_analytics(
    service: HotelService = Depends(get_hotel_service),
) -> HotelAnalytics:
    """Return live hotel occupancy, revenue breakdown, and top ordered menu items."""
    return service.get_analytics()
