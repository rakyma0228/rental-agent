"""
Centralized configuration, loaded from environment variables.

Nothing in this repo ships with real credentials. Copy `.env.example`
to `.env` and fill in your own Google Cloud service account and
WhatsApp Business API (Cloud API / Twilio) credentials to run this
against live data.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from dotenv import load_dotenv

# Load variables from a local .env file (if present) into the process
# environment. Safe to call even if no .env file exists, and safe to
# call more than once (e.g. once here, once again in a test's own
# setup) since it never overrides variables already set in the shell.
load_dotenv()


def _get(name: str, default: str = "") -> str:
    return os.environ.get(name, default)


@dataclass(frozen=True)
class Settings:
    """
    Every field uses `field(default_factory=...)` rather than a plain
    default value. This matters: a plain default (`x: str = _get(...)`)
    is evaluated exactly once, when this class body first executes at
    import time — so it would silently ignore any environment variable
    set or changed afterwards (e.g. in tests via monkeypatch, or in
    any code path that mutates os.environ after import). A
    default_factory is re-evaluated every time `Settings()` is
    instantiated, which is what we actually want.
    """

    # Google
    google_service_account_json: str = field(
        default_factory=lambda: _get("GOOGLE_SERVICE_ACCOUNT_JSON")
    )
    google_calendar_id: str = field(default_factory=lambda: _get("GOOGLE_CALENDAR_ID", "primary"))
    google_sheets_spreadsheet_id: str = field(
        default_factory=lambda: _get("GOOGLE_SHEETS_SPREADSHEET_ID")
    )

    # WhatsApp (WhatsApp Cloud API by Meta, or Twilio as a fallback)
    whatsapp_provider: str = field(
        default_factory=lambda: _get("WHATSAPP_PROVIDER", "meta_cloud_api")
    )
    whatsapp_api_token: str = field(default_factory=lambda: _get("WHATSAPP_API_TOKEN"))
    whatsapp_phone_number_id: str = field(
        default_factory=lambda: _get("WHATSAPP_PHONE_NUMBER_ID")
    )

    # iCal feeds: property_id -> feed URL, injected as JSON env var in
    # production. See data/properties_sample.csv for the demo set.
    ical_feeds_config_path: str = field(
        default_factory=lambda: _get("ICAL_FEEDS_CONFIG_PATH", "data/ical_feeds.json")
    )

    # Booking intake webhook (Tally / Typeform / Google Forms -> Apps Script -> here)
    intake_webhook_secret: str = field(
        default_factory=lambda: _get("INTAKE_WEBHOOK_SECRET", "dev-secret")
    )

    # Operational
    timezone: str = field(default_factory=lambda: _get("TIMEZONE", "Africa/Dakar"))
    dry_run: bool = field(default_factory=lambda: _get("DRY_RUN", "true").lower() == "true")


settings = Settings()
