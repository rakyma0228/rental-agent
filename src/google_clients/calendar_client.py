"""
Thin wrapper around the Google Calendar API.

Two modes:
  * dry_run=True (default, and what the test suite / demo run uses):
    events are kept in an in-memory list, nothing leaves the machine.
  * dry_run=False: real calls via google-api-python-client, using a
    service account with a Calendar API scope.

Keeping both behind the same interface means every other module in
this repo (ical_sync, booking_intake, cleaning_dispatch) never has to
know or care which mode it's running in.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from src.config import settings
from src.models import CALENDAR_COLOR_BY_SIZE, Reservation, Property


@dataclass
class CalendarEvent:
    event_id: str
    summary: str
    start: str
    end: str
    color_id: str
    description: str = ""
    extended_properties: dict[str, Any] = field(default_factory=dict)


class GoogleCalendarClient:
    """Creates / updates / lists events, color-coded by property size."""

    def __init__(self, calendar_id: str | None = None, dry_run: bool | None = None):
        self.calendar_id = calendar_id or settings.google_calendar_id
        self.dry_run = settings.dry_run if dry_run is None else dry_run
        self._events: dict[str, CalendarEvent] = {}  # dry-run store
        self._service = None if self.dry_run else self._build_live_service()

    def _build_live_service(self):
        # Imported lazily so the package has zero hard dependency on
        # google-api-python-client when running in demo/dry-run mode.
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        import json

        info = json.loads(settings.google_service_account_json)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/calendar"]
        )
        return build("calendar", "v3", credentials=creds)

    def upsert_reservation_event(
        self, reservation: Reservation, prop: Property
    ) -> CalendarEvent:
        """Idempotent create/update, keyed on the reservation id so a
        re-synced iCal feed never produces duplicate events."""
        event_id = f"res-{reservation.reservation_id}"
        color_id = CALENDAR_COLOR_BY_SIZE[prop.size]
        summary = f"{prop.name} — {reservation.guest_name} ({reservation.source.value})"
        description = (
            f"Property: {prop.name}\n"
            f"Source: {reservation.source.value}\n"
            f"Nights: {reservation.nights}\n"
            f"Gross revenue: {reservation.gross_revenue}"
        )
        event = CalendarEvent(
            event_id=event_id,
            summary=summary,
            start=reservation.check_in.isoformat(),
            end=reservation.check_out.isoformat(),
            color_id=color_id,
            description=description,
            extended_properties={
                "propertyId": prop.property_id,
                "reservationId": reservation.reservation_id,
            },
        )

        if self.dry_run:
            self._events[event_id] = event
            return event

        body = {
            "summary": event.summary,
            "description": event.description,
            "start": {"date": event.start},
            "end": {"date": event.end},
            "colorId": event.color_id,
            "extendedProperties": {"private": event.extended_properties},
        }
        existing = self._find_live_event(event_id)
        if existing:
            self._service.events().patch(
                calendarId=self.calendar_id, eventId=existing["id"], body=body
            ).execute()
        else:
            body["id"] = self._safe_google_event_id(event_id)
            self._service.events().insert(calendarId=self.calendar_id, body=body).execute()
        return event

    def list_checkouts_on(self, day) -> list[CalendarEvent]:
        """Used by the daily cleaning dispatcher: every event whose
        checkout ("end") date matches `day`."""
        if self.dry_run:
            return [e for e in self._events.values() if e.end == day.isoformat()]

        # Live mode: query events and filter by end date.
        results = (
            self._service.events()
            .list(calendarId=self.calendar_id, singleEvents=True)
            .execute()
        )
        out = []
        for item in results.get("items", []):
            end = item.get("end", {}).get("date")
            if end == day.isoformat():
                out.append(
                    CalendarEvent(
                        event_id=item["id"],
                        summary=item.get("summary", ""),
                        start=item.get("start", {}).get("date", ""),
                        end=end,
                        color_id=item.get("colorId", ""),
                        extended_properties=item.get("extendedProperties", {}).get("private", {}),
                    )
                )
        return out

    @staticmethod
    def _safe_google_event_id(raw_id: str) -> str:
        # Google Calendar event IDs must be lowercase alphanumeric.
        return "".join(c for c in raw_id.lower() if c.isalnum())

    def _find_live_event(self, event_id: str):
        try:
            return self._service.events().get(
                calendarId=self.calendar_id, eventId=self._safe_google_event_id(event_id)
            ).execute()
        except Exception:
            return None
