from pathlib import Path

from src.google_clients.calendar_client import GoogleCalendarClient
from src.ical_sync.sync import sync_all_properties
from src.models import Property, PropertySize

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.ics"


def _property(property_id: str) -> Property:
    return Property(
        property_id=property_id,
        name=f"Test property {property_id}",
        size=PropertySize.APARTMENT,
        bedrooms=2,
        commission_rate=0.18,
        base_cleaning_cost=25000,
        whatsapp_staff_group_id="+221770000099",
        owner_name="Owner Test",
        owner_email="owner@example.com",
    )


def test_sync_all_properties_upserts_every_parsed_reservation():
    prop = _property("RFC-001")
    properties = {prop.property_id: prop}
    feed_map = {"RFC-001": str(FIXTURE)}  # no "airbnb" in path -> tagged booking_com, fine here
    calendar_client = GoogleCalendarClient(dry_run=True)

    total = sync_all_properties(properties, calendar_client, feed_map=feed_map)

    assert total == 2  # fixture has 2 VEVENTs
    assert len(calendar_client._events) == 2


def test_sync_all_properties_skips_unknown_property_id():
    feed_map = {"RFC-999": str(FIXTURE)}  # not in `properties`
    calendar_client = GoogleCalendarClient(dry_run=True)

    total = sync_all_properties({}, calendar_client, feed_map=feed_map)

    assert total == 0
    assert calendar_client._events == {}


def test_sync_all_properties_continues_past_a_failed_fetch(tmp_path):
    prop = _property("RFC-002")
    properties = {prop.property_id: prop}
    missing_file = tmp_path / "does_not_exist.ics"
    feed_map = {"RFC-002": str(missing_file)}
    calendar_client = GoogleCalendarClient(dry_run=True)

    # Should not raise, just skip the broken feed.
    total = sync_all_properties(properties, calendar_client, feed_map=feed_map)

    assert total == 0
