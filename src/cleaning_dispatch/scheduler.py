"""
Daily job: look at every checkout happening today, and dispatch the
right cleaning checklist to the right WhatsApp staff group, based on
property size.

Run via scripts/run_daily_cleaning_check.py, typically scheduled at
09:00 local time (Africa/Dakar) — see docs/architecture.md for the
cron/Cloud Scheduler setup.
"""

from __future__ import annotations

import logging
from datetime import date

from src.cleaning_dispatch.templates import build_cleaning_message
from src.cleaning_dispatch.whatsapp_client import WhatsAppClient
from src.google_clients.calendar_client import GoogleCalendarClient
from src.models import CleaningTask, Property

logger = logging.getLogger(__name__)


def dispatch_cleanings_for_day(
    day: date,
    properties: dict[str, Property],
    calendar_client: GoogleCalendarClient,
    whatsapp_client: WhatsAppClient,
) -> list[CleaningTask]:
    checkouts = calendar_client.list_checkouts_on(day)
    tasks: list[CleaningTask] = []

    for event in checkouts:
        property_id = event.extended_properties.get("propertyId")
        reservation_id = event.extended_properties.get("reservationId", "")
        prop = properties.get(property_id) if property_id else None

        if prop is None:
            logger.warning("Checkout event %s has no matching property, skipping", event.event_id)
            continue

        message = build_cleaning_message(prop.name, day.isoformat(), prop.size)
        whatsapp_client.send_message(prop.whatsapp_staff_group_id, message)

        task = CleaningTask(
            property_id=prop.property_id,
            reservation_id=reservation_id,
            checkout_date=day,
            property_size=prop.size,
            checklist_sent=True,
            dispatched_to=[prop.whatsapp_staff_group_id],
        )
        tasks.append(task)

    logger.info("Dispatched %d cleaning checklists for %s", len(tasks), day.isoformat())
    return tasks
