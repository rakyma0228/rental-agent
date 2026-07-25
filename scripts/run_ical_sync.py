"""Entry point for the recurring iCal -> Google Calendar sync job."""

from __future__ import annotations

import logging

from scripts.seed_demo_data import load_demo_properties
from src.google_clients.calendar_client import GoogleCalendarClient
from src.ical_sync.sync import sync_all_properties

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    properties = load_demo_properties()
    calendar_client = GoogleCalendarClient()
    sync_all_properties(properties, calendar_client)


if __name__ == "__main__":
    main()
