"""
Orchestrates one full iCal -> Google Calendar sync pass across all
95 properties: fetch each feed, parse it, and upsert every
reservation as a color-coded Calendar event.

Run via scripts/run_ical_sync.py, typically on a 15-30 min cron.
"""

from __future__ import annotations

import logging

from src.google_clients.calendar_client import GoogleCalendarClient
from src.ical_sync.fetcher import fetch_feed_text, load_feed_map
from src.ical_sync.parser import parse_ical_feed
from src.models import BookingSource, Property

logger = logging.getLogger(__name__)


def sync_all_properties(
    properties: dict[str, Property],
    calendar_client: GoogleCalendarClient,
    feed_map: dict[str, str] | None = None,
) -> int:
    """Returns the number of reservation events created/updated."""
    feed_map = feed_map if feed_map is not None else load_feed_map()
    total = 0

    for property_id, source_url in feed_map.items():
        prop = properties.get(property_id)
        if prop is None:
            logger.warning("Skipping unknown property_id in feed map: %s", property_id)
            continue

        # A single feed URL from Airbnb only ever contains Airbnb
        # events; we tag the source from the feed's own naming
        # convention (see data/ical_feeds.json) rather than guessing.
        source = BookingSource.AIRBNB if "airbnb" in source_url else BookingSource.BOOKING_COM

        try:
            raw = fetch_feed_text(source_url)
        except Exception:
            logger.exception("Failed to fetch iCal feed for %s", property_id)
            continue

        reservations = parse_ical_feed(raw, property_id, source)
        for reservation in reservations:
            calendar_client.upsert_reservation_event(reservation, prop)
            total += 1

    logger.info("iCal sync complete: %d reservation events processed", total)
    return total
