"""SQLite repository implementing persistence for bookings, dining, and payments."""

from __future__ import annotations

import sqlite3
from datetime import date

from app.data.catalog import ROOM_CATALOG
from app.domain.enums import BookingStatus, MenuCategory, PaymentMethod, RoomType
from app.domain.models import (
    BookingRecord,
    DiningOrderItemRecord,
    DiningOrderRecord,
    PaymentRecord,
)
from app.infrastructure.database import DatabaseManager

_BOOKING_SELECT = """
SELECT
    b.id,
    b.customer_code,
    b.guest_name,
    b.phone,
    b.address,
    b.check_in,
    b.check_out,
    b.nights,
    b.room_type,
    b.room_no,
    b.nightly_rate,
    b.guests,
    b.status,
    b.special_requests,
    b.created_at,
    COALESCE((SELECT SUM(d.total_amount) FROM dining_orders d WHERE d.booking_id = b.id), 0) AS dining_charges
FROM bookings b
"""


class HotelRepository:
    """Data-access layer decoupling SQL queries from business services."""

    def __init__(self, db: DatabaseManager) -> None:
        self._db = db

    @staticmethod
    def _row_to_booking(row: sqlite3.Row) -> BookingRecord:
        room_type = RoomType(row["room_type"])
        return BookingRecord(
            id=row["id"],
            customer_code=row["customer_code"],
            guest_name=row["guest_name"],
            phone=row["phone"],
            address=row["address"],
            check_in=date.fromisoformat(row["check_in"]),
            check_out=date.fromisoformat(row["check_out"]),
            nights=row["nights"],
            room_type=room_type,
            room_label=ROOM_CATALOG[room_type].name,
            room_no=row["room_no"],
            nightly_rate=row["nightly_rate"],
            guests=row["guests"],
            status=BookingStatus(row["status"]),
            dining_charges=row["dining_charges"],
            special_requests=row["special_requests"],
            created_at=row["created_at"],
        )

    @staticmethod
    def _row_to_payment(row: sqlite3.Row) -> PaymentRecord:
        return PaymentRecord(
            id=row["id"],
            booking_id=row["booking_id"],
            method=PaymentMethod(row["method"]),
            room_charges=row["room_charges"],
            dining_charges=row["dining_charges"],
            tax_amount=row["tax_amount"],
            total_amount=row["total_amount"],
            reference_code=row["reference_code"],
            notes=row["notes"],
            paid_at=row["paid_at"],
        )

    def count_bookings(self) -> int:
        """Return total number of stored reservations."""
        with self._db.connection() as conn:
            row = conn.execute("SELECT COUNT(*) AS cnt FROM bookings").fetchone()
            return int(row["cnt"])

    def get_occupied_room_numbers(
        self,
        room_type: RoomType,
        check_in: date,
        check_out: date,
        *,
        conn: sqlite3.Connection | None = None,
    ) -> set[int]:
        """Return room numbers of a category booked for overlapping active dates."""
        sql = """
            SELECT room_no
            FROM bookings
            WHERE room_type = ?
              AND status = ?
              AND check_in < ?
              AND check_out > ?
        """
        params = (
            room_type.value,
            BookingStatus.ACTIVE.value,
            check_out.isoformat(),
            check_in.isoformat(),
        )
        if conn is not None:
            rows = conn.execute(sql, params).fetchall()
            return {int(r["room_no"]) for r in rows}

        with self._db.connection() as own_conn:
            rows = own_conn.execute(sql, params).fetchall()
            return {int(r["room_no"]) for r in rows}

    def next_customer_code(self, conn: sqlite3.Connection) -> str:
        """Generate the next sequential customer code (e.g., AG-1001)."""
        row = conn.execute("SELECT COALESCE(MAX(id), 0) AS max_id FROM bookings").fetchone()
        next_num = 1001 + int(row["max_id"])
        return f"AG-{next_num}"

    def insert_booking_atomic(
        self,
        *,
        guest_name: str,
        phone: str,
        address: str,
        check_in: date,
        check_out: date,
        nights: int,
        room_type: RoomType,
        candidate_rooms: tuple[int, ...],
        nightly_rate: int,
        guests: int,
        special_requests: str,
        created_at: str,
        status: BookingStatus = BookingStatus.ACTIVE,
    ) -> BookingRecord | None:
        """Atomically allocate an available room and insert the booking row."""
        with self._db.connection(immediate=True) as conn:
            occupied = self.get_occupied_room_numbers(
                room_type, check_in, check_out, conn=conn
            )
            available = [rn for rn in candidate_rooms if rn not in occupied]
            if not available:
                return None

            room_no = available[0]
            customer_code = self.next_customer_code(conn)
            cursor = conn.execute(
                """
                INSERT INTO bookings (
                    customer_code, guest_name, phone, address,
                    check_in, check_out, nights, room_type, room_no,
                    nightly_rate, guests, status, special_requests, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    customer_code,
                    guest_name,
                    phone,
                    address,
                    check_in.isoformat(),
                    check_out.isoformat(),
                    nights,
                    room_type.value,
                    room_no,
                    nightly_rate,
                    guests,
                    status.value,
                    special_requests,
                    created_at,
                ),
            )
            row = conn.execute(
                f"{_BOOKING_SELECT} WHERE b.id = ?", (cursor.lastrowid,)
            ).fetchone()
            assert row is not None
            return self._row_to_booking(row)

    def get_booking(self, booking_id: int) -> BookingRecord | None:
        """Fetch a reservation by primary key ID."""
        with self._db.connection() as conn:
            row = conn.execute(
                f"{_BOOKING_SELECT} WHERE b.id = ?", (booking_id,)
            ).fetchone()
            return self._row_to_booking(row) if row else None

    def find_booking_by_identifier(self, identifier: str) -> BookingRecord | None:
        """Resolve a reservation by customer code, phone number, active room, or ID."""
        token = identifier.strip()
        if not token:
            return None

        with self._db.connection() as conn:
            # 1. Exact customer code (case-insensitive)
            row = conn.execute(
                f"{_BOOKING_SELECT} WHERE UPPER(b.customer_code) = UPPER(?)",
                (token,),
            ).fetchone()
            if row:
                return self._row_to_booking(row)

            # 2. Phone number (digits normalized, active booking prioritized)
            digits = "".join(ch for ch in token if ch.isdigit())
            if len(digits) >= 7:
                row = conn.execute(
                    f"""
                    {_BOOKING_SELECT}
                    WHERE b.phone = ?
                    ORDER BY CASE WHEN b.status = 'active' THEN 0 ELSE 1 END, b.id DESC
                    LIMIT 1
                    """,
                    (digits,),
                ).fetchone()
                if row:
                    return self._row_to_booking(row)

            # 3. Active room number or exact integer booking ID
            if token.isdigit():
                num = int(token)
                row = conn.execute(
                    f"""
                    {_BOOKING_SELECT}
                    WHERE (b.room_no = ? AND b.status = 'active') OR b.id = ?
                    ORDER BY CASE WHEN b.room_no = ? AND b.status = 'active' THEN 0 ELSE 1 END
                    LIMIT 1
                    """,
                    (num, num, num),
                ).fetchone()
                if row:
                    return self._row_to_booking(row)

            return None

    def list_bookings(
        self,
        *,
        status: BookingStatus | None = None,
        room_type: RoomType | None = None,
        search: str | None = None,
    ) -> list[BookingRecord]:
        """Return filtered reservations ordered newest first."""
        clauses: list[str] = []
        params: list[object] = []

        if status is not None:
            clauses.append("b.status = ?")
            params.append(status.value)
        if room_type is not None:
            clauses.append("b.room_type = ?")
            params.append(room_type.value)
        if search and search.strip():
            like = f"%{search.strip()}%"
            clauses.append(
                "(b.guest_name LIKE ? OR b.phone LIKE ? OR b.customer_code LIKE ? OR CAST(b.room_no AS TEXT) LIKE ?)"
            )
            params.extend([like, like, like, like])

        where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
        sql = f"{_BOOKING_SELECT} {where_sql} ORDER BY b.id DESC"

        with self._db.connection() as conn:
            rows = conn.execute(sql, params).fetchall()
            return [self._row_to_booking(r) for r in rows]

    def update_booking_status(self, booking_id: int, status: BookingStatus) -> BookingRecord | None:
        """Update reservation lifecycle status and return the updated record."""
        with self._db.connection() as conn:
            conn.execute(
                "UPDATE bookings SET status = ? WHERE id = ?",
                (status.value, booking_id),
            )
            row = conn.execute(
                f"{_BOOKING_SELECT} WHERE b.id = ?", (booking_id,)
            ).fetchone()
            return self._row_to_booking(row) if row else None

    def insert_dining_order(
        self,
        *,
        booking_id: int,
        items: list[DiningOrderItemRecord],
        total_amount: int,
        created_at: str,
    ) -> DiningOrderRecord:
        """Persist an itemized restaurant order inside a single transaction."""
        with self._db.connection(immediate=True) as conn:
            cursor = conn.execute(
                """
                INSERT INTO dining_orders (booking_id, total_amount, created_at)
                VALUES (?, ?, ?)
                """,
                (booking_id, total_amount, created_at),
            )
            order_id = int(cursor.lastrowid)
            conn.executemany(
                """
                INSERT INTO dining_order_items (
                    order_id, item_id, item_name, category, unit_price, quantity, line_total
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        order_id,
                        item.item_id,
                        item.item_name,
                        item.category.value,
                        item.unit_price,
                        item.quantity,
                        item.line_total,
                    )
                    for item in items
                ],
            )
            return DiningOrderRecord(
                id=order_id,
                booking_id=booking_id,
                total_amount=total_amount,
                created_at=created_at,
                items=items,
            )

    def list_dining_orders(self, booking_id: int) -> list[DiningOrderRecord]:
        """Return all itemized restaurant orders for a reservation."""
        with self._db.connection() as conn:
            orders = conn.execute(
                """
                SELECT id, booking_id, total_amount, created_at
                FROM dining_orders
                WHERE booking_id = ?
                ORDER BY id ASC
                """,
                (booking_id,),
            ).fetchall()

            if not orders:
                return []

            order_ids = [int(o["id"]) for o in orders]
            placeholders = ",".join("?" for _ in order_ids)
            item_rows = conn.execute(
                f"""
                SELECT order_id, item_id, item_name, category, unit_price, quantity, line_total
                FROM dining_order_items
                WHERE order_id IN ({placeholders})
                ORDER BY id ASC
                """,
                order_ids,
            ).fetchall()

            items_by_order: dict[int, list[DiningOrderItemRecord]] = {oid: [] for oid in order_ids}
            for row in item_rows:
                items_by_order[int(row["order_id"])].append(
                    DiningOrderItemRecord(
                        item_id=row["item_id"],
                        item_name=row["item_name"],
                        category=MenuCategory(row["category"]),
                        unit_price=row["unit_price"],
                        quantity=row["quantity"],
                        line_total=row["line_total"],
                    )
                )

            return [
                DiningOrderRecord(
                    id=int(o["id"]),
                    booking_id=int(o["booking_id"]),
                    total_amount=int(o["total_amount"]),
                    created_at=o["created_at"],
                    items=items_by_order[int(o["id"])],
                )
                for o in orders
            ]

    def record_payment_atomic(
        self,
        *,
        booking_id: int,
        method: PaymentMethod,
        room_charges: int,
        dining_charges: int,
        tax_amount: int,
        total_amount: int,
        reference_code: str,
        notes: str,
        paid_at: str,
    ) -> PaymentRecord:
        """Insert payment receipt and mark reservation as PAID atomically."""
        with self._db.connection(immediate=True) as conn:
            cursor = conn.execute(
                """
                INSERT INTO payments (
                    booking_id, method, room_charges, dining_charges,
                    tax_amount, total_amount, reference_code, notes, paid_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    booking_id,
                    method.value,
                    room_charges,
                    dining_charges,
                    tax_amount,
                    total_amount,
                    reference_code,
                    notes,
                    paid_at,
                ),
            )
            conn.execute(
                "UPDATE bookings SET status = ? WHERE id = ?",
                (BookingStatus.PAID.value, booking_id),
            )
            row = conn.execute(
                "SELECT * FROM payments WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
            assert row is not None
            return self._row_to_payment(row)

    def get_payment_for_booking(self, booking_id: int) -> PaymentRecord | None:
        """Fetch settled payment receipt for a booking if present."""
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM payments WHERE booking_id = ?", (booking_id,)
            ).fetchone()
            return self._row_to_payment(row) if row else None

    def get_top_menu_items(self, limit: int = 5) -> list[dict[str, object]]:
        """Aggregate best-selling restaurant dishes across non-cancelled bookings."""
        with self._db.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    i.item_id,
                    i.item_name,
                    i.category,
                    SUM(i.quantity) AS units_sold,
                    SUM(i.line_total) AS revenue
                FROM dining_order_items i
                JOIN dining_orders o ON o.id = i.order_id
                JOIN bookings b ON b.id = o.booking_id
                WHERE b.status != 'cancelled'
                GROUP BY i.item_id, i.item_name, i.category
                ORDER BY units_sold DESC, revenue DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
            return [dict(r) for r in rows]

    def get_total_tax_collected(self) -> int:
        """Sum persisted taxes from completed payments."""
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT COALESCE(SUM(tax_amount), 0) AS total_tax FROM payments"
            ).fetchone()
            return int(row["total_tax"])
