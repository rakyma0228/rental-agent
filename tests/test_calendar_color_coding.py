from datetime import date

from src.google_clients.calendar_client import GoogleCalendarClient
from src.models import CALENDAR_COLOR_BY_SIZE, BookingSource, Property, PropertySize, Reservation


def _property(size: PropertySize) -> Property:
    return Property(
        property_id=f"RFC-{size.value}",
        name=f"Test {size.value}",
        size=size,
        bedrooms=1,
        commission_rate=0.15,
        base_cleaning_cost=15000,
        whatsapp_staff_group_id="+221770000000",
        owner_name="Owner",
        owner_email="owner@example.com",
    )


def _reservation(prop: Property) -> Reservation:
    return Reservation(
        reservation_id=f"res-{prop.property_id}",
        property_id=prop.property_id,
        guest_name="Guest",
        check_in=date(2026, 7, 1),
        check_out=date(2026, 7, 3),
        source=BookingSource.AIRBNB,
        nightly_rate=20000,
        nights=2,
    )


def test_each_property_size_gets_its_own_calendar_color():
    calendar_client = GoogleCalendarClient(dry_run=True)

    for size in PropertySize:
        prop = _property(size)
        event = calendar_client.upsert_reservation_event(_reservation(prop), prop)
        assert event.color_id == CALENDAR_COLOR_BY_SIZE[size]

    # And the three sizes must map to three distinct colors.
    assert len(set(CALENDAR_COLOR_BY_SIZE.values())) == 3
