"""Pure-Python NiceGUI views composing the Aurelia Grand Hotel web interface."""

from __future__ import annotations

from datetime import date, timedelta

from fastapi import FastAPI
from nicegui import ui
from pydantic import ValidationError as PydanticValidationError

from app.config import Settings
from app.data.catalog import MENU_CATALOG, ROOM_CATALOG
from app.domain.enums import BookingStatus, MenuCategory, PaymentMethod, RoomType
from app.domain.exceptions import HotelError
from app.domain.models import (
    BookingCreate,
    BookingRecord,
    DiningOrderCreate,
    OrderItemRequest,
    PaymentRequest,
    RoomInfo,
    parse_flexible_date,
)
from app.services.hotel_service import HotelService
from app.ui.components import (
    build_arrival_card,
    build_kpi_card,
    build_section_heading,
    build_status_pill,
    build_suite_card,
)
from app.ui.theme import apply_hotel_theme, format_currency


class HotelDashboardSession:
    """Per-browser-tab UI state and handlers backed by HotelService."""

    def __init__(self, service: HotelService, settings: Settings) -> None:
        self._service = service
        self._settings = settings
        self._cur = settings.currency_symbol

        today = date.today()
        self.rooms_check_in: str = today.isoformat()
        self.rooms_check_out: str = (today + timedelta(days=2)).isoformat()

        # Booking form state
        self.last_created_booking: BookingRecord | None = None

        # Dining state
        self.dining_booking_id: int | None = None
        self.dining_category: str = "ALL"
        self.dining_search: str = ""
        self.dining_cart: dict[int, int] = {}

        # Billing state
        self.billing_booking_id: int | None = None

        # Records filter state
        self.records_search: str = ""
        self.records_status: str = "ALL"
        self.records_room_type: str = "ALL"

        # Bound UI widgets assigned during build()
        self.tabs: ui.tabs | None = None
        self.book_name_input: ui.input | None = None
        self.book_phone_input: ui.input | None = None
        self.book_address_input: ui.input | None = None
        self.book_checkin_input: ui.date_input | None = None
        self.book_checkout_input: ui.date_input | None = None
        self.book_room_select: ui.select | None = None
        self.book_guests_select: ui.select | None = None
        self.book_requests_input: ui.textarea | None = None
        self.dining_guest_select: ui.select | None = None
        self.billing_guest_select: ui.select | None = None
        self.billing_lookup_input: ui.input | None = None
        self.payment_method_select: ui.select | None = None
        self.payment_notes_input: ui.input | None = None

    def build(self) -> None:
        """Render the complete pure-Python hotel interface."""
        apply_hotel_theme()
        self._initialize_default_selections()

        with ui.header().classes(
            "bg-[#091322] text-white border-b border-white/10 px-4 md:px-8 py-2 shadow-md"
        ):
            with ui.row().classes("w-full max-w-7xl mx-auto items-center justify-between gap-4"):
                with ui.row().classes("items-center gap-2.5 no-wrap cursor-pointer").on(
                    "click", lambda: self._switch_tab("overview")
                ):
                    ui.icon("workspace_premium", size="28px").classes("text-[#E8C97A]")
                    with ui.column().classes("gap-0 leading-tight"):
                        ui.label("Aurelia Grand").classes(
                            "font-display text-lg font-bold tracking-wide text-white"
                        )
                        ui.label("Pure-Python Hotel Suite").classes(
                            "text-[10px] uppercase tracking-[0.18em] text-[#E8C97A]"
                        )

                self.tabs = (
                    ui.tabs()
                    .props("no-caps inline-label active-color=secondary indicator-color=secondary")
                    .classes("text-slate-200")
                )
                with self.tabs:
                    ui.tab("overview", label="Overview", icon="home")
                    ui.tab("rooms", label="Rooms", icon="king_bed")
                    ui.tab("booking", label="Book Stay", icon="event_available")
                    ui.tab("dining", label="Dining", icon="restaurant")
                    ui.tab("billing", label="Billing", icon="receipt_long")
                    ui.tab("records", label="Records", icon="analytics")

                ui.button(
                    "API Docs",
                    icon="code",
                    on_click=lambda: ui.navigate.to("/docs", new_tab=True),
                ).props("outline color=secondary dense no-caps").classes("rounded-lg px-3 text-xs")

        with ui.tab_panels(self.tabs, value="overview", animated=True).classes(
            "w-full max-w-7xl mx-auto px-4 md:px-8 py-6 bg-transparent"
        ):
            with ui.tab_panel("overview").classes("p-0"):
                self._render_overview_tab()
            with ui.tab_panel("rooms").classes("p-0"):
                self._render_rooms_tab()
            with ui.tab_panel("booking").classes("p-0"):
                self._render_booking_tab()
            with ui.tab_panel("dining").classes("p-0"):
                self._render_dining_tab()
            with ui.tab_panel("billing").classes("p-0"):
                self._render_billing_tab()
            with ui.tab_panel("records").classes("p-0"):
                self._render_records_tab()

        with ui.element("footer").classes(
            "w-full bg-[#091322] text-slate-300 border-t border-white/10 mt-12 py-6 px-6"
        ):
            with ui.row().classes(
                "w-full max-w-7xl mx-auto items-center justify-between gap-4 text-xs"
            ):
                ui.label(
                    "Aurelia Grand Hotel · Built 100% in Python (NiceGUI + FastAPI + Pydantic v2 + SQLite)"
                )
                with ui.row().classes("items-center gap-4"):
                    ui.link("Swagger OpenAPI (/docs)", "/docs", new_tab=True).classes(
                        "text-[#E8C97A] no-underline hover:underline"
                    )
                    ui.link("Health Endpoint (/api/health)", "/api/health", new_tab=True).classes(
                        "text-slate-300 no-underline hover:underline"
                    )

    def _initialize_default_selections(self) -> None:
        bookings = self._service.list_bookings()
        active = [b for b in bookings if b.status == BookingStatus.ACTIVE]
        if active:
            self.dining_booking_id = active[0].id
            self.billing_booking_id = active[0].id
        elif bookings:
            self.billing_booking_id = bookings[0].id

    def _switch_tab(self, tab_name: str) -> None:
        if self.tabs is not None:
            self.tabs.set_value(tab_name)

    def _refresh_all_views(self) -> None:
        self._render_overview_tab.refresh()
        self._render_rooms_list.refresh()
        self._render_dining_guest_selector.refresh()
        self._render_dining_orders_history.refresh()
        self._render_billing_selector.refresh()
        self._render_billing_folio.refresh()
        self._render_records_content.refresh()

    def _active_guest_options(self) -> dict[int, str]:
        active = self._service.list_bookings(status=BookingStatus.ACTIVE)
        return {
            b.id: f"{b.customer_code} · {b.guest_name} (Room #{b.room_no})"
            for b in active
        }

    def _all_guest_options(self) -> dict[int, str]:
        bookings = self._service.list_bookings()
        return {
            b.id: f"{b.customer_code} · {b.guest_name} [{b.status.value.upper()}]"
            for b in bookings
        }

    # ------------------------------------------------------------------
    # TAB 1: OVERVIEW
    # ------------------------------------------------------------------
    @ui.refreshable_method
    def _render_overview_tab(self) -> None:
        analytics = self._service.get_analytics()
        rooms = self._service.list_rooms()
        recent = self._service.list_bookings()[:3]

        # Editorial Hero Banner
        with ui.element("div").style(
            "background: linear-gradient(135deg, #091322 0%, #10223A 55%, #1E3B5E 100%);"
        ).classes("w-full rounded-3xl p-7 md:p-10 text-white shadow-lg mb-8"):
            with ui.row().classes("w-full items-center justify-between gap-8 flex-wrap lg:flex-nowrap"):
                with ui.column().classes("gap-4 max-w-2xl"):
                    ui.label("LUXURY · COMFORT · PURE PYTHON ARCHITECTURE").classes(
                        "text-[11px] font-bold tracking-[0.22em] text-[#E8C97A]"
                    )
                    ui.label("Where refined hospitality meets clean Python engineering.").classes(
                        "font-display text-3xl md:text-5xl font-bold leading-tight text-white"
                    )
                    ui.label(
                        "Manage room inventory, date-conflict-safe reservations, itemized fine dining, "
                        "GST invoicing, and operational analytics from one unified Python codebase."
                    ).classes("text-sm md:text-base text-slate-200 leading-relaxed")
                    with ui.row().classes("gap-3 pt-2"):
                        ui.button(
                            "Book a Suite",
                            icon="event_available",
                            on_click=lambda: self._switch_tab("booking"),
                        ).props("color=secondary unelevated no-caps").classes(
                            "rounded-full px-6 py-2.5 font-semibold text-[#091322]"
                        )
                        ui.button(
                            "Explore Rooms",
                            icon="king_bed",
                            on_click=lambda: self._switch_tab("rooms"),
                        ).props("outline color=white no-caps").classes("rounded-full px-6 py-2.5")

                with ui.card().classes(
                    "w-full lg:w-80 rounded-2xl bg-white/10 border border-white/15 p-5 text-white shadow-none"
                ):
                    ui.label("LIVE PROPERTY PULSE").classes(
                        "text-[11px] font-bold tracking-[0.18em] text-[#E8C97A]"
                    )
                    ui.separator().classes("my-3 bg-white/15")
                    with ui.column().classes("w-full gap-3 text-sm"):
                        with ui.row().classes("w-full justify-between"):
                            ui.label("Rooms Occupied Today").classes("text-slate-300")
                            ui.label(
                                f"{analytics.occupied_rooms} / {analytics.total_rooms}"
                            ).classes("font-bold text-white")
                        with ui.row().classes("w-full justify-between"):
                            ui.label("Occupancy Rate").classes("text-slate-300")
                            ui.label(f"{analytics.occupancy_rate:.1f}%").classes(
                                "font-bold text-[#E8C97A]"
                            )
                        with ui.row().classes("w-full justify-between"):
                            ui.label("Active Reservations").classes("text-slate-300")
                            ui.label(str(analytics.active_stays)).classes("font-bold text-white")
                        with ui.row().classes("w-full justify-between"):
                            ui.label("Gross Revenue").classes("text-slate-300")
                            ui.label(format_currency(analytics.total_revenue, self._cur)).classes(
                                "font-bold text-emerald-300"
                            )

        # KPI Strip
        with ui.grid(columns=4).classes(
            "w-full grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-10"
        ):
            build_kpi_card(
                title="Active Stays",
                value=str(analytics.active_stays),
                caption="Guests currently in-house or upcoming",
                icon="hotel",
            )
            build_kpi_card(
                title="Today's Occupancy",
                value=f"{analytics.occupancy_rate:.1f}%",
                caption=f"{analytics.occupied_rooms} of {analytics.total_rooms} rooms occupied",
                icon="door_front",
                accent_class="text-sky-700 bg-sky-50",
            )
            build_kpi_card(
                title="Dining Revenue",
                value=format_currency(analytics.total_dining_revenue, self._cur),
                caption=f"Across {len(MENU_CATALOG)} curated dishes",
                icon="restaurant_menu",
                accent_class="text-emerald-700 bg-emerald-50",
            )
            build_kpi_card(
                title="Total Revenue",
                value=format_currency(analytics.total_revenue, self._cur),
                caption=f"Includes {format_currency(analytics.total_tax_collected, self._cur)} GST",
                icon="payments",
                accent_class="text-[#A6741F] bg-amber-50",
            )

        # Suite Showcase
        build_section_heading(
            "Signature Accommodations",
            "Available Suites & Rooms",
            "Real-time inventory across 40 physical rooms (301–320 & 401–420).",
        )
        with ui.grid(columns=4).classes(
            "w-full grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-5 mb-10"
        ):
            for room in rooms:
                build_suite_card(
                    room,
                    currency=self._cur,
                    on_book=self._start_booking_from_room,
                    compact=True,
                )

        # Recent Guest Arrivals
        build_section_heading(
            "Front Desk Feed",
            "Recent Guest Reservations",
            "Click any guest card to inspect their itemized folio and dining charges.",
        )
        if not recent:
            ui.label("No reservations recorded yet. Create one in Book Stay.").classes(
                "text-sm text-slate-500"
            )
        else:
            with ui.grid(columns=3).classes("w-full grid-cols-1 md:grid-cols-3 gap-5"):
                for booking in recent:
                    build_arrival_card(
                        booking,
                        currency=self._cur,
                        on_open_folio=self._open_booking_in_billing,
                    )

    # ------------------------------------------------------------------
    # TAB 2: ROOMS & LIVE AVAILABILITY
    # ------------------------------------------------------------------
    def _render_rooms_tab(self) -> None:
        build_section_heading(
            "Accommodations",
            "Suites & Date Availability",
            "Check real room availability for any stay window and jump directly into booking.",
        )
        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm mb-6"
        ):
            with ui.row().classes("w-full items-end gap-4 flex-wrap"):
                ci_input = ui.date_input(
                    "Check-In Date", value=self.rooms_check_in
                ).props("outlined dense").classes("w-full sm:w-52")
                co_input = ui.date_input(
                    "Check-Out Date", value=self.rooms_check_out
                ).props("outlined dense").classes("w-full sm:w-52")

                def apply_window() -> None:
                    self.rooms_check_in = ci_input.value
                    self.rooms_check_out = co_input.value
                    self._render_rooms_list.refresh()

                ui.button(
                    "Check Availability",
                    icon="search",
                    on_click=apply_window,
                ).props("color=primary unelevated no-caps").classes("rounded-xl px-5 h-10")

        self._render_rooms_list()

    @ui.refreshable_method
    def _render_rooms_list(self) -> None:
        try:
            ci = parse_flexible_date(self.rooms_check_in)
            co = parse_flexible_date(self.rooms_check_out)
            rooms = self._service.list_rooms(check_in=ci, check_out=co)
        except (ValueError, HotelError) as exc:
            ui.label(f"Invalid date window: {exc}").classes(
                "text-sm text-rose-700 bg-rose-50 border border-rose-200 rounded-xl p-4"
            )
            return

        with ui.grid(columns=2).classes("w-full grid-cols-1 lg:grid-cols-2 gap-6"):
            for room in rooms:
                build_suite_card(
                    room,
                    currency=self._cur,
                    on_book=self._start_booking_from_room,
                    compact=False,
                )

    def _start_booking_from_room(self, room: RoomInfo) -> None:
        if self.book_room_select is not None:
            self.book_room_select.set_value(room.room_type.value)
        if self.book_guests_select is not None:
            current_guests = int(self.book_guests_select.value or 1)
            if current_guests > room.capacity:
                self.book_guests_select.set_value(room.capacity)
        if self.book_checkin_input is not None and self.rooms_check_in:
            self.book_checkin_input.set_value(self.rooms_check_in)
        if self.book_checkout_input is not None and self.rooms_check_out:
            self.book_checkout_input.set_value(self.rooms_check_out)
        self._render_booking_quote.refresh()
        self._switch_tab("booking")

    # ------------------------------------------------------------------
    # TAB 3: BOOK A STAY
    # ------------------------------------------------------------------
    def _render_booking_tab(self) -> None:
        build_section_heading(
            "Reservations",
            "Book Your Stay",
            "Validated with Pydantic v2 and committed atomically to SQLite to prevent double-booking.",
        )

        today = date.today()
        room_options = {
            rt.value: f"{spec.name} — {format_currency(spec.nightly_rate, self._cur)}/night (Up to {spec.capacity} guests)"
            for rt, spec in ROOM_CATALOG.items()
        }

        with ui.grid(columns=12).classes("w-full grid-cols-1 lg:grid-cols-12 gap-6 items-start"):
            # Left: Reservation Form
            with ui.card().classes(
                "lg:col-span-7 w-full rounded-2xl border border-[#E5DDD0] bg-white p-6 shadow-sm"
            ):
                ui.label("Guest & Stay Details").classes(
                    "font-display text-xl font-bold text-[#0F1E33] mb-4"
                )
                with ui.column().classes("w-full gap-4"):
                    with ui.grid(columns=2).classes("w-full grid-cols-1 sm:grid-cols-2 gap-4"):
                        self.book_name_input = ui.input(
                            "Full Name", placeholder="e.g., Ananya Verma"
                        ).props("outlined dense clearable").classes("w-full")
                        self.book_phone_input = ui.input(
                            "Phone Number", placeholder="10-digit mobile number"
                        ).props("outlined dense clearable").classes("w-full")

                    self.book_address_input = ui.input(
                        "City / Street Address", placeholder="e.g., Bengaluru, Karnataka"
                    ).props("outlined dense clearable").classes("w-full")

                    with ui.grid(columns=2).classes("w-full grid-cols-1 sm:grid-cols-2 gap-4"):
                        self.book_checkin_input = ui.date_input(
                            "Check-In Date",
                            value=today.isoformat(),
                            on_change=lambda: self._render_booking_quote.refresh(),
                        ).props("outlined dense").classes("w-full")
                        self.book_checkout_input = ui.date_input(
                            "Check-Out Date",
                            value=(today + timedelta(days=2)).isoformat(),
                            on_change=lambda: self._render_booking_quote.refresh(),
                        ).props("outlined dense").classes("w-full")

                    with ui.grid(columns=2).classes("w-full grid-cols-1 sm:grid-cols-2 gap-4"):
                        self.book_room_select = ui.select(
                            options=room_options,
                            value=RoomType.STANDARD_AC.value,
                            label="Room Category",
                            on_change=lambda: self._render_booking_quote.refresh(),
                        ).props("outlined dense").classes("w-full")
                        self.book_guests_select = ui.select(
                            options={1: "1 Guest", 2: "2 Guests", 3: "3 Guests"},
                            value=2,
                            label="Guests",
                        ).props("outlined dense").classes("w-full")

                    self.book_requests_input = ui.textarea(
                        "Special Requests (Optional)",
                        placeholder="High floor, airport pickup, extra pillows...",
                    ).props("outlined dense rows=2").classes("w-full")

                    self._render_booking_quote()

                    ui.button(
                        "Confirm Reservation",
                        icon="check_circle",
                        on_click=self._handle_create_booking,
                    ).props("color=primary unelevated no-caps").classes(
                        "w-full rounded-xl py-3 font-semibold text-base"
                    )

            # Right: Confirmation & Hotel Guarantees
            with ui.column().classes("lg:col-span-5 w-full gap-5"):
                self._render_booking_confirmation()

                with ui.card().classes(
                    "w-full rounded-2xl border border-[#E5DDD0] bg-white p-6 shadow-sm"
                ):
                    ui.label("Reservation Highlights").classes(
                        "font-display text-lg font-bold text-[#0F1E33] mb-3"
                    )
                    highlights = [
                        ("verified_user", "Atomic Room Allocation", "Locks physical rooms (301–420) across overlapping dates."),
                        ("restaurant", "Direct Room Charging", "Charge dishes from our 46-item dining menu to your Guest Code."),
                        ("receipt_long", "Transparent Folio", "Automatic 12% GST calculation and downloadable invoice."),
                    ]
                    with ui.column().classes("gap-4"):
                        for icon, title, desc in highlights:
                            with ui.row().classes("items-start gap-3 no-wrap"):
                                ui.icon(icon, size="22px").classes("text-[#A6741F] mt-0.5")
                                with ui.column().classes("gap-0.5"):
                                    ui.label(title).classes("text-sm font-semibold text-[#0F1E33]")
                                    ui.label(desc).classes("text-xs text-slate-600")

    @ui.refreshable_method
    def _render_booking_quote(self) -> None:
        if (
            self.book_checkin_input is None
            or self.book_checkout_input is None
            or self.book_room_select is None
        ):
            return
        try:
            ci = parse_flexible_date(self.book_checkin_input.value)
            co = parse_flexible_date(self.book_checkout_input.value)
            nights = (co - ci).days
            room_type = RoomType(self.book_room_select.value)
            spec = ROOM_CATALOG[room_type]
            if nights <= 0:
                raise ValueError("Check-out must be after check-in.")
            room_subtotal = nights * spec.nightly_rate
            tax = round(room_subtotal * self._settings.tax_rate)
            total = room_subtotal + tax
        except (ValueError, KeyError) as exc:
            ui.label(f"Quote preview: {exc}").classes(
                "w-full text-xs text-amber-800 bg-amber-50 border border-amber-200 rounded-xl p-3"
            )
            return

        with ui.element("div").classes(
            "w-full rounded-xl bg-[#FAF7F2] border border-[#E5DDD0] p-4"
        ):
            with ui.row().classes("w-full justify-between text-xs text-slate-600"):
                ui.label(f"{spec.name} · {nights} night(s) × {format_currency(spec.nightly_rate, self._cur)}")
                ui.label(format_currency(room_subtotal, self._cur)).classes("font-semibold")
            with ui.row().classes("w-full justify-between text-xs text-slate-600 mt-1"):
                ui.label(f"Estimated GST ({int(self._settings.tax_rate * 100)}%)")
                ui.label(format_currency(tax, self._cur)).classes("font-semibold")
            ui.separator().classes("my-2")
            with ui.row().classes("w-full justify-between text-sm font-bold text-[#0F1E33]"):
                ui.label("Estimated Stay Total")
                ui.label(format_currency(total, self._cur)).classes("text-[#A6741F]")

    @ui.refreshable_method
    def _render_booking_confirmation(self) -> None:
        if self.last_created_booking is None:
            return
        b = self.last_created_booking
        with ui.card().classes(
            "w-full rounded-2xl border-2 border-emerald-400 bg-emerald-50/70 p-6 shadow-sm"
        ):
            with ui.row().classes("items-center gap-2 text-emerald-900 mb-2"):
                ui.icon("check_circle", size="24px")
                ui.label("Reservation Confirmed").classes("font-display text-lg font-bold")
            ui.label(
                f"Guest {b.guest_name} assigned to Room #{b.room_no} ({b.room_label})."
            ).classes("text-sm text-emerald-900")
            with ui.element("div").classes(
                "w-full rounded-xl bg-white border border-emerald-200 p-3 mt-3 text-xs space-y-1"
            ):
                ui.label(f"Customer Code: {b.customer_code}").classes("font-bold text-[#0F1E33]")
                ui.label(f"Stay: {b.check_in.isoformat()} → {b.check_out.isoformat()} ({b.nights} nights)")
                ui.label(f"Room Tariff: {format_currency(b.room_charges, self._cur)}")

            with ui.row().classes("w-full gap-2 mt-4"):
                ui.button(
                    "Order Dining",
                    icon="restaurant",
                    on_click=lambda: self._open_booking_in_dining(b),
                ).props("color=primary dense unelevated no-caps").classes("rounded-lg px-3")
                ui.button(
                    "View Folio",
                    icon="receipt_long",
                    on_click=lambda: self._open_booking_in_billing(b),
                ).props("outline color=primary dense no-caps").classes("rounded-lg px-3")

    def _handle_create_booking(self) -> None:
        assert (
            self.book_name_input
            and self.book_phone_input
            and self.book_address_input
            and self.book_checkin_input
            and self.book_checkout_input
            and self.book_room_select
            and self.book_guests_select
            and self.book_requests_input
        )
        try:
            payload = BookingCreate(
                guest_name=self.book_name_input.value or "",
                phone=self.book_phone_input.value or "",
                address=self.book_address_input.value or "",
                check_in=self.book_checkin_input.value,
                check_out=self.book_checkout_input.value,
                room_type=RoomType(self.book_room_select.value),
                guests=int(self.book_guests_select.value or 1),
                special_requests=self.book_requests_input.value or "",
            )
            created = self._service.create_booking(payload)
        except PydanticValidationError as exc:
            first_msg = exc.errors()[0]["msg"]
            ui.notify(first_msg, type="negative")
            return
        except HotelError as exc:
            ui.notify(exc.message, type="negative")
            return

        self.last_created_booking = created
        self.dining_booking_id = created.id
        self.billing_booking_id = created.id

        self.book_name_input.set_value("")
        self.book_phone_input.set_value("")
        self.book_address_input.set_value("")
        self.book_requests_input.set_value("")

        self._render_booking_confirmation.refresh()
        self._refresh_all_views()
        ui.notify(
            f"Booked Room #{created.room_no} for {created.guest_name} ({created.customer_code})",
            type="positive",
        )

    def _open_booking_in_dining(self, booking: BookingRecord) -> None:
        self.dining_booking_id = booking.id
        self._render_dining_guest_selector.refresh()
        self._render_dining_orders_history.refresh()
        self._switch_tab("dining")

    def _open_booking_in_billing(self, booking: BookingRecord) -> None:
        self.billing_booking_id = booking.id
        self._render_billing_selector.refresh()
        self._render_billing_folio.refresh()
        self._switch_tab("billing")

    # ------------------------------------------------------------------
    # TAB 4: FINE DINING
    # ------------------------------------------------------------------
    def _render_dining_tab(self) -> None:
        build_section_heading(
            "In-Room & Rooftop Dining",
            "Restaurant Menu & Ordering",
            "Select an active guest stay, add dishes with quantities, and post directly to their folio.",
        )

        # Guest & Filter Bar
        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm mb-6"
        ):
            with ui.row().classes("w-full items-center justify-between gap-4 flex-wrap"):
                self._render_dining_guest_selector()

                category_options = {"ALL": "All Categories"} | {
                    c.value: c.value for c in MenuCategory
                }
                ui.select(
                    options=category_options,
                    value=self.dining_category,
                    label="Category",
                    on_change=lambda e: self._update_dining_filter(category=e.value),
                ).props("outlined dense").classes("w-full sm:w-52")

                ui.input(
                    "Search dishes",
                    placeholder="Paneer, Dosa, Tea...",
                    on_change=lambda e: self._update_dining_filter(search=e.value or ""),
                ).props("outlined dense clearable").classes("w-full sm:w-60")

        with ui.grid(columns=12).classes("w-full grid-cols-1 lg:grid-cols-12 gap-6 items-start"):
            with ui.column().classes("lg:col-span-8 w-full"):
                self._render_dining_menu_grid()

            with ui.column().classes("lg:col-span-4 w-full gap-5"):
                self._render_dining_cart()
                self._render_dining_orders_history()

    @ui.refreshable_method
    def _render_dining_guest_selector(self) -> None:
        options = self._active_guest_options()
        if self.dining_booking_id not in options:
            self.dining_booking_id = next(iter(options), None)

        if not options:
            ui.label("No active guest stays available for room service.").classes(
                "text-sm text-amber-800 bg-amber-50 px-3 py-2 rounded-lg"
            )
            return

        def on_guest_change(e) -> None:
            self.dining_booking_id = e.value
            self._render_dining_orders_history.refresh()

        self.dining_guest_select = ui.select(
            options=options,
            value=self.dining_booking_id,
            label="Active Guest Stay",
            on_change=on_guest_change,
        ).props("outlined dense").classes("w-full sm:w-80")

    def _update_dining_filter(
        self, *, category: str | None = None, search: str | None = None
    ) -> None:
        if category is not None:
            self.dining_category = category
        if search is not None:
            self.dining_search = search
        self._render_dining_menu_grid.refresh()

    @ui.refreshable_method
    def _render_dining_menu_grid(self) -> None:
        grouped = self._service.list_menu()
        search_term = self.dining_search.strip().lower()

        any_rendered = False
        for category, items in grouped.items():
            if self.dining_category != "ALL" and category.value != self.dining_category:
                continue
            filtered = [
                item for item in items if not search_term or search_term in item.name.lower()
            ]
            if not filtered:
                continue
            any_rendered = True

            with ui.card().classes(
                "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm mb-4"
            ):
                with ui.row().classes("items-center justify-between mb-3"):
                    ui.label(category.value).classes(
                        "font-display text-lg font-bold text-[#0F1E33]"
                    )
                    ui.label(f"{len(filtered)} items").classes("text-xs text-slate-500")

                with ui.grid(columns=2).classes("w-full grid-cols-1 sm:grid-cols-2 gap-3"):
                    for item in filtered:
                        qty = self.dining_cart.get(item.item_id, 0)
                        with ui.row().classes(
                            "w-full items-center justify-between p-3 rounded-xl "
                            "border border-[#EFE8DA] bg-[#FAF7F2]/60 hover:bg-[#FAF7F2]"
                        ):
                            with ui.column().classes("gap-0.5"):
                                with ui.row().classes("items-center gap-1.5"):
                                    ui.label(item.name).classes("text-sm font-semibold text-[#0F1E33]")
                                    if item.is_popular:
                                        ui.label("Popular").classes(
                                            "text-[10px] font-bold px-2 py-0.5 rounded-full "
                                            "bg-amber-100 text-amber-900"
                                        )
                                ui.label(format_currency(item.price, self._cur)).classes(
                                    "text-xs font-medium text-[#A6741F]"
                                )

                            with ui.row().classes("items-center gap-1"):
                                if qty > 0:
                                    ui.button(
                                        icon="remove",
                                        on_click=lambda _e, iid=item.item_id: self._adjust_cart(iid, -1),
                                    ).props("flat round dense size=sm color=primary").mark(
                                        f"remove-dish-{item.item_id}"
                                    )
                                    ui.label(str(qty)).classes(
                                        "text-sm font-bold w-5 text-center text-[#0F1E33]"
                                    )
                                ui.button(
                                    icon="add",
                                    on_click=lambda _e, iid=item.item_id: self._adjust_cart(iid, 1),
                                ).props("flat round dense size=sm color=secondary").mark(
                                    f"add-dish-{item.item_id}"
                                )

        if not any_rendered:
            ui.label("No menu items matched your filter.").classes("text-sm text-slate-500 p-4")

    def _adjust_cart(self, item_id: int, delta: int) -> None:
        new_qty = self.dining_cart.get(item_id, 0) + delta
        if new_qty <= 0:
            self.dining_cart.pop(item_id, None)
        else:
            self.dining_cart[item_id] = min(new_qty, 20)
        self._render_dining_menu_grid.refresh()
        self._render_dining_cart.refresh()

    @ui.refreshable_method
    def _render_dining_cart(self) -> None:
        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm"
        ):
            with ui.row().classes("w-full items-center justify-between mb-3"):
                ui.label("Current Order Cart").classes(
                    "font-display text-lg font-bold text-[#0F1E33]"
                )
                if self.dining_cart:
                    ui.button(
                        "Clear",
                        on_click=self._clear_dining_cart,
                    ).props("flat dense no-caps color=negative").classes("text-xs")

            if not self.dining_cart:
                ui.label("Add dishes from the menu to charge them to a guest room.").classes(
                    "text-xs text-slate-500 py-3"
                )
                return

            total = 0
            with ui.column().classes("w-full gap-2"):
                for item_id, qty in self.dining_cart.items():
                    dish = MENU_CATALOG[item_id]
                    line_total = dish.price * qty
                    total += line_total
                    with ui.row().classes("w-full items-center justify-between text-sm"):
                        ui.label(f"{dish.name} × {qty}").classes("text-slate-700")
                        ui.label(format_currency(line_total, self._cur)).classes(
                            "font-semibold text-[#0F1E33]"
                        )

            ui.separator().classes("my-3")
            with ui.row().classes("w-full items-center justify-between text-base font-bold"):
                ui.label("Order Total")
                ui.label(format_currency(total, self._cur)).classes("text-[#A6741F]")

            ui.button(
                "Charge to Room Folio",
                icon="room_service",
                on_click=self._submit_dining_order,
            ).props("color=primary unelevated no-caps").classes("w-full rounded-xl mt-4 py-2.5")

    def _clear_dining_cart(self) -> None:
        self.dining_cart.clear()
        self._render_dining_menu_grid.refresh()
        self._render_dining_cart.refresh()

    def _submit_dining_order(self) -> None:
        if self.dining_booking_id is None:
            ui.notify("Select an active guest stay first.", type="warning")
            return
        if not self.dining_cart:
            ui.notify("Your dining cart is empty.", type="warning")
            return

        try:
            payload = DiningOrderCreate(
                items=[
                    OrderItemRequest(item_id=item_id, quantity=qty)
                    for item_id, qty in self.dining_cart.items()
                ]
            )
            order = self._service.place_dining_order(self.dining_booking_id, payload)
        except HotelError as exc:
            ui.notify(exc.message, type="negative")
            return

        self.dining_cart.clear()
        self._render_dining_menu_grid.refresh()
        self._render_dining_cart.refresh()
        self._refresh_all_views()
        ui.notify(
            f"Added order #{order.id} ({format_currency(order.total_amount, self._cur)}) to folio.",
            type="positive",
        )

    @ui.refreshable_method
    def _render_dining_orders_history(self) -> None:
        if self.dining_booking_id is None:
            return
        try:
            bill = self._service.get_bill_summary(self.dining_booking_id)
        except HotelError:
            return

        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm"
        ):
            ui.label(f"Posted Orders · {bill.booking.customer_code}").classes(
                "text-sm font-bold text-[#0F1E33] mb-2"
            )
            if not bill.dining_orders:
                ui.label("No restaurant orders posted yet for this stay.").classes(
                    "text-xs text-slate-500"
                )
                return

            with ui.column().classes("w-full gap-3"):
                for order in bill.dining_orders:
                    with ui.element("div").classes(
                        "w-full rounded-xl bg-[#FAF7F2] border border-[#E5DDD0] p-3 text-xs"
                    ):
                        with ui.row().classes("w-full justify-between font-semibold text-[#0F1E33] mb-1"):
                            ui.label(f"Order #{order.id}")
                            ui.label(format_currency(order.total_amount, self._cur))
                        for item in order.items:
                            ui.label(
                                f"• {item.item_name} × {item.quantity} "
                                f"({format_currency(item.line_total, self._cur)})"
                            ).classes("text-slate-600")

    # ------------------------------------------------------------------
    # TAB 5: BILLING & CHECKOUT
    # ------------------------------------------------------------------
    def _render_billing_tab(self) -> None:
        build_section_heading(
            "Folios & Settlement",
            "Billing & Guest Checkout",
            "Lookup by Guest Code (AG-1002), phone number, or room number to settle or export invoices.",
        )

        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm mb-6"
        ):
            with ui.row().classes("w-full items-center gap-4 flex-wrap"):
                self._render_billing_selector()

                self.billing_lookup_input = ui.input(
                    "Find by Code / Phone / Room #",
                    placeholder="e.g., AG-1002 or 9123456780",
                ).props("outlined dense clearable").classes("w-full sm:w-72")

                ui.button(
                    "Lookup Folio",
                    icon="search",
                    on_click=self._handle_billing_lookup,
                ).props("color=primary unelevated no-caps").classes("rounded-xl px-5 h-10")

        self._render_billing_folio()

    @ui.refreshable_method
    def _render_billing_selector(self) -> None:
        options = self._all_guest_options()
        if self.billing_booking_id not in options:
            self.billing_booking_id = next(iter(options), None)

        if not options:
            ui.label("No reservations found.").classes("text-sm text-slate-500")
            return

        def on_change(e) -> None:
            self.billing_booking_id = e.value
            self._render_billing_folio.refresh()

        self.billing_guest_select = ui.select(
            options=options,
            value=self.billing_booking_id,
            label="Select Reservation",
            on_change=on_change,
        ).props("outlined dense").classes("w-full sm:w-96")

    def _handle_billing_lookup(self) -> None:
        if self.billing_lookup_input is None:
            return
        query = (self.billing_lookup_input.value or "").strip()
        if not query:
            ui.notify("Enter a customer code, phone number, or room number.", type="warning")
            return
        try:
            found = self._service.lookup_booking(query)
        except HotelError as exc:
            ui.notify(exc.message, type="negative")
            return

        self.billing_booking_id = found.id
        self._render_billing_selector.refresh()
        self._render_billing_folio.refresh()
        ui.notify(f"Loaded folio for {found.guest_name} ({found.customer_code})", type="info")

    @ui.refreshable_method
    def _render_billing_folio(self) -> None:
        if self.billing_booking_id is None:
            return
        try:
            bill = self._service.get_bill_summary(self.billing_booking_id)
        except HotelError:
            ui.label("Select a reservation to inspect its folio.").classes("text-sm text-slate-500")
            return

        b = bill.booking
        with ui.grid(columns=12).classes("w-full grid-cols-1 lg:grid-cols-12 gap-6 items-start"):
            # Itemized Folio Card
            with ui.card().classes(
                "lg:col-span-8 w-full rounded-2xl border border-[#E5DDD0] bg-white p-6 shadow-sm"
            ):
                with ui.row().classes("w-full items-start justify-between gap-4 mb-4"):
                    with ui.column().classes("gap-1"):
                        ui.label(f"Guest Folio · {b.customer_code}").classes(
                            "text-xs font-bold uppercase tracking-widest text-[#A6741F]"
                        )
                        ui.label(b.guest_name).classes(
                            "font-display text-2xl font-bold text-[#0F1E33]"
                        )
                        ui.label(f"{b.phone} · {b.address}").classes("text-xs text-slate-600")
                    build_status_pill(b.status)

                with ui.grid(columns=3).classes(
                    "w-full grid-cols-1 sm:grid-cols-3 gap-3 bg-[#FAF7F2] "
                    "border border-[#E5DDD0] rounded-xl p-4 mb-5 text-xs"
                ):
                    with ui.column().classes("gap-0.5"):
                        ui.label("Assigned Room").classes("text-slate-500")
                        ui.label(f"{b.room_label} (#{b.room_no})").classes("font-bold text-[#0F1E33]")
                    with ui.column().classes("gap-0.5"):
                        ui.label("Stay Window").classes("text-slate-500")
                        ui.label(f"{b.check_in.isoformat()} → {b.check_out.isoformat()}").classes(
                            "font-bold text-[#0F1E33]"
                        )
                    with ui.column().classes("gap-0.5"):
                        ui.label("Duration & Guests").classes("text-slate-500")
                        ui.label(f"{b.nights} nights · {b.guests} guest(s)").classes(
                            "font-bold text-[#0F1E33]"
                        )

                ui.label("Charge Breakdown").classes("text-sm font-bold text-[#0F1E33] mb-2")
                with ui.column().classes("w-full gap-2 text-sm"):
                    with ui.row().classes("w-full justify-between py-1"):
                        ui.label(
                            f"Room Tariff ({b.nights} nights × {format_currency(b.nightly_rate, self._cur)})"
                        )
                        ui.label(format_currency(bill.room_charges, self._cur)).classes(
                            "font-semibold"
                        )

                    if bill.dining_orders:
                        for order in bill.dining_orders:
                            for item in order.items:
                                with ui.row().classes(
                                    "w-full justify-between py-0.5 text-xs text-slate-600 pl-3"
                                ):
                                    ui.label(
                                        f"Dining (Order #{order.id}): {item.item_name} × {item.quantity}"
                                    )
                                    ui.label(format_currency(item.line_total, self._cur))

                    with ui.row().classes("w-full justify-between py-1"):
                        ui.label("Total Restaurant Charges")
                        ui.label(format_currency(bill.dining_charges, self._cur)).classes(
                            "font-semibold"
                        )

                    ui.separator().classes("my-2")
                    with ui.row().classes("w-full justify-between text-slate-700"):
                        ui.label("Subtotal")
                        ui.label(format_currency(bill.subtotal, self._cur)).classes("font-semibold")
                    with ui.row().classes("w-full justify-between text-slate-700"):
                        ui.label(f"Hospitality GST ({int(round(bill.tax_rate * 100))}%)")
                        ui.label(format_currency(bill.tax_amount, self._cur)).classes("font-semibold")

                    ui.separator().classes("my-2")
                    with ui.row().classes("w-full justify-between text-lg font-bold text-[#0F1E33]"):
                        ui.label("Grand Total")
                        ui.label(format_currency(bill.total_amount, self._cur)).classes(
                            "text-[#A6741F]"
                        )

            # Settlement Action Card
            with ui.card().classes(
                "lg:col-span-4 w-full rounded-2xl border border-[#E5DDD0] bg-white p-6 shadow-sm"
            ):
                ui.label("Settlement & Actions").classes(
                    "font-display text-lg font-bold text-[#0F1E33] mb-3"
                )

                if b.status == BookingStatus.ACTIVE:
                    self.payment_method_select = ui.select(
                        options={m.value: m.value for m in PaymentMethod},
                        value=PaymentMethod.CARD.value,
                        label="Payment Method",
                    ).props("outlined dense").classes("w-full mb-3")

                    self.payment_notes_input = ui.input(
                        "Payment Notes (Optional)",
                        placeholder="Last 4 digits / transaction note",
                    ).props("outlined dense").classes("w-full mb-4")

                    ui.button(
                        f"Pay {format_currency(bill.total_amount, self._cur)} & Check Out",
                        icon="verified",
                        on_click=lambda: self._handle_process_payment(b.id),
                    ).props("color=positive unelevated no-caps").classes(
                        "w-full rounded-xl py-2.5 font-semibold mb-3"
                    )

                    ui.button(
                        "Cancel Reservation",
                        icon="cancel",
                        on_click=lambda: self._confirm_cancel_dialog(b),
                    ).props("outline color=negative no-caps").classes("w-full rounded-xl")

                elif b.status == BookingStatus.PAID and bill.payment is not None:
                    p = bill.payment
                    with ui.element("div").classes(
                        "w-full rounded-xl bg-emerald-50 border border-emerald-200 p-4 text-xs space-y-1.5 mb-4"
                    ):
                        ui.label("Payment Settled").classes("text-sm font-bold text-emerald-900")
                        ui.label(f"Reference: {p.reference_code}").classes("font-semibold text-emerald-800")
                        ui.label(f"Method: {p.method.value}").classes("text-emerald-800")
                        ui.label(f"Paid At: {p.paid_at}").classes("text-emerald-700")
                        if p.notes:
                            ui.label(f"Notes: {p.notes}").classes("text-emerald-700")

                    ui.button(
                        "Download Invoice (.txt)",
                        icon="download",
                        on_click=lambda: ui.download(
                            self._service.format_receipt_text(b.id).encode("utf-8"),
                            filename=f"invoice_{b.customer_code}.txt",
                            media_type="text/plain",
                        ),
                    ).props("color=primary unelevated no-caps").classes("w-full rounded-xl py-2.5")

                else:
                    ui.label("This reservation has been cancelled and its room released.").classes(
                        "text-sm text-slate-600 bg-slate-100 rounded-xl p-4"
                    )

    def _handle_process_payment(self, booking_id: int) -> None:
        method_val = (
            self.payment_method_select.value
            if self.payment_method_select is not None
            else PaymentMethod.CARD.value
        )
        notes = (
            self.payment_notes_input.value or ""
            if self.payment_notes_input is not None
            else ""
        )
        try:
            settled = self._service.process_payment(
                booking_id,
                PaymentRequest(method=PaymentMethod(method_val), notes=notes),
            )
        except HotelError as exc:
            ui.notify(exc.message, type="negative")
            return

        self._refresh_all_views()
        ui.notify(
            f"Payment settled! Receipt {settled.payment.reference_code if settled.payment else ''}",
            type="positive",
        )

    def _confirm_cancel_dialog(self, booking: BookingRecord) -> None:
        with ui.dialog() as dialog, ui.card().classes("rounded-2xl p-6 max-w-md"):
            ui.label("Cancel Reservation?").classes("font-display text-lg font-bold text-[#0F1E33]")
            ui.label(
                f"Cancel {booking.customer_code} for {booking.guest_name} (Room #{booking.room_no})? "
                "The room will immediately become available for new guests."
            ).classes("text-sm text-slate-600 my-2")
            with ui.row().classes("w-full justify-end gap-2 mt-4"):
                ui.button("Keep Stay", on_click=dialog.close).props("flat no-caps")

                def do_cancel() -> None:
                    dialog.close()
                    try:
                        self._service.cancel_booking(booking.id)
                    except HotelError as exc:
                        ui.notify(exc.message, type="negative")
                        return
                    self._refresh_all_views()
                    ui.notify(f"Cancelled {booking.customer_code}.", type="info")

                ui.button(
                    "Confirm Cancel", on_click=do_cancel
                ).props("color=negative unelevated no-caps")
        dialog.open()

    # ------------------------------------------------------------------
    # TAB 6: RECORDS & ANALYTICS
    # ------------------------------------------------------------------
    def _render_records_tab(self) -> None:
        build_section_heading(
            "Operations & Insights",
            "Booking Records & Live Analytics",
            "Search all reservations, filter by status or room tier, and monitor hotel performance.",
        )

        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm mb-6"
        ):
            with ui.row().classes("w-full items-center gap-4 flex-wrap"):
                ui.input(
                    "Search Guest / Code / Phone / Room",
                    placeholder="Type name, AG-1001, phone...",
                    on_change=lambda e: self._update_records_filter(search=e.value or ""),
                ).props("outlined dense clearable").classes("w-full sm:w-72")

                status_opts = {"ALL": "All Statuses"} | {
                    s.value: s.value.title() for s in BookingStatus
                }
                ui.select(
                    options=status_opts,
                    value=self.records_status,
                    label="Status",
                    on_change=lambda e: self._update_records_filter(status=e.value),
                ).props("outlined dense").classes("w-full sm:w-44")

                room_opts = {"ALL": "All Room Tiers"} | {
                    rt.value: spec.name for rt, spec in ROOM_CATALOG.items()
                }
                ui.select(
                    options=room_opts,
                    value=self.records_room_type,
                    label="Room Tier",
                    on_change=lambda e: self._update_records_filter(room_type=e.value),
                ).props("outlined dense").classes("w-full sm:w-52")

                ui.button(
                    "Refresh",
                    icon="refresh",
                    on_click=self._refresh_all_views,
                ).props("outline color=primary no-caps").classes("rounded-xl h-10")

        self._render_records_content()

    def _update_records_filter(
        self,
        *,
        search: str | None = None,
        status: str | None = None,
        room_type: str | None = None,
    ) -> None:
        if search is not None:
            self.records_search = search
        if status is not None:
            self.records_status = status
        if room_type is not None:
            self.records_room_type = room_type
        self._render_records_content.refresh()

    @ui.refreshable_method
    def _render_records_content(self) -> None:
        status_arg = None if self.records_status == "ALL" else BookingStatus(self.records_status)
        room_arg = None if self.records_room_type == "ALL" else RoomType(self.records_room_type)
        records = self._service.list_bookings(
            status=status_arg,
            room_type=room_arg,
            search=self.records_search,
        )
        analytics = self._service.get_analytics()

        # Charts row
        with ui.grid(columns=2).classes("w-full grid-cols-1 lg:grid-cols-2 gap-6 mb-6"):
            with ui.card().classes(
                "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm"
            ):
                ui.label("Revenue by Room Category").classes(
                    "font-display text-base font-bold text-[#0F1E33] mb-2"
                )
                ui.echart(
                    {
                        "tooltip": {"trigger": "axis"},
                        "grid": {"left": "8%", "right": "5%", "bottom": "14%", "top": "10%", "containLabel": True},
                        "xAxis": {
                            "type": "category",
                            "data": [r.room_label for r in analytics.revenue_by_room_type],
                        },
                        "yAxis": {"type": "value"},
                        "series": [
                            {
                                "name": f"Revenue ({self._cur})",
                                "type": "bar",
                                "barWidth": "45%",
                                "itemStyle": {"color": "#10223A", "borderRadius": [6, 6, 0, 0]},
                                "data": [r.revenue for r in analytics.revenue_by_room_type],
                            }
                        ],
                    }
                ).classes("w-full h-64")

            with ui.card().classes(
                "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm"
            ):
                ui.label("Top Ordered Restaurant Dishes").classes(
                    "font-display text-base font-bold text-[#0F1E33] mb-2"
                )
                if analytics.top_menu_items:
                    ui.echart(
                        {
                            "tooltip": {"trigger": "axis"},
                            "grid": {"left": "6%", "right": "6%", "bottom": "10%", "top": "8%", "containLabel": True},
                            "xAxis": {"type": "value"},
                            "yAxis": {
                                "type": "category",
                                "inverse": True,
                                "data": [d.item_name for d in analytics.top_menu_items],
                            },
                            "series": [
                                {
                                    "name": "Units Sold",
                                    "type": "bar",
                                    "itemStyle": {"color": "#C5942E", "borderRadius": [0, 6, 6, 0]},
                                    "data": [d.units_sold for d in analytics.top_menu_items],
                                }
                            ],
                        }
                    ).classes("w-full h-64")
                else:
                    ui.label("Place dining orders to populate culinary analytics.").classes(
                        "text-sm text-slate-500 py-12 text-center"
                    )

        # Table card
        with ui.card().classes(
            "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm"
        ):
            with ui.row().classes("w-full items-center justify-between mb-3"):
                ui.label(f"Reservations ({len(records)})").classes(
                    "font-display text-lg font-bold text-[#0F1E33]"
                )
                ui.label("Select a row to jump to its Billing Folio").classes(
                    "text-xs text-slate-500"
                )

            columns = [
                {"name": "code", "label": "Code", "field": "code", "sortable": True, "align": "left"},
                {"name": "guest", "label": "Guest", "field": "guest", "sortable": True, "align": "left"},
                {"name": "phone", "label": "Phone", "field": "phone", "align": "left"},
                {"name": "room", "label": "Room", "field": "room", "sortable": True, "align": "left"},
                {"name": "room_no", "label": "Room #", "field": "room_no", "sortable": True, "align": "center"},
                {"name": "dates", "label": "Stay Dates", "field": "dates", "align": "left"},
                {"name": "nights", "label": "Nights", "field": "nights", "sortable": True, "align": "center"},
                {"name": "subtotal", "label": "Subtotal", "field": "subtotal", "sortable": True, "align": "right"},
                {"name": "status", "label": "Status", "field": "status", "sortable": True, "align": "center"},
            ]
            rows = [
                {
                    "id": b.id,
                    "code": b.customer_code,
                    "guest": b.guest_name,
                    "phone": b.phone,
                    "room": b.room_label,
                    "room_no": b.room_no,
                    "dates": f"{b.check_in.isoformat()} → {b.check_out.isoformat()}",
                    "nights": b.nights,
                    "subtotal": format_currency(b.subtotal, self._cur),
                    "status": b.status.value.upper(),
                }
                for b in records
            ]

            def on_select_row(e) -> None:
                if not e.selection:
                    return
                selected_id = int(e.selection[0]["id"])
                booking = self._service.get_booking(selected_id)
                self._open_booking_in_billing(booking)

            ui.table(
                columns=columns,
                rows=rows,
                row_key="id",
                selection="single",
                pagination={"rowsPerPage": 10},
                on_select=on_select_row,
            ).props("flat bordered").classes("w-full")


def register_ui(fastapi_app: FastAPI, settings: Settings) -> None:
    """Attach the pure-Python NiceGUI frontend onto the FastAPI application."""
    service: HotelService = fastapi_app.state.hotel_service

    def build_root() -> None:
        session = HotelDashboardSession(service=service, settings=settings)
        session.build()

    ui.run_with(
        fastapi_app,
        root=build_root,
        title=settings.app_name,
        favicon="👑",
        dark=False,
        tailwind=True,
        show_welcome_message=False,
    )
