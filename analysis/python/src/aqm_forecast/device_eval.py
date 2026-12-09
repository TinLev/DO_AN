"""Score the forecasts the device itself made during a recorded night.

    python -m aqm_forecast.device_eval path/to/device-monitor-....log

The firmware prints one line per minute,
    # forecast co2 now=950 p15=1012 p30=1090 limit=1000 eta_min=12
This tool compares each prediction with what the device then measured, and
each announced time-to-limit with when the limit was actually reached. It
evaluates the forecast as it ran on the microcontroller, not a re-run on the
computer.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .dataset import device_forecasts, read_serial_log, to_regular


def forecast_errors(forecasts: pd.DataFrame, minute_co2: pd.Series,
                    tolerance: str = "90s") -> pd.DataFrame:
    """MAE/RMSE/bias per horizon, with persistence over the same instants.

    `minute_co2` is the one-minute mean of the filtered CO2, indexed by the
    start of each minute. A forecast made at time t for h minutes ahead is
    compared with the minute mean nearest to t + h.
    """
    actual = minute_co2.dropna().sort_index()
    rows = []
    for column in [c for c in forecasts.columns if c.startswith("p") and c[1:].isdigit()]:
        horizon = int(column[1:])
        target_time = forecasts.index + pd.Timedelta(minutes=horizon)
        matched = actual.reindex(target_time, method="nearest", tolerance=pd.Timedelta(tolerance))
        valid = ~np.isnan(matched.to_numpy()) & forecasts[column].notna().to_numpy()
        if not valid.any():
            continue
        truth = matched.to_numpy()[valid]
        error = forecasts[column].to_numpy()[valid] - truth
        baseline = forecasts["now"].to_numpy()[valid] - truth
        rmse = float(np.sqrt(np.mean(error ** 2)))
        baseline_rmse = float(np.sqrt(np.mean(baseline ** 2)))
        rows.append({
            "horizon_min": horizon,
            "n": int(valid.sum()),
            "mae": float(np.mean(np.abs(error))),
            "rmse": rmse,
            "bias": float(np.mean(error)),
            "persistence_rmse": baseline_rmse,
            "skill": 1.0 - rmse / baseline_rmse if baseline_rmse > 0 else float("nan"),
        })
    return pd.DataFrame(rows)


def warning_outcomes(forecasts: pd.DataFrame, minute_co2: pd.Series,
                     window_min: int = 30) -> pd.DataFrame:
    """One row per early warning: when it was first raised, the announced
    time to the limit, and when the measured CO2 actually reached the limit
    (NaT if it did not within `window_min` of the announced time).

    A warning is the first forecast of a run of consecutive minutes with
    eta_min > 0 for the same limit.
    """
    actual = minute_co2.dropna().sort_index()
    active = forecasts["eta_min"] > 0
    new_run = active & ~(active.shift(1, fill_value=False)
                         & (forecasts["limit"] == forecasts["limit"].shift(1)))
    rows = []
    for time, row in forecasts[new_run].iterrows():
        horizon_end = time + pd.Timedelta(minutes=int(row["eta_min"]) + window_min)
        later = actual[(actual.index > time) & (actual.index <= horizon_end)]
        reached = later[later >= row["limit"]]
        reached_at = reached.index[0] if len(reached) else pd.NaT
        actual_lead = (reached_at - time).total_seconds() / 60.0 if len(reached) else float("nan")
        rows.append({
            "warned_at": time,
            "limit": row["limit"],
            "announced_min": int(row["eta_min"]),
            "reached_at": reached_at,
            "actual_min": actual_lead,
            "outcome": "correct" if len(reached) else "false alarm",
        })
    return pd.DataFrame(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    args = parser.parse_args()

    log = read_serial_log(args.log)
    forecasts = device_forecasts(log.events)
    if forecasts.empty:
        raise SystemExit("no '# forecast co2' lines in this log: it was recorded with firmware "
                         "that does not forecast on the device")
    minute = to_regular(log.samples, "1min")["co2_filt"]

    print(f"device forecasts: {len(forecasts)} "
          f"({forecasts.index[0]:%d/%m %H:%M} to {forecasts.index[-1]:%d/%m %H:%M})\n")
    errors = forecast_errors(forecasts, minute)
    print(errors.to_string(index=False, float_format=lambda v: f"{v:8.2f}"))

    warnings = warning_outcomes(forecasts, minute)
    print(f"\nearly warnings: {len(warnings)}")
    if not warnings.empty:
        print(warnings.to_string(index=False))
        correct = warnings[warnings["outcome"] == "correct"]
        print(f"\ncorrect: {len(correct)}, false alarms: {len(warnings) - len(correct)}")
        if not correct.empty:
            print(f"mean lead time actually obtained: {correct['actual_min'].mean():.1f} min "
                  f"(announced: {correct['announced_min'].mean():.1f} min)")


if __name__ == "__main__":
    main()
