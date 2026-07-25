"""
Parses raw iCal text into Reservation objects.

Airbnb and Booking.com iCal feeds don't include the guest's real name
or the rate in most cases (privacy), so this parser extracts what's
reliably present (UID, DTSTART, DTEND, SUMMARY) and leaves rate/guest
enrichment to be filled in from the platform's own dashboard export or
left as a placeholder the ops team fills manually in Sheets — this is
called out explicitly in docs/architecture.md as a known platform
limitation, not something this pipeline can silently work around.
"""

from __future__ import annotations

from datetime import datetime

from icalendar import Calendar

from src.models import BookingSource, Reservation


def parse_ical_feed(raw_text: str, property_id: str, source: BookingSource) -> list[Reservation]:
    cal = Calendar.from_ical(raw_text)
    reservations: list[Reservation] = []

    for component in cal.walk():
        if component.name != "VEVENT":
            continue

        uid = str(component.get("uid"))
        dtstart = component.get("dtstart").dt
        dtend = component.get("dtend").dt
        summary = str(component.get("summary", "Reserved"))

        if isinstance(dtstart, datetime):
            dtstart = dtstart.date()
        if isinstance(dtend, datetime):
            dtend = dtend.date()

        nights = max((dtend - dtstart).days, 0)
        if nights == 0:
            continue  # blocked date artifacts, not real stays

        reservations.append(
            Reservation(
                reservation_id=f"{source.value}-{uid}",
                property_id=property_id,
                guest_name=summary,
                check_in=dtstart,
                check_out=dtend,
                source=source,
                nightly_rate=0.0,  # enriched later from platform payout export
                nights=nights,
                raw_uid=uid,
            )
        )

    return reservations
