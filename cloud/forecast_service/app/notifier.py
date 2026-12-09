"""Telegram notifications, rate-limited per subject."""

from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from datetime import datetime, timedelta

log = logging.getLogger("forecast.notify")


class Notifier:
    """Sends a message at most once per `cooldown` for the same key.

    Without a bot token and chat id the messages are only logged, so the
    service can run before Telegram has been set up.
    """

    def __init__(self, token: str | None, chat_id: str | None,
                 cooldown: timedelta = timedelta(minutes=60)) -> None:
        self._token = token
        self._chat_id = chat_id
        self._cooldown = cooldown
        self._last_sent: dict[str, datetime] = {}

    def due(self, key: str, now: datetime) -> bool:
        last = self._last_sent.get(key)
        return last is None or now - last >= self._cooldown

    def notify(self, key: str, text: str, now: datetime) -> bool:
        """Returns True if the message was sent (or logged, when unconfigured)."""
        if not self.due(key, now):
            return False
        self._last_sent[key] = now
        if not self._token or not self._chat_id:
            log.info("notification (Telegram not configured): %s", text)
            return True
        return self._send(text)

    def _send(self, text: str) -> bool:
        request = urllib.request.Request(
            f"https://api.telegram.org/bot{self._token}/sendMessage",
            data=json.dumps({"chat_id": self._chat_id, "text": text}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(request, timeout=10) as response:
                return response.status == 200
        except (urllib.error.URLError, TimeoutError) as error:
            # The token is part of the URL: log the reason, never the request.
            log.warning("Telegram send failed: %s", getattr(error, "reason", error))
            return False
