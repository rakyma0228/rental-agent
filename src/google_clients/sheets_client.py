"""
Thin wrapper around the Google Sheets API for the financial reporting
sheet. Same dry_run / live pattern as the Calendar client.
"""

from __future__ import annotations

from src.config import settings

SHEET_HEADERS = [
    "reservation_id",
    "property_id",
    "property_name",
    "owner_name",
    "source",
    "check_in",
    "check_out",
    "nights",
    "gross_revenue",
    "commission_rate",
    "commission_amount",
    "cleaning_cost",
    "owner_net_payout",
]


class GoogleSheetsClient:
    def __init__(self, spreadsheet_id: str | None = None, dry_run: bool | None = None):
        self.spreadsheet_id = spreadsheet_id or settings.google_sheets_spreadsheet_id
        self.dry_run = settings.dry_run if dry_run is None else dry_run
        self._rows: list[dict] = []  # dry-run store
        self._service = None if self.dry_run else self._build_live_service()

    def _build_live_service(self):
        from google.oauth2 import service_account
        from googleapiclient.discovery import build
        import json

        info = json.loads(settings.google_service_account_json)
        creds = service_account.Credentials.from_service_account_info(
            info, scopes=["https://www.googleapis.com/auth/spreadsheets"]
        )
        return build("sheets", "v4", credentials=creds)

    def append_row(self, row: dict) -> None:
        ordered = [row.get(h, "") for h in SHEET_HEADERS]

        if self.dry_run:
            self._rows.append(dict(zip(SHEET_HEADERS, ordered)))
            return

        self._service.spreadsheets().values().append(
            spreadsheetId=self.spreadsheet_id,
            range="Reservations!A1",
            valueInputOption="USER_ENTERED",
            insertDataOption="INSERT_ROWS",
            body={"values": [ordered]},
        ).execute()

    def all_rows(self) -> list[dict]:
        """Dry-run convenience accessor, used by tests and the demo script."""
        return list(self._rows)
