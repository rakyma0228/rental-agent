"""
Payload contract for the direct-booking intake form (Tally / Typeform
/ Google Forms via Apps Script). Kept as a single Pydantic model so
the webhook validates and rejects malformed submissions before they
ever touch the Calendar or Sheets.
"""

from __future__ import annotations

from datetime import date

from pydantic import BaseModel, Field, field_validator


class DirectBookingSubmission(BaseModel):
    property_id: str
    guest_name: str
    guest_phone: str = Field(..., description="WhatsApp number, E.164 format")
    check_in: date
    check_out: date
    agreed_nightly_rate: float

    @field_validator("check_out")
    @classmethod
    def checkout_after_checkin(cls, v: date, info):
        check_in = info.data.get("check_in")
        if check_in and v <= check_in:
            raise ValueError("check_out must be after check_in")
        return v
