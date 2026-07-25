from datetime import date

from src.cleaning_dispatch.scheduler import dispatch_cleanings_for_day
from src.cleaning_dispatch.whatsapp_client import WhatsAppClient
from src.google_clients.calendar_client import GoogleCalendarClient
from src.models import BookingSource, Property, PropertySize, Reservation


def _property() -> Property:
    return Property(
        property_id="RFC-002",
        name="Studio #2",
        size=PropertySize.STUDIO,
        bedrooms=0,
        commission_rate=0.15,
        base_cleaning_cost=15000,
        whatsapp_staff_group_id="+221770000002",
        owner_name="Moussa Sow",
        owner_email="moussa@example.com",
    )


def test_dispatch_sends_one_whatsapp_message_per_checkout():
    prop = _property()
    properties = {prop.property_id: prop}

    calendar_client = GoogleCalendarClient(dry_run=True)
    whatsapp_client = WhatsAppClient(dry_run=True)

    checkout_day = date(2026, 7, 14)
    reservation = Reservation(
        reservation_id="res-1",
        property_id=prop.property_id,
        guest_name="Jane Doe",
        check_in=date(2026, 7, 10),
        check_out=checkout_day,
        source=BookingSource.AIRBNB,
        nightly_rate=30000,
        nights=4,
    )
    calendar_client.upsert_reservation_event(reservation, prop)

    tasks = dispatch_cleanings_for_day(checkout_day, properties, calendar_client, whatsapp_client)

    assert len(tasks) == 1
    assert tasks[0].checklist_sent is True
    assert len(whatsapp_client.sent_messages) == 1
    assert whatsapp_client.sent_messages[0]["to"] == prop.whatsapp_staff_group_id


def test_no_dispatch_when_no_checkouts_that_day():
    prop = _property()
    properties = {prop.property_id: prop}
    calendar_client = GoogleCalendarClient(dry_run=True)
    whatsapp_client = WhatsAppClient(dry_run=True)

    tasks = dispatch_cleanings_for_day(
        date(2026, 8, 1), properties, calendar_client, whatsapp_client
    )

    assert tasks == []
    assert whatsapp_client.sent_messages == []


def test_dispatch_skips_checkout_for_a_property_not_in_the_properties_dict():
    """A Calendar event can, in principle, reference a property_id that
    isn't in the `properties` map passed to this run (e.g. a property
    removed from the portfolio but with a stale Calendar event). This
    must be skipped, not crash the whole daily dispatch."""
    stray_prop = _property()
    calendar_client = GoogleCalendarClient(dry_run=True)
    whatsapp_client = WhatsAppClient(dry_run=True)

    checkout_day = date(2026, 7, 20)
    reservation = Reservation(
        reservation_id="res-stray",
        property_id=stray_prop.property_id,
        guest_name="John Doe",
        check_in=date(2026, 7, 18),
        check_out=checkout_day,
        source=BookingSource.AIRBNB,
        nightly_rate=20000,
        nights=2,
    )
    calendar_client.upsert_reservation_event(reservation, stray_prop)

    # Note: empty properties dict, so stray_prop.property_id can't resolve.
    tasks = dispatch_cleanings_for_day(checkout_day, {}, calendar_client, whatsapp_client)

    assert tasks == []
    assert whatsapp_client.sent_messages == []

