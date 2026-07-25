import json
from pathlib import Path

import pytest

from src.ical_sync.fetcher import fetch_feed_text, load_feed_map

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.ics"


def test_fetch_feed_text_reads_local_file():
    text = fetch_feed_text(str(FIXTURE))
    assert "BEGIN:VCALENDAR" in text
    assert text == FIXTURE.read_text()


def test_fetch_feed_text_uses_requests_for_http_urls(monkeypatch):
    class FakeResponse:
        text = "BEGIN:VCALENDAR\nEND:VCALENDAR\n"

        def raise_for_status(self):
            pass

    def fake_get(url, timeout=None):
        assert url == "https://example.com/calendar.ics"
        return FakeResponse()

    monkeypatch.setattr("requests.get", fake_get)
    text = fetch_feed_text("https://example.com/calendar.ics")
    assert "BEGIN:VCALENDAR" in text


def test_load_feed_map_reads_json_file(tmp_path):
    config = tmp_path / "feeds.json"
    config.write_text(json.dumps({"RFC-001": "https://example.com/a.ics"}))

    feed_map = load_feed_map(str(config))
    assert feed_map == {"RFC-001": "https://example.com/a.ics"}


def test_load_feed_map_returns_empty_dict_when_file_missing(tmp_path):
    missing = tmp_path / "does_not_exist.json"
    assert load_feed_map(str(missing)) == {}
