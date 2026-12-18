"""Core hospitality business logic decoupled from transport and UI frameworks."""

from __future__ import annotations

import logging
import secrets
from collections import defaultdict
from datetime import UTC, date, datetime, timedelta

from app.config import Settings
from app.data.catalog import MENU_CATALOG, ROOM_CATALOG, TOTAL_ROOMS, get_menu_by_category
from app.domain.enums import BookingStatus, MenuCategory, PaymentMethod, RoomType
from app.domain.exceptions import BookingStateError, NotFoundError, RoomUnavailableError, ValidationError
from app.domain.models import (
    BillSummary,
    BookingCreate,
    BookingRecord,
    DiningOrderCreate,
    DiningOrderItemRecord,
    DiningOrderRecord,
    HotelAnalytics,
    MenuItemOut,
    OrderItemRequest,
    PaymentRequest,
    RoomInfo,
    RoomRevenueStat,
    TopDishStat,
)
from app.infrastructure.repository import HotelRepository

logger = logging.getLogger(__name__)


class HotelService:
    """Orchestrates reservations, room allocation, dining orders, billing, and KPIs."""

    def __init__(self, repository: HotelRepository, settings: Settings) -> None:
        self._repo = repository
        self._settings = settings

    @staticmethod
    def _now_iso() -> str:
        return datetime.now(UTC).isoformat(timespec="seconds")

    def seed_demo_data(self) -> int:
        """Populate realistic initial records once when the database is empty."""
        if not self._settings.seed_sample_data or self._repo.count_bookings() > 0:
            return 0

        today = date.today()
        samples = [
            {
                "booking": BookingCreate(
                    guest_name="Rahul Sharma",
                    phone="9876543210",
                    address="Mumbai, Maharashtra",
                    check_in=today - timedelta(days=5),
                    check_out=today - timedelta(days=2),
                    room_type=RoomType.STANDARD_AC,
                    guests=2,
                    special_requests="High floor courtyard view",
                ),
                "orders": [(2, 2), (16, 1), (32, 3), (43, 2)],
                "pay": PaymentMethod.CARD,
            },
            {
                "booking": BookingCreate(
                    guest_name="Priya Patel",
                    phone="9123456780",
                    address="Ahmedabad, Gujarat",
                    check_in=today - timedelta(days=1),
                    check_out=today + timedelta(days=2),
                    room_type=RoomType.THREE_BED_AC,
                    guests=3,
                    special_requests="Early tea service at 7:00 AM",
                ),
                "orders": [(15, 2), (24, 1), (32, 4), (46, 2)],
                "pay": None,
            },
            {
                "booking": BookingCreate(
                    guest_name="Amit Kumar",
                    phone="9988776655",
                    address="New Delhi, Delhi",
                    check_in=today,
                    check_out=today + timedelta(days=3),
                    room_type=RoomType.STANDARD_NON_AC,
                    guests=1,
                    special_requests="Quiet wing preferred",
                ),
                "orders": [(39, 2), (3, 2)],
                "pay": None,
            },
            {
                "booking": BookingCreate(
                    guest_name="Sneha Reddy",
                    phone="9012345678",
                    address="Hyderabad, Telangana",
                    check_in=today + timedelta(days=1),
                    check_out=today + timedelta(days=5),
                    room_type=RoomType.THREE_BED_NON_AC,
                    guests=3,
                    special_requests="Extra pillows and balcony seating",
                ),
                "orders": [(27, 1), (34, 2), (14, 2)],
                "pay": None,
            },
            {
                "booking": BookingCreate(
                    guest_name="Vikram Singh",
                    phone="8765432109",
                    address="Jaipur, Rajasthan",
                    check_in=today - timedelta(days=6),
                    check_out=today - timedelta(days=4),
                    room_type=RoomType.STANDARD_AC,
                    guests=2,
                    special_requests="Airport pickup arranged",
                ),
                "orders": [(10, 2), (2, 2), (35, 1)],
                "pay": PaymentMethod.UPI,
            },
        ]

        created_count = 0
        for entry in samples:
            record = self.create_booking(entry["booking"])
            created_count += 1
            if entry["orders"]:
                self.place_dining_order(
                    record.id,
                    DiningOrderCreate(
                        items=[
                            OrderItemRequest(item_id=item_id, quantity=qty)
                            for item_id, qty in entry["orders"]
                        ]
                    ),
                )
            if entry["pay"] is not None:
                self.process_payment(
                    record.id,
                    PaymentRequest(method=entry["pay"], notes="Settled at front desk"),
                )

        logger.info("Seeded %d sample reservations into SQLite", created_count)
        return created_count

    def list_rooms(
        self,
        check_in: date | None = None,
        check_out: date | None = None,
    ) -> list[RoomInfo]:
        """Return room tiers enriched with live availability for a date window."""
        window_start = check_in or date.today()
        window_end = check_out or (window_start + timedelta(days=1))
        if window_end <= window_start:
            raise ValidationError("Check-out date must be after check-in date")

        result: list[RoomInfo] = []
        for room_type, spec in ROOM_CATALOG.items():
            occupied = self._repo.get_occupied_room_numbers(room_type, window_start, window_end)
            total = len(spec.room_numbers)
            available = max(0, total - len(occupied))
            result.append(
                RoomInfo(
                    room_type=spec.room_type,
                    name=spec.name,
                    nightly_rate=spec.nightly_rate,
                    capacity=spec.capacity,
                    floor_label=spec.floor_label,
                    tagline=spec.tagline,
                    description=spec.description,
                    amenities=list(spec.amenities),
                    accent_color=spec.accent_color,
                    total_rooms=total,
                    available_rooms=available,
                )
            )
        return result

    def list_menu(self) -> dict[MenuCategory, list[MenuItemOut]]:
        """Return all 46 restaurant dishes grouped by category."""
        grouped = get_menu_by_category()
        return {
            category: [
                MenuItemOut(
                    item_id=item.item_id,
                    name=item.name,
                    category=item.category,
                    price=item.price,
                    is_popular=item.is_popular,
                )
                for item in items
            ]
            for category, items in grouped.items()
        }

    def create_booking(self, payload: BookingCreate) -> BookingRecord:
        """Validate availability, allocate a physical room, and persist reservation."""
        spec = ROOM_CATALOG[payload.room_type]
        nights = (payload.check_out - payload.check_in).days

        created = self._repo.insert_booking_atomic(
            guest_name=payload.guest_name,
            phone=payload.phone,
            address=payload.address,
            check_in=payload.check_in,
            check_out=payload.check_out,
            nights=nights,
            room_type=payload.room_type,
            candidate_rooms=spec.room_numbers,
            nightly_rate=spec.nightly_rate,
            guests=payload.guests,
            special_requests=payload.special_requests,
            created_at=self._now_iso(),
        )
        if created is None:
            raise RoomUnavailableError(
                f"All {spec.name} rooms are booked between "
                f"{payload.check_in.isoformat()} and {payload.check_out.isoformat()}."
            )
        return created

    def get_booking(self, booking_id: int) -> BookingRecord:
        """Retrieve a reservation by ID or raise NotFoundError."""
        record = self._repo.get_booking(booking_id)
        if record is None:
            raise NotFoundError(f"Booking #{booking_id} was not found.")
        return record

    def lookup_booking(self, identifier: str) -> BookingRecord:
        """Find a booking by customer code (AG-xxxx), phone number, room no, or ID."""
        record = self._repo.find_booking_by_identifier(identifier)
        if record is None:
            raise NotFoundError(f"No reservation matched '{identifier.strip()}'.")
        return record

    def list_bookings(
        self,
        *,
        status: BookingStatus | None = None,
        room_type: RoomType | None = None,
        search: str | None = None,
    ) -> list[BookingRecord]:
        """List reservations with optional status, room type, and text search filters."""
        return self._repo.list_bookings(status=status, room_type=room_type, search=search)

    def place_dining_order(
        self, booking_id: int, payload: DiningOrderCreate
    ) -> DiningOrderRecord:
        """Attach an itemized restaurant order to an active guest stay."""
        booking = self.get_booking(booking_id)
        if booking.status != BookingStatus.ACTIVE:
            raise BookingStateError(
                f"Cannot add dining charges to {booking.customer_code} "
                f"(current status: {booking.status.value})."
            )

        merged_quantities: dict[int, int] = defaultdict(int)
        for req_item in payload.items:
            merged_quantities[req_item.item_id] += req_item.quantity

        order_items: list[DiningOrderItemRecord] = []
        total_amount = 0
        for item_id, qty in merged_quantities.items():
            menu_item = MENU_CATALOG[item_id]
            line_total = menu_item.price * qty
            total_amount += line_total
            order_items.append(
                DiningOrderItemRecord(
                    item_id=menu_item.item_id,
                    item_name=menu_item.name,
                    category=menu_item.category,
                    unit_price=menu_item.price,
                    quantity=qty,
                    line_total=line_total,
                )
            )

        return self._repo.insert_dining_order(
            booking_id=booking_id,
            items=order_items,
            total_amount=total_amount,
            created_at=self._now_iso(),
        )

    def get_bill_summary(self, booking_id: int) -> BillSummary:
        """Compute itemized room, dining, tax, and settlement summary for a booking."""
        booking = self.get_booking(booking_id)
        orders = self._repo.list_dining_orders(booking_id)
        payment = self._repo.get_payment_for_booking(booking_id)

        if payment is not None:
            room_charges = payment.room_charges
            dining_charges = payment.dining_charges
            subtotal = room_charges + dining_charges
            tax_amount = payment.tax_amount
            total_amount = payment.total_amount
        else:
            room_charges = booking.room_charges
            dining_charges = sum(order.total_amount for order in orders)
            subtotal = room_charges + dining_charges
            tax_amount = round(subtotal * self._settings.tax_rate)
            total_amount = subtotal + tax_amount

        return BillSummary(
            booking=booking,
            dining_orders=orders,
            room_charges=room_charges,
            dining_charges=dining_charges,
            subtotal=subtotal,
            tax_rate=self._settings.tax_rate,
            tax_amount=tax_amount,
            total_amount=total_amount,
            payment=payment,
        )

    def process_payment(self, booking_id: int, payload: PaymentRequest) -> BillSummary:
        """Settle an active reservation and generate a persistent payment receipt."""
        booking = self.get_booking(booking_id)
        if booking.status == BookingStatus.PAID:
            raise BookingStateError(f"Booking {booking.customer_code} is already paid.")
        if booking.status == BookingStatus.CANCELLED:
            raise BookingStateError(f"Cancelled booking {booking.customer_code} cannot be paid.")

        bill = self.get_bill_summary(booking_id)
        ref_code = f"PAY-{date.today().strftime('%Y%m%d')}-{secrets.token_hex(3).upper()}"
        self._repo.record_payment_atomic(
            booking_id=booking_id,
            method=payload.method,
            room_charges=bill.room_charges,
            dining_charges=bill.dining_charges,
            tax_amount=bill.tax_amount,
            total_amount=bill.total_amount,
            reference_code=ref_code,
            notes=payload.notes,
            paid_at=self._now_iso(),
        )
        return self.get_bill_summary(booking_id)

    def cancel_booking(self, booking_id: int) -> BookingRecord:
        """Cancel an unpaid active booking and immediately release its room."""
        booking = self.get_booking(booking_id)
        if booking.status == BookingStatus.PAID:
            raise BookingStateError("Paid reservations cannot be cancelled.")
        if booking.status == BookingStatus.CANCELLED:
            raise BookingStateError("Reservation is already cancelled.")

        updated = self._repo.update_booking_status(booking_id, BookingStatus.CANCELLED)
        assert updated is not None
        return updated

    def format_receipt_text(self, booking_id: int) -> str:
        """Render a clean plain-text invoice suitable for download or archival."""
        bill = self.get_bill_summary(booking_id)
        b = bill.booking
        cur = self._settings.currency_symbol
        lines = [
            "====================================================",
            f"            {self._settings.app_name.upper()}",
            "                 GUEST FOLIO & INVOICE",
            "====================================================",
            f"Guest Code   : {b.customer_code}",
            f"Guest Name   : {b.guest_name}",
            f"Phone        : {b.phone}",
            f"Address      : {b.address}",
            f"Room         : {b.room_label} (Room #{b.room_no})",
            f"Stay Window  : {b.check_in.isoformat()} -> {b.check_out.isoformat()} ({b.nights} nights)",
            f"Status       : {b.status.value.upper()}",
            "----------------------------------------------------",
            f"Room Charges ({b.nights} x {cur} {b.nightly_rate:,}) : {cur} {bill.room_charges:,}",
        ]
        if bill.dining_orders:
            lines.append("Restaurant Orders:")
            for order in bill.dining_orders:
                for item in order.items:
                    lines.append(
                        f"  - {item.item_name} x{item.quantity} @ {cur} {item.unit_price:,}"
                        f" = {cur} {item.line_total:,}"
                    )
        else:
            lines.append(f"Restaurant Charges                    : {cur} 0")

        tax_pct = int(round(bill.tax_rate * 100))
        lines.extend(
            [
                "----------------------------------------------------",
                f"Subtotal                              : {cur} {bill.subtotal:,}",
                f"Hospitality GST ({tax_pct}%)                 : {cur} {bill.tax_amount:,}",
                f"TOTAL AMOUNT                          : {cur} {bill.total_amount:,}",
                "====================================================",
            ]
        )
        if bill.payment is not None:
            lines.extend(
                [
                    f"Payment Ref  : {bill.payment.reference_code}",
                    f"Method       : {bill.payment.method.value}",
                    f"Settled At   : {bill.payment.paid_at}",
                    "====================================================",
                ]
            )
        return "\n".join(lines)

    def get_analytics(self) -> HotelAnalytics:
        """Compute live occupancy, revenue breakdown, and top culinary orders."""
        bookings = self._repo.list_bookings()
        today = date.today()

        active_stays = 0
        paid_stays = 0
        cancelled_stays = 0
        occupied_today: set[int] = set()
        total_room_revenue = 0
        total_dining_revenue = 0

        room_counts: dict[RoomType, int] = {rt: 0 for rt in RoomType}
        room_rev: dict[RoomType, int] = {rt: 0 for rt in RoomType}

        for b in bookings:
            if b.status == BookingStatus.ACTIVE:
                active_stays += 1
                if b.check_in <= today < b.check_out:
                    occupied_today.add(b.room_no)
            elif b.status == BookingStatus.PAID:
                paid_stays += 1
            elif b.status == BookingStatus.CANCELLED:
                cancelled_stays += 1
                continue

            total_room_revenue += b.room_charges
            total_dining_revenue += b.dining_charges
            room_counts[b.room_type] += 1
            room_rev[b.room_type] += b.room_charges + b.dining_charges

        total_tax_collected = self._repo.get_total_tax_collected()
        total_revenue = total_room_revenue + total_dining_revenue + total_tax_collected
        occupancy_rate = round((len(occupied_today) / TOTAL_ROOMS) * 100, 1) if TOTAL_ROOMS else 0.0

        revenue_by_room_type = [
            RoomRevenueStat(
                room_type=rt,
                room_label=ROOM_CATALOG[rt].name,
                bookings_count=room_counts[rt],
                revenue=room_rev[rt],
            )
            for rt in RoomType
        ]

        top_items = [
            TopDishStat(
                item_id=int(row["item_id"]),
                item_name=str(row["item_name"]),
                category=MenuCategory(str(row["category"])),
                units_sold=int(row["units_sold"]),
                revenue=int(row["revenue"]),
            )
            for row in self._repo.get_top_menu_items(limit=6)
        ]

        return HotelAnalytics(
            total_bookings=len(bookings),
            active_stays=active_stays,
            paid_stays=paid_stays,
            cancelled_stays=cancelled_stays,
            occupied_rooms=len(occupied_today),
            total_rooms=TOTAL_ROOMS,
            occupancy_rate=occupancy_rate,
            total_room_revenue=total_room_revenue,
            total_dining_revenue=total_dining_revenue,
            total_tax_collected=total_tax_collected,
            total_revenue=total_revenue,
            revenue_by_room_type=revenue_by_room_type,
            top_menu_items=top_items,
        )
