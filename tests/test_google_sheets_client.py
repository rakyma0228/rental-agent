from types import SimpleNamespace
from unittest.mock import MagicMock

from src.google_clients.sheets_client import SHEET_HEADERS, GoogleSheetsClient


def _sample_row() -> dict:
    return {
        "reservation_id": "res-1",
        "property_id": "RFC-001",
        "property_name": "Apartment #1",
        "owner_name": "Owner 1",
        "source": "airbnb",
        "check_in": "2026-08-01",
        "check_out": "2026-08-05",
        "nights": 4,
        "gross_revenue": 160000,
        "commission_rate": 0.18,
        "commission_amount": 28800,
        "cleaning_cost": 25000,
        "owner_net_payout": 106200,
    }


def test_dry_run_append_row_stores_row_in_memory():
    client = GoogleSheetsClient(dry_run=True)
    client.append_row(_sample_row())

    rows = client.all_rows()
    assert len(rows) == 1
    assert rows[0]["reservation_id"] == "res-1"
    assert list(rows[0].keys()) == SHEET_HEADERS


def test_dry_run_append_row_fills_missing_fields_with_empty_string():
    client = GoogleSheetsClient(dry_run=True)
    client.append_row({"reservation_id": "res-partial"})

    row = client.all_rows()[0]
    assert row["reservation_id"] == "res-partial"
    assert row["property_name"] == ""


def test_live_mode_append_row_calls_sheets_api(monkeypatch):
    fake_service = MagicMock()
    monkeypatch.setattr(GoogleSheetsClient, "_build_live_service", lambda self: fake_service)

    client = GoogleSheetsClient(spreadsheet_id="sheet-123", dry_run=False)
    client.append_row(_sample_row())

    append_call = fake_service.spreadsheets.return_value.values.return_value.append
    assert append_call.called
    _, kwargs = append_call.call_args
    assert kwargs["spreadsheetId"] == "sheet-123"
    assert kwargs["body"]["values"][0][0] == "res-1"  # reservation_id is the first column


def test_build_live_service_wires_credentials_into_the_sheets_api_client(monkeypatch):
    """Exercises the real (non-mocked-away) _build_live_service body for
    Sheets: it must parse the service account JSON, build credentials
    with the Sheets scope, and hand them to googleapiclient's build()."""
    import src.google_clients.sheets_client as sheets_client_module

    fake_settings = SimpleNamespace(
        google_service_account_json='{"type": "service_account", "project_id": "demo"}',
        google_sheets_spreadsheet_id="sheet-abc",
        dry_run=False,
    )
    monkeypatch.setattr(sheets_client_module, "settings", fake_settings)

    fake_creds = object()
    fake_service = object()
    captured = {}

    def fake_from_service_account_info(info, scopes):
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

    client = GoogleSheetsClient(dry_run=False)

    assert client._service is fake_service
    assert captured["scopes"] == ["https://www.googleapis.com/auth/spreadsheets"]
    assert captured["service_name"] == "sheets"
    assert captured["version"] == "v4"
    assert captured["credentials"] is fake_creds

