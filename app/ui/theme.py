"""Theme tokens, color configuration, and formatting helpers for NiceGUI."""

from __future__ import annotations

from nicegui import ui

from app.domain.enums import BookingStatus

PALETTE = {
    "navy": "#0F1E33",
    "navy_deep": "#091322",
    "navy_soft": "#1B3352",
    "gold": "#C5942E",
    "gold_light": "#E8C97A",
    "alabaster": "#FAF7F2",
    "sand": "#EFE8DA",
    "surface": "#FFFFFF",
    "muted": "#5E6778",
    "border": "#E5DDD0",
}

STATUS_BADGE_MAP: dict[BookingStatus, tuple[str, str]] = {
    BookingStatus.ACTIVE: ("Active Stay", "bg-amber-100 text-amber-900 border border-amber-300"),
    BookingStatus.PAID: ("Paid & Settled", "bg-emerald-100 text-emerald-900 border border-emerald-300"),
    BookingStatus.CANCELLED: ("Cancelled", "bg-slate-200 text-slate-700 border border-slate-300"),
}


def apply_hotel_theme() -> None:
    """Configure Quasar palette and warm editorial typography via Python."""
    ui.colors(
        primary=PALETTE["navy"],
        secondary=PALETTE["gold"],
        accent=PALETTE["navy_soft"],
        positive="#1F7A54",
        negative="#B42318",
        info="#1D4ED8",
        warning="#D97706",
    )
    ui.add_head_html(
        """
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700&family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap" rel="stylesheet">
        <style>
            body {
                font-family: 'Plus Jakarta Sans', system-ui, -apple-system, sans-serif;
                background-color: #FAF7F2;
                color: #0F1E33;
            }
            .font-display {
                font-family: 'Playfair Display', Georgia, serif;
            }
        </style>
        """
    )


def format_currency(amount: int, symbol: str = "Rs.") -> str:
    """Format monetary integers with thousands separators."""
    return f"{symbol} {amount:,}"
