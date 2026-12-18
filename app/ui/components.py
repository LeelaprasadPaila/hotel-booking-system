"""Reusable pure-Python NiceGUI components for Aurelia Grand Hotel."""

from __future__ import annotations

from collections.abc import Callable

from nicegui import ui

from app.domain.enums import BookingStatus
from app.domain.models import BookingRecord, RoomInfo
from app.ui.theme import STATUS_BADGE_MAP, format_currency


def build_section_heading(eyebrow: str, title: str, subtitle: str = "") -> None:
    """Render a clean editorial section title block."""
    with ui.column().classes("gap-1 mb-5"):
        ui.label(eyebrow).classes(
            "text-xs font-bold uppercase tracking-[0.2em] text-[#A6741F]"
        )
        ui.label(title).classes("font-display text-2xl md:text-3xl font-bold text-[#0F1E33]")
        if subtitle:
            ui.label(subtitle).classes("text-sm text-slate-600 max-w-2xl")


def build_kpi_card(
    *,
    title: str,
    value: str,
    caption: str,
    icon: str,
    accent_class: str = "text-[#A6741F] bg-amber-50",
) -> None:
    """Render a crisp single-metric operational card."""
    with ui.card().classes(
        "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm "
        "hover:shadow-md transition-shadow"
    ):
        with ui.row().classes("w-full items-start justify-between no-wrap"):
            with ui.column().classes("gap-1"):
                ui.label(title).classes("text-xs font-semibold uppercase tracking-wider text-slate-500")
                ui.label(value).classes("text-2xl font-bold text-[#0F1E33]")
                ui.label(caption).classes("text-xs text-slate-500")
            with ui.element("div").classes(f"rounded-xl p-2.5 {accent_class}"):
                ui.icon(icon, size="22px")


def build_status_pill(status: BookingStatus) -> None:
    """Render a reservation lifecycle badge."""
    label, style_classes = STATUS_BADGE_MAP[status]
    ui.label(label).classes(
        f"text-xs font-semibold px-2.5 py-1 rounded-full {style_classes}"
    )


def build_suite_card(
    room: RoomInfo,
    *,
    currency: str,
    on_book: Callable[[RoomInfo], None],
    compact: bool = False,
) -> None:
    """Render a luxury room category card with live availability and direct booking CTA."""
    with ui.card().classes(
        "w-full h-full flex flex-col justify-between rounded-2xl border border-[#E5DDD0] "
        "bg-white p-0 overflow-hidden shadow-sm hover:shadow-lg transition-all"
    ):
        # Top visual band using room tier accent color
        with ui.element("div").style(
            f"background: linear-gradient(135deg, #091322 0%, {room.accent_color} 100%);"
        ).classes("w-full p-5 text-white"):
            with ui.row().classes("w-full items-center justify-between no-wrap"):
                ui.label(room.floor_label).classes(
                    "text-[11px] font-semibold uppercase tracking-widest text-amber-200"
                )
                avail_color = (
                    "bg-emerald-500/20 text-emerald-100 border border-emerald-300/40"
                    if room.available_rooms > 0
                    else "bg-rose-500/25 text-rose-100 border border-rose-300/40"
                )
                ui.label(f"{room.available_rooms}/{room.total_rooms} available").classes(
                    f"text-xs font-semibold px-2.5 py-0.5 rounded-full {avail_color}"
                )

            ui.label(room.name).classes("font-display text-xl font-bold mt-2")
            ui.label(room.tagline).classes("text-xs text-slate-200 mt-0.5")

        # Card body
        with ui.column().classes("w-full p-5 gap-3 flex-grow"):
            with ui.row().classes("w-full items-baseline justify-between"):
                with ui.row().classes("items-baseline gap-1"):
                    ui.label(format_currency(room.nightly_rate, currency)).classes(
                        "text-xl font-bold text-[#0F1E33]"
                    )
                    ui.label("/ night").classes("text-xs text-slate-500")
                with ui.row().classes("items-center gap-1 text-xs text-slate-600"):
                    ui.icon("group", size="16px").classes("text-[#A6741F]")
                    ui.label(f"Up to {room.capacity} guests")

            if not compact:
                ui.label(room.description).classes("text-sm text-slate-600 leading-relaxed")

            shown_amenities = room.amenities[:4] if compact else room.amenities
            with ui.row().classes("w-full gap-1.5 flex-wrap"):
                for amenity in shown_amenities:
                    ui.label(amenity).classes(
                        "text-[11px] font-medium px-2.5 py-1 rounded-full "
                        "bg-[#FAF7F2] text-slate-700 border border-[#E5DDD0]"
                    )

        # Action footer
        with ui.row().classes("w-full px-5 pb-5 pt-1"):
            btn = ui.button(
                "Reserve Suite" if room.available_rooms > 0 else "Fully Booked",
                icon="event_available" if room.available_rooms > 0 else "block",
                on_click=lambda _e, r=room: on_book(r),
            ).classes("w-full rounded-xl font-semibold")
            if room.available_rooms > 0:
                btn.props("color=primary unelevated no-caps")
            else:
                btn.props("disable outline no-caps")


def build_arrival_card(
    booking: BookingRecord,
    *,
    currency: str,
    on_open_folio: Callable[[BookingRecord], None],
) -> None:
    """Render a recent guest arrival summary card."""
    with ui.card().classes(
        "w-full rounded-2xl border border-[#E5DDD0] bg-white p-5 shadow-sm "
        "hover:border-[#C5942E] transition-colors"
    ):
        with ui.row().classes("w-full items-center justify-between no-wrap"):
            ui.label(booking.customer_code).classes(
                "text-xs font-bold tracking-wider text-[#A6741F]"
            )
            build_status_pill(booking.status)

        ui.label(booking.guest_name).classes("text-base font-bold text-[#0F1E33] mt-2")
        ui.label(f"{booking.room_label} · Room #{booking.room_no}").classes(
            "text-xs font-medium text-slate-600"
        )
        ui.separator().classes("my-3")
        with ui.row().classes("w-full items-center justify-between text-xs text-slate-600"):
            ui.label(f"{booking.check_in.strftime('%d %b')} → {booking.check_out.strftime('%d %b')}")
            ui.label(f"{booking.nights} nights · {format_currency(booking.subtotal, currency)}").classes(
                "font-semibold text-[#0F1E33]"
            )
        ui.button(
            "Open Folio",
            icon="receipt_long",
            on_click=lambda _e, b=booking: on_open_folio(b),
        ).props("flat dense color=primary no-caps").classes("mt-2 -ml-2 text-xs font-semibold")
