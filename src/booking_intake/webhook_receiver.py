"""
Receives the direct-booking form submission (forwarded by a small
Tally/Typeform webhook or a Google Apps Script `onFormSubmit` trigger),
validates it, and:

  1. Creates/blocks the corresponding Google Calendar event.
  2. Appends a placeholder financial row to Google Sheets (commission
     is computed once the stay actually happens, but the row exists
     immediately so nothing is ever missed).

This is intentionally a tiny FastAPI app: one route, one job, easy to
deploy on Cloud Run / a $5 VPS, easy for a reviewer to read end to end.
"""

from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException

from src.booking_intake.form_schema import DirectBookingSubmission
from src.config import settings
from src.financial_reporting.commission_calculator import build_financial_row
from src.google_clients.calendar_client import GoogleCalendarClient
from src.google_clients.sheets_client import GoogleSheetsClient
from src.models import BookingSource, Property, Reservation

app = FastAPI(title="Rent for Comfort — Booking Intake")


def _load_property(property_id: str) -> Property:
    from scripts.seed_demo_data import load_demo_properties  # local import avoids a cycle

    properties = load_demo_properties()
    prop = properties.get(property_id)
    if prop is None:
        raise HTTPException(status_code=404, detail=f"Unknown property_id: {property_id}")
    return prop


@app.post("/webhooks/direct-booking")
def receive_direct_booking(
    submission: DirectBookingSubmission,
    x_webhook_secret: str = Header(default=""),
):
    if x_webhook_secret != settings.intake_webhook_secret:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    prop = _load_property(submission.property_id)
    nights = (submission.check_out - submission.check_in).days

    reservation = Reservation(
        reservation_id=f"direct-{submission.property_id}-{submission.check_in.isoformat()}",
        property_id=submission.property_id,
        guest_name=submission.guest_name,
        guest_phone=submission.guest_phone,
        check_in=submission.check_in,
        check_out=submission.check_out,
        source=BookingSource.DIRECT_WHATSAPP,
        nightly_rate=submission.agreed_nightly_rate,
        nights=nights,
    )

    calendar_client = GoogleCalendarClient()
    sheets_client = GoogleSheetsClient()

    event = calendar_client.upsert_reservation_event(reservation, prop)
    row = build_financial_row(reservation, prop)
    sheets_client.append_row(row)

    return {
        "status": "ok",
        "calendar_event_id": event.event_id,
        "reservation_id": reservation.reservation_id,
    }
