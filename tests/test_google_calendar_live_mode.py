from datetime import date
from types import SimpleNamespace
from unittest.mock import MagicMock

from src.google_clients.calendar_client import GoogleCalendarClient
from src.models import BookingSource, Property, PropertySize, Reservation


def _property() -> Property:
    return Property(
        property_id="RFC-050",
        name="Studio #50",
        size=PropertySize.STUDIO,
        bedrooms=0,
        commission_rate=0.15,
        base_cleaning_cost=15000,
        whatsapp_staff_group_id="+221770000050",
        owner_name="Owner 50",
        owner_email="owner50@example.com",
    )


def _reservation(prop: Property) -> Reservation:
    return Reservation(
        reservation_id="res-live-1",
        property_id=prop.property_id,
        guest_name="Live Mode Guest",
        check_in=date(2026, 9, 1),
        check_out=date(2026, 9, 3),
        source=BookingSource.AIRBNB,
        nightly_rate=20000,
        nights=2,
    )


def _live_client(monkeypatch, fake_service: MagicMock) -> GoogleCalendarClient:
    monkeypatch.setattr(GoogleCalendarClient, "_build_live_service", lambda self: fake_service)
    return GoogleCalendarClient(calendar_id="test-calendar", dry_run=False)


def test_live_mode_inserts_new_event_when_none_exists(monkeypatch):
    fake_service = MagicMock()
    # _find_live_event's .get(...).execute() raises -> event doesn't exist yet
    fake_service.events.return_value.get.return_value.execute.side_effect = Exception("404")

    client = _live_client(monkeypatch, fake_service)
    prop = _property()
    event = client.upsert_reservation_event(_reservation(prop), prop)

    assert fake_service.events.return_value.insert.called
    assert not fake_service.events.return_value.patch.called
    assert event.color_id == "10"  # studio


def test_live_mode_patches_existing_event(monkeypatch):
    fake_service = MagicMock()
    fake_service.events.return_value.get.return_value.execute.return_value = {"id": "existing-1"}

    client = _live_client(monkeypatch, fake_service)
    prop = _property()
    client.upsert_reservation_event(_reservation(prop), prop)

    assert fake_service.events.return_value.patch.called
    assert not fake_service.events.return_value.insert.called
    _, kwargs = fake_service.events.return_value.patch.call_args
    assert kwargs["eventId"] == "existing-1"


def test_live_mode_list_checkouts_on_filters_by_end_date(monkeypatch):
    fake_service = MagicMock()
    fake_service.events.return_value.list.return_value.execute.return_value = {
        "items": [
            {
                "id": "evt-1",
                "summary": "Guest A",
                "start": {"date": "2026-09-01"},
                "end": {"date": "2026-09-03"},
                "colorId": "10",
                "extendedProperties": {"private": {"propertyId": "RFC-050"}},
            },
            {
                "id": "evt-2",
                "summary": "Guest B (different checkout)",
                "start": {"date": "2026-09-05"},
                "end": {"date": "2026-09-08"},
                "colorId": "9",
            },
        ]
    }

    client = _live_client(monkeypatch, fake_service)
    results = client.list_checkouts_on(date(2026, 9, 3))

    assert len(results) == 1
    assert results[0].event_id == "evt-1"
    assert results[0].extended_properties == {"propertyId": "RFC-050"}


def test_safe_google_event_id_strips_non_alphanumeric_and_lowercases():
    assert GoogleCalendarClient._safe_google_event_id("res-Airbnb_123!") == "resairbnb123"


def test_build_live_service_wires_credentials_into_the_calendar_api_client(monkeypatch):
    """Exercises the real (non-mocked-away) _build_live_service body: it
    must parse the service account JSON, build credentials with the
    Calendar scope, and hand them to googleapiclient's `build()`. Only
    the Google SDK calls themselves are mocked — no real network."""
    import src.google_clients.calendar_client as calendar_client_module

    fake_settings = SimpleNamespace(
        google_service_account_json='{"type": "service_account", "project_id": "demo"}',
        google_calendar_id="primary",
    )
    monkeypatch.setattr(calendar_client_module, "settings", fake_settings)

    fake_creds = object()
    fake_service = object()
    captured = {}

    def fake_from_service_account_info(info, scopes):
        captured["info"] = info
        captured["scopes"] = scopes
        return fake_creds

    def fake_build(service_name, version, credentials):
        captured["service_name"] = service_name
        captured["version"] = version
        captured["credentials"] = credentials
        return fake_service

    monkeypatch.setattr(
        "google.oauth2.service_account.Credentials.from_service_account_info",
        fake_from_service_account_info,
    )
    monkeypatch.setattr("googleapiclient.discovery.build", fake_build)

    client = GoogleCalendarClient(dry_run=False)

    assert client._service is fake_service
    assert captured["info"] == {"type": "service_account", "project_id": "demo"}
    assert captured["scopes"] == ["https://www.googleapis.com/auth/calendar"]
    assert captured["service_name"] == "calendar"
    assert captured["version"] == "v3"
    assert captured["credentials"] is fake_creds

