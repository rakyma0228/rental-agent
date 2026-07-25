"""
WhatsApp sender, targeting the Meta WhatsApp Cloud API by default
(recommended in the README for cost/stability at 95-property scale).
A Twilio-backed implementation is stubbed alongside it since some
clients already have a Twilio account and prefer to consolidate
billing there.

Dry-run mode logs the outgoing payload instead of calling the network,
which is what the test suite and the demo script use.
"""

from __future__ import annotations

import logging

from src.config import settings

logger = logging.getLogger(__name__)


class WhatsAppClient:
    def __init__(self, provider: str | None = None, dry_run: bool | None = None):
        self.provider = provider or settings.whatsapp_provider
        self.dry_run = settings.dry_run if dry_run is None else dry_run
        self.sent_messages: list[dict] = []  # dry-run store, inspected by tests

    def send_message(self, to: str, body: str) -> dict:
        payload = {"to": to, "body": body, "provider": self.provider}

        if self.dry_run:
            logger.info("[DRY RUN] WhatsApp -> %s: %s", to, body[:60])
            self.sent_messages.append(payload)
            return {"status": "queued", **payload}

        if self.provider == "meta_cloud_api":
            return self._send_via_meta_cloud_api(to, body)
        elif self.provider == "twilio":
            return self._send_via_twilio(to, body)
        raise ValueError(f"Unsupported WhatsApp provider: {self.provider}")

    def _send_via_meta_cloud_api(self, to: str, body: str) -> dict:
        import requests

        url = f"https://graph.facebook.com/v19.0/{settings.whatsapp_phone_number_id}/messages"
        headers = {"Authorization": f"Bearer {settings.whatsapp_api_token}"}
        data = {
            "messaging_product": "whatsapp",
            "to": to,
            "type": "text",
            "text": {"body": body},
        }
        response = requests.post(url, headers=headers, json=data, timeout=15)
        response.raise_for_status()
        return response.json()

    def _send_via_twilio(self, to: str, body: str) -> dict:
        from twilio.rest import Client

        client = Client()  # picks up TWILIO_ACCOUNT_SID / TWILIO_AUTH_TOKEN from env
        message = client.messages.create(
            from_="whatsapp:+14155238886",  # Twilio sandbox/prod sender number
            to=f"whatsapp:{to}",
            body=body,
        )
        return {"sid": message.sid, "status": message.status}
