"""Compare CO2 filters on a recorded log, with attention to breath plumes.

    python -m aqm_forecast.spike_filter path/to/device-monitor-....log

Re-runs, on the recorded raw CO2, the filter the firmware used when the log
was made (Kalman only) and the chain adopted afterwards (slew-rate limiter
followed by the Kalman filter), and scores both against a robust reference:
the centred 10-minute median, which a real-time filter cannot compute.

The functions are line-for-line the same recursions as
firmware/lib/signal_processing (kalman_filter.cpp, slew_rate_limiter.h).
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import plotting
from .dataset import read_serial_log

REPO_ROOT = Path(__file__).resolve().parents[4]

# Must match firmware/include/app_config.h.
KALMAN_Q = 4.0
KALMAN_R = 225.0
MAX_RISE_PPM_PER_S = 1.0
MAX_FALL_PPM_PER_S = 2.0
LIMIT_PPM = 1000.0


def kalman(z: np.ndarray, q: float = KALMAN_Q, r: float = KALMAN_R) -> np.ndarray:
    out = np.empty(len(z))
    estimate, variance = z[0], r
    for i, value in enumerate(z):
        if i:
            variance += q
            gain = variance / (variance + r)
            estimate += gain * (value - estimate)
            variance *= 1.0 - gain
        out[i] = estimate
    return out


def slew_limit(z: np.ndarray, rise: float = MAX_RISE_PPM_PER_S,
               fall: float = MAX_FALL_PPM_PER_S, dt: float = 1.0) -> np.ndarray:
    out = np.empty(len(z))
    value = z[0]
    for i, sample in enumerate(z):
        if i:
            value += min(max(sample - value, -fall * dt), rise * dt)
        out[i] = value
    return out


def clean_co2(raw: pd.Series) -> pd.Series:
    """The firmware's current CO2 chain (slew-rate limiter, then Kalman)
    applied to a recorded raw series. Lets logs made with older firmware be
    analysed as if they had been filtered the present way."""
    valid = raw.dropna()
    if valid.empty:
        return raw.astype(float)
    cleaned = pd.Series(kalman(slew_limit(valid.to_numpy())), index=valid.index)
    return cleaned.reindex(raw.index)


def score(name: str, y: np.ndarray, raw: np.ndarray, reference: np.ndarray) -> dict:
    above = y >= LIMIT_PPM
    error = y - reference
    quiet = np.abs(raw - reference) < 30.0      # samples outside the excursions
    return {
        "filter": name,
        "max_ppm": float(np.nanmax(y)),
        "max_above_reference": float(np.nanmax(error)),
        "crossings_of_limit": int((above[1:] & ~above[:-1]).sum()),
        "rms_error_quiet": float(np.sqrt(np.nanmean(error[quiet] ** 2))),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    samples = read_serial_log(args.log).samples
    series = samples["co2_raw"].dropna()
    raw = series.to_numpy()
    reference = series.rolling("10min", center=True).median().to_numpy()

    outputs = {
        "Chỉ Kalman": kalman(raw),
        "Giới hạn tốc độ + Kalman": kalman(slew_limit(raw)),
    }
    table = pd.DataFrame([score("Không lọc", raw, raw, reference)]
                         + [score(name, y, raw, reference) for name, y in outputs.items()])
    print(f"{series.index[0]:%d/%m %H:%M} – {series.index[-1]:%d/%m %H:%M}, {len(raw)} mẫu")
    print(table.to_string(index=False, float_format=lambda v: f"{v:10.1f}"))

    plotting.apply_style()
    figure, (full_axis, zoom_axis) = plt.subplots(2, 1, figsize=(10, 7.5), sharex=True)
    for axis, upper in ((full_axis, None), (zoom_axis, max(700.0, np.nanmax(reference) * 1.6))):
        axis.plot(series.index, raw, color=plotting.INK_MUTED, linewidth=0.8, label="Giá trị đo")
        for color, (name, y) in zip(plotting.SERIES, outputs.items()):
            axis.plot(series.index, y, color=color, label=name)
        if upper is not None:
            axis.set_ylim(np.nanmin(raw) - 20.0, upper)
    full_axis.set_title("CO2 (ppm): toàn bộ dải giá trị")
    full_axis.legend(loc="upper left", ncols=3)
    zoom_axis.set_title("Phóng to quanh mức nền của phòng")
    span_hours = (series.index[-1] - series.index[0]).total_seconds() / 3600.0
    zoom_axis.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=9))
    zoom_axis.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M" if span_hours <= 24 else "%d/%m %H:%M"))
    figure.tight_layout()

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    path = args.figure_dir / f"{args.log.stem}_spike_filter.png"
    figure.savefig(path)
    print(f"figure: {path}")


if __name__ == "__main__":
    main()
