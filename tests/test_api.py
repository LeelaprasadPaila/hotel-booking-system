"""Integration tests for FastAPI REST endpoints and NiceGUI mount."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from fastapi.testclient import TestClient

from app.api.factory import create_fastapi_app
from app.config import Settings
from app.ui.pages import register_ui


def test_health_rooms_and_menu_endpoints(api_client: TestClient) -> None:
    health = api_client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    rooms = api_client.get("/api/rooms")
    assert rooms.status_code == 200
    room_list = rooms.json()
    assert len(room_list) == 4
    assert sum(r["total_rooms"] for r in room_list) == 40

    menu = api_client.get("/api/menu")
    assert menu.status_code == 200
    menu_dict = menu.json()
    assert sum(len(items) for items in menu_dict.values()) == 46


def test_full_booking_dining_payment_api_flow(api_client: TestClient) -> None:
    check_in = (date.today() + timedelta(days=5)).isoformat()
    check_out = (date.today() + timedelta(days=7)).isoformat()

    create_resp = api_client.post(
        "/api/bookings",
        json={
            "guest_name": "Rohan Kapoor",
            "phone": "9811122233",
            "address": "Chandigarh",
            "check_in": check_in,
            "check_out": check_out,
            "room_type": "standard_ac",
            "guests": 2,
            "special_requests": "Quiet corner room",
        },
    )
    assert create_resp.status_code == 201
    booking = create_resp.json()
    booking_id = booking["id"]
    assert booking["customer_code"].startswith("AG-")
    assert booking["room_charges"] == 8000

    lookup = api_client.get("/api/bookings/lookup", params={"q": booking["customer_code"]})
    assert lookup.status_code == 200
    assert lookup.json()["id"] == booking_id

    order_resp = api_client.post(
        f"/api/bookings/{booking_id}/orders",
        json={"items": [{"item_id": 27, "quantity": 2}]},  # Dal Makhani 150*2 = 300
    )
    assert order_resp.status_code == 201
    assert order_resp.json()["total_amount"] == 300

    bill_resp = api_client.get(f"/api/bookings/{booking_id}/bill")
    assert bill_resp.status_code == 200
    bill = bill_resp.json()
    assert bill["subtotal"] == 8300
    assert bill["total_amount"] == 8300 + round(8300 * 0.12)

    pay_resp = api_client.post(
        f"/api/bookings/{booking_id}/pay",
        json={"method": "UPI", "notes": "Checked out via API"},
    )
    assert pay_resp.status_code == 200
    assert pay_resp.json()["booking"]["status"] == "paid"

    # Second payment fails with 409 Conflict
    dup_pay = api_client.post(
        f"/api/bookings/{booking_id}/pay",
        json={"method": "Cash"},
    )
    assert dup_pay.status_code == 409

    # Cancelling a paid booking fails with 409 Conflict
    cancel_paid = api_client.post(f"/api/bookings/{booking_id}/cancel")
    assert cancel_paid.status_code == 409


def test_api_validation_and_not_found_errors(api_client: TestClient) -> None:
    bad_booking = api_client.post(
        "/api/bookings",
        json={
            "guest_name": "A",  # too short
            "phone": "123",  # too short
            "address": "X",
            "check_in": "2027-05-10",
            "check_out": "2027-05-09",
            "room_type": "standard_ac",
        },
    )
    assert bad_booking.status_code == 422

    missing = api_client.get("/api/bookings/999999")
    assert missing.status_code == 404


def test_nicegui_and_openapi_routes_mounted(tmp_path: Path) -> None:
    settings = Settings(db_path=tmp_path / "ui_test.db", seed_sample_data=True)
    app = create_fastapi_app(settings)
    register_ui(app, settings)

    with TestClient(app) as client:
        docs_resp = client.get("/docs")
        assert docs_resp.status_code == 200
        assert "Swagger" in docs_resp.text or "swagger" in docs_resp.text

        ui_resp = client.get("/")
        assert ui_resp.status_code == 200
        assert "Aurelia Grand Hotel" in ui_resp.text
