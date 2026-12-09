"""Loading device logs into time-indexed tables.

The firmware prints one CSV row per sample on the serial port; lines starting
with '#' are events and diagnostics. A log captured with
`pio device monitor -f time -f log2file` also carries a wall-clock prefix
(`HH:MM:SS.mmm > `) on every line.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

COLUMNS = [
    "uptime_ms",
    "co2_raw",
    "co2_filt",
    "pm25_raw",
    "pm25_filt",
    "temp_c",
    "rh_pct",
    "press_hpa",
    "occupied",
    "co2_level",
]
# Added to each row once the control loops were introduced.
CONTROL_COLUMNS = ["fan_pct", "purifier", "hum_relay"]
# Added with the TVOC sensor.
VOC_COLUMNS = ["tvoc_raw", "tvoc_filt", "voc_level"]
TEXT_COLUMNS = {"co2_level", "voc_level"}
NUMERIC_COLUMNS = COLUMNS[:-1]

_TIME_PREFIX = re.compile(r"^(\d{2}):(\d{2}):(\d{2})\.(\d{3}) > ?(.*)$")
_FILE_START = re.compile(r"(\d{6})-(\d{6})")


@dataclass
class SerialLog:
    """Samples indexed by local time, and the '#' lines as events."""

    samples: pd.DataFrame
    events: pd.DataFrame


def _start_time(path: Path) -> datetime:
    # PlatformIO names the file device-monitor-YYMMDD-HHMMSS.log.
    match = _FILE_START.search(path.stem)
    if match:
        return datetime.strptime("".join(match.groups()), "%y%m%d%H%M%S")
    return datetime.fromtimestamp(path.stat().st_mtime).replace(microsecond=0)


def read_serial_log(path: str | Path, start: datetime | None = None) -> SerialLog:
    """Parse a serial log.

    Timestamps come from the wall-clock prefix when present. Otherwise they
    are reconstructed from `uptime_ms`, anchored at `start` (default: the
    time in the file name, else the file's modification time). In that case
    the gap across a device reset is unknown and is taken as one second.
    """
    path = Path(path)
    anchor = start or _start_time(path)

    rows: list[dict] = []
    events: list[tuple[datetime, str]] = []
    columns: list[str] | None = None

    day = anchor.replace(hour=0, minute=0, second=0, microsecond=0)
    last_tod: timedelta | None = None
    boot = 0
    boot_origin = anchor
    first_uptime: float | None = None
    last_uptime: float | None = None
    last_time = anchor

    with path.open("r", encoding="utf-8-sig", errors="replace") as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue

            wall: datetime | None = None
            match = _TIME_PREFIX.match(line)
            if match:
                hours, minutes, seconds, millis, line = match.groups()
                tod = timedelta(
                    hours=int(hours), minutes=int(minutes), seconds=int(seconds),
                    milliseconds=int(millis),
                )
                if last_tod is not None and tod < last_tod - timedelta(hours=12):
                    day += timedelta(days=1)
                last_tod = tod
                wall = day + tod
                line = line.strip()

            if line.startswith("#"):
                events.append((wall or last_time, line[1:].strip()))
                continue

            fields = line.split(",")
            if fields[0] == "uptime_ms":
                # The header row is authoritative for the column layout.
                columns = [field.strip() for field in fields]
                continue
            if columns is None:
                if len(fields) == len(COLUMNS):
                    columns = list(COLUMNS)
                elif len(fields) == len(COLUMNS) + len(CONTROL_COLUMNS):
                    columns = COLUMNS + CONTROL_COLUMNS
                elif len(fields) == len(COLUMNS) + len(CONTROL_COLUMNS) + len(VOC_COLUMNS):
                    columns = COLUMNS + CONTROL_COLUMNS + VOC_COLUMNS
            if columns is None or len(fields) != len(columns) or not fields[0].isdigit():
                continue
            try:
                row = {name: (field.strip().lower() if name in TEXT_COLUMNS else float(field))
                       for name, field in zip(columns, fields)}
            except ValueError:
                continue

            uptime = row["uptime_ms"]
            if last_uptime is not None and uptime < last_uptime:
                boot += 1
                first_uptime = None
            if first_uptime is None:
                first_uptime = uptime
                boot_origin = wall or (last_time + timedelta(seconds=1) if rows else anchor)
            last_uptime = uptime

            time = wall or boot_origin + timedelta(milliseconds=uptime - first_uptime)
            last_time = time
            rows.append({"time": time, "boot": boot, **row})

    samples = pd.DataFrame(rows)
    if samples.empty:
        samples = pd.DataFrame(columns=["time", "boot", *COLUMNS])
    samples = samples.set_index("time")
    samples["occupied"] = samples["occupied"].astype(int)
    event_frame = pd.DataFrame(events, columns=["time", "text"])
    return SerialLog(samples=samples, events=event_frame)


_FORECAST_EVENT = re.compile(
    r"^forecast co2 now=(?P<now>-?\d+) p(?P<h1>\d+)=(?P<v1>-?\d+) p(?P<h2>\d+)=(?P<v2>-?\d+) "
    r"limit=(?P<limit>\S+) eta_min=(?P<eta>\d+)$"
)


def device_forecasts(events: pd.DataFrame) -> pd.DataFrame:
    """The forecasts the device itself printed ('# forecast co2 ...' lines).

    One row per forecast, indexed by the time it was made, with the predicted
    value at each horizon (columns `p15`, `p30`, ...), the limit being watched
    and the announced time to reach it (`eta_min`, 0 = not expected).
    """
    rows = []
    for time, text in zip(events["time"], events["text"]):
        match = _FORECAST_EVENT.match(text)
        if not match:
            continue
        rows.append({
            "time": time,
            "now": float(match["now"]),
            f"p{match['h1']}": float(match["v1"]),
            f"p{match['h2']}": float(match["v2"]),
            "limit": float(match["limit"]),
            "eta_min": int(match["eta"]),
        })
    return pd.DataFrame(rows).set_index("time") if rows else pd.DataFrame()


def to_regular(samples: pd.DataFrame, period: str = "1min", min_coverage: float = 0.5) -> pd.DataFrame:
    """Average the samples onto a regular grid.

    A bin with fewer than `min_coverage` of its expected samples is left
    empty (NaN) rather than filled from a handful of points. `occupied`
    becomes the fraction of occupied samples; `n` is the sample count.
    """
    skipped = {"uptime_ms", "boot"} | TEXT_COLUMNS
    numeric = samples[[c for c in samples.columns if c not in skipped]]
    grouped = numeric.resample(period)
    regular = grouped.mean()
    regular["n"] = grouped["co2_raw"].size()

    step_s = pd.Timedelta(period).total_seconds()
    sample_s = samples.index.to_series().diff().dt.total_seconds().median()
    if np.isfinite(sample_s) and sample_s > 0:
        expected = step_s / sample_s
        value_columns = regular.columns.drop("n")
        regular.loc[regular["n"] < min_coverage * expected, value_columns] = np.nan
    return regular


def fill_short_gaps(series: pd.Series, max_gap: int = 5) -> pd.Series:
    """Linearly interpolate runs of at most `max_gap` missing points."""
    is_gap = series.isna()
    run_id = (is_gap != is_gap.shift()).cumsum()
    run_length = is_gap.groupby(run_id).transform("size")
    filled = series.interpolate(method="time", limit_area="inside")
    return filled.where(~is_gap | (run_length <= max_gap))
