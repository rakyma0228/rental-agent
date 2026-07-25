"""
Fetches raw iCal feeds published by Airbnb / Booking.com for each
listing. In demo mode, reads local .ics fixtures instead of hitting
the network, so the whole pipeline can be exercised offline.
"""

from __future__ import annotations

import json
from pathlib import Path

from src.config import settings


def load_feed_map(config_path: str | None = None) -> dict[str, str]:
    """Returns {property_id: ical_url_or_local_path}."""
    path = Path(config_path or settings.ical_feeds_config_path)
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def fetch_feed_text(source: str) -> str:
    """`source` is either an https:// URL (live) or a local file path
    (demo / tests)."""
    if source.startswith("http://") or source.startswith("https://"):
        import requests  # lazy import: not needed in offline demo mode

        response = requests.get(source, timeout=15)
        response.raise_for_status()
        return response.text

    return Path(source).read_text()
