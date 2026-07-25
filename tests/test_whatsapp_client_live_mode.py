import sys
import types

import pytest

from src.cleaning_dispatch.whatsapp_client import WhatsAppClient


def test_dry_run_stores_message_without_network_call():
    client = WhatsAppClient(dry_run=True)
    result = client.send_message("+221770000001", "hello")

    assert result["status"] == "queued"
    assert client.sent_messages == [
        {"to": "+221770000001", "body": "hello", "provider": client.provider}
    ]


def test_meta_cloud_api_send_message(monkeypatch):
    captured = {}

    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"messages": [{"id": "wamid.123"}]}

    def fake_post(url, headers=None, json=None, timeout=None):
        captured["url"] = url
        captured["json"] = json
        return FakeResponse()

    monkeypatch.setattr("requests.post", fake_post)

    client = WhatsAppClient(provider="meta_cloud_api", dry_run=False)
    result = client.send_message("+221770000002", "cleaning checklist")

    assert result["messages"][0]["id"] == "wamid.123"
    assert captured["json"]["to"] == "+221770000002"
    assert captured["json"]["text"]["body"] == "cleaning checklist"


def test_twilio_send_message(monkeypatch):
    fake_message = types.SimpleNamespace(sid="SM123456", status="queued")
    fake_client_instance = types.SimpleNamespace(
        messages=types.SimpleNamespace(create=lambda **kwargs: fake_message)
    )
    fake_rest_module = types.ModuleType("twilio.rest")
    fake_rest_module.Client = lambda *a, **kw: fake_client_instance
    fake_twilio_package = types.ModuleType("twilio")
    fake_twilio_package.rest = fake_rest_module

    monkeypatch.setitem(sys.modules, "twilio", fake_twilio_package)
    monkeypatch.setitem(sys.modules, "twilio.rest", fake_rest_module)

    client = WhatsAppClient(provider="twilio", dry_run=False)
    result = client.send_message("+221770000003", "cleaning checklist")

    assert result == {"sid": "SM123456", "status": "queued"}


def test_unsupported_provider_raises_value_error():
    client = WhatsAppClient(provider="carrier-pigeon", dry_run=False)
    with pytest.raises(ValueError, match="Unsupported WhatsApp provider"):
        client.send_message("+221770000004", "hello")
