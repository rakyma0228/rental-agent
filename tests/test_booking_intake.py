from fastapi.testclient import TestClient

from src.booking_intake.webhook_receiver import app
from src.config import settings

client = TestClient(app)

VALID_PAYLOAD = {
    "property_id": "RFC-001",
    "guest_name": "Awa Ndiaye",
    "guest_phone": "+221771234567",
    "check_in": "2026-08-01",
    "check_out": "2026-08-05",
    "agreed_nightly_rate": 40000,
}


def test_rejects_request_with_wrong_secret():
    response = client.post(
        "/webhooks/direct-booking",
        json=VALID_PAYLOAD,
        headers={"x-webhook-secret": "wrong-secret"},
    )
    assert response.status_code == 401


def test_rejects_request_with_missing_secret():
    response = client.post("/webhooks/direct-booking", json=VALID_PAYLOAD)
    assert response.status_code == 401


def test_valid_submission_creates_calendar_event_and_returns_ids():
    response = client.post(
        "/webhooks/direct-booking",
        json=VALID_PAYLOAD,
        headers={"x-webhook-secret": settings.intake_webhook_secret},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["reservation_id"] == "direct-RFC-001-2026-08-01"
    assert "calendar_event_id" in data


def test_unknown_property_id_returns_404():
    payload = {**VALID_PAYLOAD, "property_id": "RFC-DOES-NOT-EXIST"}
    response = client.post(
        "/webhooks/direct-booking",
        json=payload,
        headers={"x-webhook-secret": settings.intake_webhook_secret},
    )
    assert response.status_code == 404


def test_checkout_before_checkin_is_rejected_by_validation():
    payload = {**VALID_PAYLOAD, "check_in": "2026-08-05", "check_out": "2026-08-01"}
    response = client.post(
        "/webhooks/direct-booking",
        json=payload,
        headers={"x-webhook-secret": settings.intake_webhook_secret},
    )
    assert response.status_code == 422  # Pydantic validation error
