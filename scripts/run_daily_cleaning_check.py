"""Entry point for the daily 'check today's checkouts, dispatch
cleaning checklists on WhatsApp' job. Scheduled every morning."""

from __future__ import annotations

import logging
from datetime import date

from scripts.seed_demo_data import load_demo_properties
from src.cleaning_dispatch.scheduler import dispatch_cleanings_for_day
from src.cleaning_dispatch.whatsapp_client import WhatsAppClient
from src.google_clients.calendar_client import GoogleCalendarClient

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def main() -> None:
    properties = load_demo_properties()
    calendar_client = GoogleCalendarClient()
    whatsapp_client = WhatsAppClient()
    dispatch_cleanings_for_day(date.today(), properties, calendar_client, whatsapp_client)


if __name__ == "__main__":
    main()
