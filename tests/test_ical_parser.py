from pathlib import Path

from src.ical_sync.parser import parse_ical_feed
from src.models import BookingSource

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.ics"


def test_parses_two_reservations_from_feed():
    raw = FIXTURE.read_text()
    reservations = parse_ical_feed(raw, property_id="RFC-001", source=BookingSource.AIRBNB)

    assert len(reservations) == 2
    first = reservations[0]
    assert first.property_id == "RFC-001"
    assert first.source == BookingSource.AIRBNB
    assert first.nights == 4
    assert first.check_in.isoformat() == "2026-07-10"
    assert first.check_out.isoformat() == "2026-07-14"


def test_reservation_ids_are_namespaced_by_source():
    raw = FIXTURE.read_text()
    reservations = parse_ical_feed(raw, property_id="RFC-001", source=BookingSource.AIRBNB)
    assert all(r.reservation_id.startswith("airbnb-") for r in reservations)


def test_zero_night_datetime_typed_block_is_skipped():
    """The fixture also contains a same-day DATE-TIME block (a platform
    'unavailable' artifact, not a real stay). It must be converted from
    datetime to date and then filtered out entirely, rather than showing
    up as a 0-night reservation."""
    raw = FIXTURE.read_text()
    reservations = parse_ical_feed(raw, property_id="RFC-001", source=BookingSource.AIRBNB)

    assert all(r.raw_uid != "blocked-datetime@airbnb.com" for r in reservations)
    assert all(r.nights > 0 for r in reservations)

