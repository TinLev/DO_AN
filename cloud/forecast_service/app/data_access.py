"""What the forecast service reads from the database."""

from __future__ import annotations

from datetime import datetime, timedelta

from aqm_cloud.storage import Storage

from .inference import minute_series, recent_run

# The drift forecast looks back 120 minutes plus its 5-minute level average.
HISTORY_MINUTES = 130


def co2_history(storage: Storage, device: str, now: datetime) -> list[float]:
    """One-minute means of the filtered CO2, up to the last complete minute,
    going back to the most recent gap (at most HISTORY_MINUTES)."""
    since = now - timedelta(minutes=HISTORY_MINUTES + 1)
    points = storage.live_co2_since(device, since)
    return recent_run(minute_series(points, now, HISTORY_MINUTES))
