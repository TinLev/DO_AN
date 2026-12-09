"""Score the long-range "time to the next limit" estimate on recorded days.

    python -m aqm_forecast.eta_eval data/interim/<name>_1min.csv [more tables]

Recomputes, minute by minute, what the device shows on its CO2 screen
(firmware/lib/forecasting/co2_forecaster.cpp): the time until the next
alert limit if the present drift continues, up to a horizon of 180 minutes.
The estimate is then compared with what happened: when the alert level
really rose to that limit.

    hit          an estimate was shown and the limit was reached within the horizon
    false        an estimate was shown and the limit was not reached within the horizon
    missed       the limit was reached within the horizon but nothing was shown
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .dataset import fill_short_gaps

LIMITS = [1000.0, 1500.0, 2000.0]
HYSTERESIS = 100.0
WINDOW, LEVEL_WINDOW, MIN_WINDOW, GAIN = 120, 5, 30, 0.7
HORIZON = 180
BUCKETS = [(0, 30), (30, 60), (60, 120), (120, 180)]


def alert_levels(values: np.ndarray) -> np.ndarray:
    """Alert level (0..3) per point, with the device's hysteresis."""
    levels = np.zeros(len(values), dtype=int)
    level = 0
    for i, value in enumerate(values):
        if np.isnan(value):
            levels[i] = level
            continue
        while level < len(LIMITS) and value >= LIMITS[level]:
            level += 1
        while level > 0 and value < LIMITS[level - 1] - HYSTERESIS:
            level -= 1
        levels[i] = level
    return levels


def estimates(values: np.ndarray, levels: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Shown time to limit (NaN = nothing shown) and the index of that limit."""
    eta = np.full(len(values), np.nan)
    target = np.full(len(values), -1, dtype=int)
    for t in range(MIN_WINDOW + LEVEL_WINDOW - 1, len(values)):
        history = values[max(0, t - WINDOW - LEVEL_WINDOW + 1):t + 1]
        if np.isnan(history).any():
            continue
        window = len(history) - LEVEL_WINDOW
        level = history[-LEVEL_WINDOW:].mean()
        earlier = history[:LEVEL_WINDOW].mean()
        slope = GAIN * (level - earlier) / window
        # The next limit above the active alert level, and above the value.
        index = levels[t]
        while index < len(LIMITS) and values[t] >= LIMITS[index]:
            index += 1
        if index >= len(LIMITS):
            continue
        target[t] = index
        if slope > 0:
            minutes = (LIMITS[index] - level) / slope
            if 0 < minutes <= HORIZON:
                eta[t] = np.ceil(minutes)
    return eta, target


def actual_times(levels: np.ndarray, target: np.ndarray) -> np.ndarray:
    """Minutes until the alert level reaches the targeted limit (NaN = not within the horizon)."""
    actual = np.full(len(levels), np.nan)
    for t in range(len(levels)):
        if target[t] < 0:
            continue
        ahead = levels[t + 1:t + 1 + HORIZON]
        reached = np.nonzero(ahead > target[t])[0]
        if len(reached):
            actual[t] = reached[0] + 1
    return actual


def score(eta: np.ndarray, actual: np.ndarray, usable: np.ndarray) -> dict:
    shown = ~np.isnan(eta) & usable
    reached = ~np.isnan(actual) & usable
    hit = shown & reached
    ratio = eta[hit] / actual[hit]
    return {
        "minutes": int(usable.sum()),
        "shown": int(shown.sum()),
        "hit": int(hit.sum()),
        "false": int((shown & ~reached).sum()),
        "missed": int((reached & ~shown).sum()),
        "median_abs_error": float(np.median(np.abs(eta[hit] - actual[hit]))) if hit.any() else np.nan,
        "median_ratio": float(np.median(ratio)) if hit.any() else np.nan,
        "within_factor_1_5": float(np.mean((ratio > 1 / 1.5) & (ratio < 1.5))) if hit.any() else np.nan,
        "within_factor_2": float(np.mean((ratio > 0.5) & (ratio < 2.0))) if hit.any() else np.nan,
    }


def evaluate(table: Path) -> None:
    frame = pd.read_csv(table, index_col=0, parse_dates=True)
    values = fill_short_gaps(frame["co2_clean"]).to_numpy()
    levels = alert_levels(values)
    eta, target = estimates(values, levels)
    actual = actual_times(levels, target)
    # The last HORIZON minutes cannot be judged: what follows was not recorded.
    usable = np.zeros(len(values), dtype=bool)
    usable[:max(0, len(values) - HORIZON)] = True
    usable &= target >= 0

    result = score(eta, actual, usable)
    print(f"\n{table.stem}: {result['minutes']} minutes judged")
    print(f"  estimate shown {result['shown']} min: limit reached {result['hit']}, "
          f"not reached {result['false']};  reached without an estimate {result['missed']} min")
    if result["hit"]:
        print(f"  when reached: median error {result['median_abs_error']:.0f} min, "
              f"median shown/actual {result['median_ratio']:.2f}, "
              f"within a factor 1.5: {100 * result['within_factor_1_5']:.0f} %, "
              f"within a factor 2: {100 * result['within_factor_2']:.0f} %")
    print("  by actual time to the limit (minutes): hit / missed, median shown")
    for low, high in BUCKETS:
        inside = usable & (actual > low) & (actual <= high)
        shown = inside & ~np.isnan(eta)
        median = f"{np.median(eta[shown]):.0f}" if shown.any() else "-"
        print(f"    {low:>3}-{high:<3}  {int(shown.sum()):>4} / {int((inside & np.isnan(eta)).sum()):<4}  {median}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tables", type=Path, nargs="+")
    args = parser.parse_args()
    for table in args.tables:
        evaluate(table)


if __name__ == "__main__":
    main()
