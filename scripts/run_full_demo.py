"""
End-to-end demo: runs iCal sync, then the daily cleaning dispatch, on
the 95-property demo dataset — entirely in DRY_RUN mode, printing a
readable summary of what would happen in production.

    python -m scripts.run_full_demo
"""

from __future__ import annotations

from datetime import date

from scripts.seed_demo_data import load_demo_properties
from src.cleaning_dispatch.scheduler import dispatch_cleanings_for_day
from src.cleaning_dispatch.whatsapp_client import WhatsAppClient
from src.financial_reporting.commission_calculator import build_financial_row
from src.google_clients.calendar_client import GoogleCalendarClient
from src.google_clients.sheets_client import GoogleSheetsClient
from src.ical_sync.fetcher import fetch_feed_text, load_feed_map
from src.ical_sync.parser import parse_ical_feed
from src.models import BookingSource


def main() -> None:
    properties = load_demo_properties()
    print(f"Loaded {len(properties)} demo properties.\n")

    calendar_client = GoogleCalendarClient(dry_run=True)
    sheets_client = GoogleSheetsClient(dry_run=True)

    # 1. iCal sync
    feed_map = load_feed_map()
    all_reservations = []
    for property_id, path in feed_map.items():
        raw = fetch_feed_text(path)
        reservations = parse_ical_feed(raw, property_id, BookingSource.AIRBNB)
        for r in reservations:
            calendar_client.upsert_reservation_event(r, properties[property_id])
            sheets_client.append_row(build_financial_row(r, properties[property_id]))
        all_reservations.extend(reservations)

    print(
        f"Step 1 — iCal sync: {len(all_reservations)} reservation(s) synced to Calendar + Sheets."
    )
    for r in all_reservations:
        print(f"   • {r.reservation_id}: {r.check_in} → {r.check_out} ({r.nights} nights)")

    # 2. Daily cleaning dispatch, simulated for the first reservation's checkout date
    if all_reservations:
        checkout_day = all_reservations[0].check_out
        whatsapp_client = WhatsAppClient(dry_run=True)
        tasks = dispatch_cleanings_for_day(
            checkout_day, properties, calendar_client, whatsapp_client
        )

        print(f"\nStep 2 — Cleaning dispatch for {checkout_day}: {len(tasks)} checklist(s) sent.")
        for msg in whatsapp_client.sent_messages:
            print(f"   • WhatsApp → {msg['to']}")
            print("     " + msg["body"].replace("\n", "\n     "))

    print(
        f"\nStep 3 — Google Sheets: {len(sheets_client.all_rows())} "
        "financial reporting row(s) generated."
    )
    for row in sheets_client.all_rows():
        print(
            f"   • {row['property_name']}: gross revenue {row['gross_revenue']}, "
            f"commission {row['commission_amount']}, owner net payout {row['owner_net_payout']}"
        )


if __name__ == "__main__":
    main()
