"""Routes one MQTT message to the right table."""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from aqm_cloud.storage import Storage

from . import messages

log = logging.getLogger("ingest")


def handle(storage: Storage, topic: str, payload: bytes,
           received: datetime | None = None) -> str:
    """Stores the message and returns what was done with it.

    The return value is one of: stored, duplicate, untimed, status, ignored.
    A re-sent record is reported as a duplicate and changes nothing, which is
    what makes the device's "send again after a power loss" behaviour safe.
    """
    received = received or datetime.now(timezone.utc)
    parsed = messages.parse_topic(topic)
    if parsed is None:
        return "ignored"
    device, kind = parsed

    if kind == "status":
        state = payload.decode("utf-8", errors="replace").strip()
        if state not in ("online", "offline"):
            return "ignored"
        storage.set_status(device, state, received)
        return "status"

    data = messages.decode(payload)
    if data is None:
        log.warning("undecodable payload on %s", topic)
        return "ignored"

    if kind in ("telemetry", "backlog"):
        row = messages.telemetry_row(device, data)
        if row is not None:
            return "stored" if storage.insert_telemetry(row) else "duplicate"
        key = messages.untimed_key(data)
        if kind == "backlog" and key is not None:
            text = payload.decode("utf-8", errors="replace")
            fresh = storage.insert_untimed(device, key[0], key[1], received, text)
            return "untimed" if fresh else "duplicate"
        return "ignored"

    if kind == "event":
        row = messages.event_row(device, data)
        if row is None:
            return "ignored"
        return "stored" if storage.insert_event(row) else "duplicate"

    return "ignored"
