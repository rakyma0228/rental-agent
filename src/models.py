"""
Core domain models for the Rent for Comfort automation suite.

These dataclasses are the shared vocabulary between every module:
iCal sync, booking intake, cleaning dispatch and financial reporting
all read and write the same shapes, which keeps the pipeline easy to
reason about and easy to test in isolation.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class PropertySize(str, Enum):
    """Drives both the Google Calendar color-coding and the cleaning
    checklist template that gets dispatched on WhatsApp."""

    STUDIO = "studio"
    APARTMENT = "apartment"
    LARGE_HOUSE = "large_house"


class BookingSource(str, Enum):
    AIRBNB = "airbnb"
    BOOKING_COM = "booking_com"
    DIRECT_WHATSAPP = "direct_whatsapp"


# Google Calendar "colorId" values, chosen for clear visual separation
# on a shared team calendar. See docs/architecture.md for the legend.
CALENDAR_COLOR_BY_SIZE: dict[PropertySize, str] = {
    PropertySize.STUDIO: "10",       # basil (green)
    PropertySize.APARTMENT: "9",     # blueberry (blue)
    PropertySize.LARGE_HOUSE: "11",  # tomato (red)
}


@dataclass
class Property:
    property_id: str
    name: str
    size: PropertySize
    bedrooms: int
    commission_rate: float  # e.g. 0.18 for 18% management commission
    base_cleaning_cost: float
    whatsapp_staff_group_id: str
    owner_name: str
    owner_email: str


@dataclass
class Reservation:
    reservation_id: str
    property_id: str
    guest_name: str
    check_in: date
    check_out: date
    source: BookingSource
    nightly_rate: float
    nights: int
    guest_phone: str | None = None
    raw_uid: str | None = None  # original iCal UID, for de-duplication

    @property
    def gross_revenue(self) -> float:
        return round(self.nightly_rate * self.nights, 2)


@dataclass
class CleaningTask:
    property_id: str
    reservation_id: str
    checkout_date: date
    property_size: PropertySize
    checklist_sent: bool = False
    dispatched_to: list[str] = field(default_factory=list)
