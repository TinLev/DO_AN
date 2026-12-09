"""Turning MQTT messages into database rows.

The message format is specified in docs/interfaces/mqtt_topics.md. Nothing
here touches the network or the database, so it can be tested on its own.
"""

from __future__ import annotations

import json
import math
from datetime import datetime, timezone

# JSON key -> telemetry column. Live and backlog messages share most keys.
_FIELDS = {
    "co2": "co2", "co2_f": "co2_f", "co2_min": "co2_min", "co2_max": "co2_max",
    "co2_p15": "co2_p15", "co2_p30": "co2_p30",
    "pm1": "pm1", "pm25": "pm25", "pm25_f": "pm25_f",
    "pm25_min": "pm25_min", "pm25_max": "pm25_max", "pm10": "pm10",
    "tvoc": "tvoc", "tvoc_f": "tvoc_f",
    "temp": "temp", "rh": "rh", "press": "press", "occ": "occ",
}

# Reject timestamps from a device whose clock is clearly wrong.
_EARLIEST = datetime(2023, 11, 14, tzinfo=timezone.utc)


def parse_topic(topic: str) -> tuple[str, str] | None:
    """'aqm/<device>/<kind>' -> (device, kind)."""
    parts = topic.split("/")
    if len(parts) != 3 or parts[0] != "aqm" or not parts[1]:
        return None
    return parts[1], parts[2]


def decode(payload: bytes) -> dict | None:
    try:
        data = json.loads(payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def message_time(data: dict) -> datetime | None:
    ts = data.get("ts")
    if not isinstance(ts, (int, float)) or isinstance(ts, bool):
        return None
    try:
        time = datetime.fromtimestamp(ts, tz=timezone.utc)
    except (OverflowError, OSError, ValueError):
        return None
    return time if time >= _EARLIEST else None


def _number(value) -> float | None:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    return float(value) if math.isfinite(value) else None


def telemetry_row(device: str, data: dict) -> dict | None:
    """Row for the telemetry table, or None if the message has no usable time."""
    time = message_time(data)
    if time is None:
        return None
    row = {"device": device, "ts": time, "agg": 1 if data.get("agg") else 0}
    count = data.get("n")
    row["n"] = int(count) if isinstance(count, int) and not isinstance(count, bool) else None
    for key, column in _FIELDS.items():
        row[column] = _number(data.get(key))
    level = data.get("level")
    row["level"] = level if isinstance(level, str) else None
    voc_level = data.get("voc_level")
    row["voc_level"] = voc_level if isinstance(voc_level, str) else None
    return row


def untimed_key(data: dict) -> tuple[int, int] | None:
    """(boot, up) of a record that carries device uptime instead of wall-clock time."""
    boot, up = data.get("boot"), data.get("up")
    if isinstance(boot, int) and isinstance(up, int) and not isinstance(boot, bool):
        return boot, up
    return None


def event_row(device: str, data: dict) -> dict | None:
    time = message_time(data)
    quantity = data.get("quantity")
    if time is None or not isinstance(quantity, str):
        return None
    return {
        "device": device,
        "ts": time,
        "quantity": quantity,
        "from_level": data.get("from") if isinstance(data.get("from"), str) else None,
        "to_level": data.get("to") if isinstance(data.get("to"), str) else None,
        "value": _number(data.get("value")),
    }
