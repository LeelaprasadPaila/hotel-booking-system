"""End-to-end NiceGUI UI simulation tests for Aurelia Grand Hotel."""

from __future__ import annotations

from pathlib import Path

import pytest
from nicegui.testing import user_simulation

from app.config import Settings
from app.infrastructure.database import DatabaseManager
from app.infrastructure.repository import HotelRepository
from app.services.hotel_service import HotelService
from app.ui.pages import HotelDashboardSession


@pytest.mark.anyio
async def test_ui_renders_all_sections_and_books_stay(tmp_path: Path) -> None:
    settings = Settings(
        db_path=tmp_path / "ui_sim.db",
        seed_sample_data=True,
        tax_rate=0.12,
    )
    db = DatabaseManager(settings.db_path)
    repo = HotelRepository(db)
    service = HotelService(repo, settings)
    service.seed_demo_data()

    def build_page() -> None:
        HotelDashboardSession(service=service, settings=settings).build()

    try:
        async with user_simulation(root=build_page) as user:
            await user.open("/")
            await user.should_see("Aurelia Grand")
            await user.should_see("Where refined hospitality meets clean Python engineering.")
            await user.should_see("Sneha Reddy")
            await user.should_see("Available Suites & Rooms")

            # Switch to Book Stay tab and submit a reservation via UI widgets
            user.find("Book Stay").click()
            user.find("Full Name").type("Meera Nair")
            user.find("Phone Number").type("9845012345")
            user.find("City / Street Address").type("Kochi, Kerala")
            user.find("Confirm Reservation").click()

            await user.should_see("Reservation Confirmed")
            await user.should_see("AG-1006")

            # Jump to Dining, filter for Masala Tea, add 2 cups, and charge to folio
            user.find("Order Dining").click()
            await user.should_see("Restaurant Menu & Ordering")
            user.find("Search dishes").type("Masala Tea")
            await user.should_not_see("Dal Makhani")
            user.find("add-dish-2").click()
            user.find("add-dish-2").click()
            await user.should_see("Masala Tea × 2")
            user.find("Charge to Room Folio").click()
            await user.should_see("Order #6")

            # Jump to Billing and settle Meera Nair's folio
            user.find("Billing").click()
            await user.should_see("Billing & Guest Checkout")
            await user.should_see("Meera Nair")
            await user.should_see("Masala Tea × 2")
            user.find("Check Out").click()
            await user.should_see("Payment Settled")
            await user.should_see("Download Invoice (.txt)")

            # Verify Records & Analytics updates
            user.find("Records").click()
            await user.should_see("Booking Records & Live Analytics")
            await user.should_see("Reservations (6)")
    finally:
        db.close()
