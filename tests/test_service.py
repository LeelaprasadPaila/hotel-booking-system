"""Unit tests for HotelService business rules, validation, and SQLite persistence."""

from __future__ import annotations

from datetime import date, timedelta

import pytest
from pydantic import ValidationError as PydanticValidationError

from app.data.catalog import ROOM_CATALOG
from app.domain.enums import BookingStatus, PaymentMethod, RoomType
from app.domain.exceptions import BookingStateError, NotFoundError, RoomUnavailableError
from app.domain.models import (
    BookingCreate,
    DiningOrderCreate,
    OrderItemRequest,
    PaymentRequest,
)
from app.services.hotel_service import HotelService


def _sample_booking(
    *,
    name: str = "Ananya Verma",
    phone: str = "+91 98765-43210",
    room_type: RoomType = RoomType.STANDARD_AC,
    offset_start: int = 1,
    nights: int = 3,
    guests: int = 2,
) -> BookingCreate:
    start = date.today() + timedelta(days=offset_start)
    end = start + timedelta(days=nights)
    return BookingCreate(
        guest_name=name,
        phone=phone,
        address="Bengaluru, Karnataka",
        check_in=start,
        check_out=end,
        room_type=room_type,
        guests=guests,
    )


def test_booking_validation_accepts_flexible_dates_and_normalizes_phone() -> None:
    booking = BookingCreate(
        guest_name="Karan Mehta",
        phone="+91 98200-11223",
        address="Pune, Maharashtra",
        check_in="10/06/2027",  # type: ignore[arg-type]
        check_out="13/06/2027",  # type: ignore[arg-type]
        room_type=RoomType.STANDARD_NON_AC,
        guests=2,
    )
    assert booking.phone == "919820011223"
    assert booking.check_in == date(2027, 6, 10)
    assert booking.check_out == date(2027, 6, 13)


def test_booking_rejects_invalid_dates_and_over_capacity() -> None:
    with pytest.raises(PydanticValidationError):
        BookingCreate(
            guest_name="Test Guest",
            phone="9876543210",
            address="Delhi",
            check_in=date(2027, 5, 10),
            check_out=date(2027, 5, 10),
            room_type=RoomType.STANDARD_AC,
        )

    with pytest.raises(PydanticValidationError):
        BookingCreate(
            guest_name="Test Guest",
            phone="9876543210",
            address="Delhi",
            check_in=date(2027, 5, 10),
            check_out=date(2027, 5, 12),
            room_type=RoomType.STANDARD_AC,
            guests=3,  # capacity is 2
        )


def test_room_allocation_exhaustion_and_cancellation_release(service: HotelService) -> None:
    capacity = len(ROOM_CATALOG[RoomType.STANDARD_NON_AC].room_numbers)
    created_ids: list[int] = []

    for idx in range(capacity):
        rec = service.create_booking(
            _sample_booking(
                name=f"Guest {idx}",
                phone=f"98765000{idx:02d}",
                room_type=RoomType.STANDARD_NON_AC,
                offset_start=2,
                nights=2,
            )
        )
        created_ids.append(rec.id)

    # All 10 rooms occupied for overlapping dates
    with pytest.raises(RoomUnavailableError):
        service.create_booking(
            _sample_booking(
                name="Overflow Guest",
                phone="9999988888",
                room_type=RoomType.STANDARD_NON_AC,
                offset_start=2,
                nights=2,
            )
        )

    # Non-overlapping dates still succeed
    future = service.create_booking(
        _sample_booking(
            name="Next Week Guest",
            phone="9999977777",
            room_type=RoomType.STANDARD_NON_AC,
            offset_start=10,
            nights=2,
        )
    )
    assert future.status == BookingStatus.ACTIVE

    # Cancelling one overlapping stay frees that physical room
    cancelled = service.cancel_booking(created_ids[0])
    assert cancelled.status == BookingStatus.CANCELLED

    replacement = service.create_booking(
        _sample_booking(
            name="Replacement Guest",
            phone="9999966666",
            room_type=RoomType.STANDARD_NON_AC,
            offset_start=2,
            nights=2,
        )
    )
    assert replacement.room_no == ROOM_CATALOG[RoomType.STANDARD_NON_AC].room_numbers[0]


def test_dining_order_billing_and_payment_lifecycle(service: HotelService) -> None:
    booking = service.create_booking(
        _sample_booking(room_type=RoomType.THREE_BED_AC, nights=2, guests=3)
    )
    # 2 nights * 5000 = 10000
    assert booking.room_charges == 10000

    # Duplicate item IDs in one order are merged cleanly
    order = service.place_dining_order(
        booking.id,
        DiningOrderCreate(
            items=[
                OrderItemRequest(item_id=16, quantity=1),  # Shahi Paneer 110
                OrderItemRequest(item_id=16, quantity=1),  # Shahi Paneer 110
                OrderItemRequest(item_id=32, quantity=4),  # Butter Naan 20*4=80
            ]
        ),
    )
    assert order.total_amount == 300
    assert len(order.items) == 2

    bill = service.get_bill_summary(booking.id)
    assert bill.room_charges == 10000
    assert bill.dining_charges == 300
    assert bill.subtotal == 10300
    assert bill.tax_amount == round(10300 * 0.12)
    assert bill.total_amount == 10300 + bill.tax_amount

    settled = service.process_payment(
        booking.id, PaymentRequest(method=PaymentMethod.UPI, notes="GPay ref")
    )
    assert settled.booking.status == BookingStatus.PAID
    assert settled.payment is not None
    assert settled.payment.reference_code.startswith("PAY-")

    # Receipt text contains key details
    receipt = service.format_receipt_text(booking.id)
    assert booking.customer_code in receipt
    assert "Shahi Paneer" in receipt
    assert settled.payment.reference_code in receipt

    # Cannot order dining or pay again once settled
    with pytest.raises(BookingStateError):
        service.place_dining_order(
            booking.id,
            DiningOrderCreate(items=[OrderItemRequest(item_id=1, quantity=1)]),
        )
    with pytest.raises(BookingStateError):
        service.process_payment(booking.id, PaymentRequest(method=PaymentMethod.CASH))


def test_seed_demo_data_is_idempotent_and_lookup_works(seeded_service: HotelService) -> None:
    assert seeded_service.seed_demo_data() == 0
    all_bookings = seeded_service.list_bookings()
    assert len(all_bookings) == 5

    found = seeded_service.lookup_booking("AG-1002")
    assert found.guest_name == "Priya Patel"

    by_phone = seeded_service.lookup_booking("9123456780")
    assert by_phone.id == found.id

    analytics = seeded_service.get_analytics()
    assert analytics.total_bookings == 5
    assert analytics.active_stays == 3
    assert analytics.paid_stays == 2
    assert len(analytics.top_menu_items) > 0

    with pytest.raises(NotFoundError):
        seeded_service.lookup_booking("DOES-NOT-EXIST")
