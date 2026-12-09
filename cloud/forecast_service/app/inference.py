"""CO2 forecast from the stored live data.

Same models as on the device (firmware/lib/forecasting) and in the offline
analysis (analysis/python/src/aqm_forecast/models.py): a long-window drift
and a short linear trend, which need no training, and an AR model on first
differences whose coefficients are read from a JSON file written by
`python -m aqm_forecast.export --json`.
Pure functions, no I/O apart from loading the model file.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path


@dataclass
class ArModel:
    intercept: float
    lags: list[float]          # lags[0] multiplies the most recent difference
    exog_gain: float = 0.0

    @property
    def order(self) -> int:
        return len(self.lags)


def load_model(path: str | Path) -> ArModel | None:
    path = Path(path)
    if not path.is_file():
        return None
    data = json.loads(path.read_text(encoding="utf-8"))
    return ArModel(float(data["intercept"]), [float(v) for v in data["lags"]],
                   float(data.get("exog_gain", 0.0)))


def minute_series(points: list[tuple[datetime, float]], end: datetime,
                  minutes: int) -> list[float | None]:
    """Mean per minute for the `minutes` complete minutes before `end`.

    A minute without data is None. The minute containing `end` is still
    filling up and is left out.
    """
    last = end.replace(second=0, microsecond=0)
    first = last - timedelta(minutes=minutes)
    sums = [0.0] * minutes
    counts = [0] * minutes
    for time, value in points:
        index = int((time - first).total_seconds() // 60)
        if 0 <= index < minutes:
            sums[index] += value
            counts[index] += 1
    return [sums[i] / counts[i] if counts[i] else None for i in range(minutes)]


def recent_run(series: list[float | None]) -> list[float]:
    """The values after the last gap: the models need evenly spaced points."""
    run: list[float] = []
    for value in reversed(series):
        if value is None:
            break
        run.append(value)
    run.reverse()
    return run


def trend_forecast(history: list[float], steps: int, window: int = 10) -> list[float] | None:
    if len(history) < window:
        return None
    recent = history[-window:]
    mean_t = (window - 1) / 2
    mean_y = sum(recent) / window
    covariance = sum((i - mean_t) * (y - mean_y) for i, y in enumerate(recent))
    variance = sum((i - mean_t) ** 2 for i in range(window))
    slope = covariance / variance
    fitted_last = mean_y + slope * (window - 1 - mean_t)
    return [fitted_last + slope * (step + 1) for step in range(steps)]


def drift_forecast(history: list[float], steps: int, window: int = 120, level_window: int = 5,
                   min_window: int = 30, gain: float = 0.7) -> list[float] | None:
    """The present level carried forward along a slowly estimated drift.

    Same computation as DriftPredictor on the device: level = mean of the
    last `level_window` points, slope = change of that level over `window`
    points, shrunk by `gain`. With less history the longest available span
    is used, down to `min_window`.
    """
    if len(history) < min_window + level_window:
        return None
    span = min(window, len(history) - level_window)
    level = sum(history[-level_window:]) / level_window
    earlier = sum(history[len(history) - level_window - span:len(history) - span]) / level_window
    slope = gain * (level - earlier) / span
    return [level + slope * (step + 1) for step in range(steps)]


def ar_forecast(history: list[float], steps: int, model: ArModel,
                exog: float = 0.0) -> list[float] | None:
    order = model.order
    if len(history) < order + 1:
        return None
    lags = [history[-1 - i] - history[-2 - i] for i in range(order)]
    level = history[-1]
    path = []
    for _ in range(steps):
        delta = model.intercept + model.exog_gain * exog
        delta += sum(a * d for a, d in zip(model.lags, lags))
        level += delta
        path.append(level)
        lags = [delta, *lags[:-1]]
    return path


def next_limit(current: float, limits: list[float]) -> float | None:
    for limit in sorted(limits):
        if current < limit:
            return limit
    return None


def minutes_to_limit(current: float, path: list[float], limit: float | None) -> int:
    """Minutes until the forecast first reaches `limit`; 0 if it does not."""
    if limit is None or current >= limit:
        return 0
    for index, value in enumerate(path):
        if value >= limit:
            return index + 1
    return 0
