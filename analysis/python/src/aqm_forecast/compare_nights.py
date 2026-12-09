"""Overlay the recorded nights on one axis to show how door and occupancy
change the overnight CO2 trajectory.

    python -m aqm_forecast.compare_nights

Each night is a recording and the clock time at which its overnight window
starts. The cleaned one-minute CO2 of every night is drawn against the hours
elapsed from that reference time, so trajectories that begin at different
clock times line up and can be compared directly.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass, field
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import plotting
from .dataset import read_serial_log
from .spike_filter import clean_co2

REPO_ROOT = Path(__file__).resolve().parents[4]
RAW = REPO_ROOT / "data" / "raw"


@dataclass
class Night:
    label: str
    logs: list[str]
    reference: str  # clock time the overnight window starts, "YYYY-MM-DD HH:MM"
    hours: float    # how far past the reference to draw
    # Time ranges whose readings are not valid air quality (e.g. a sensor
    # warming up after a reboot) and are dropped before plotting.
    skip: list[tuple[str, str]] = field(default_factory=list)


# The three nights recorded 18-21 November 2026. Night 3 was split in two
# files by a power cut; both are read and concatenated. Its board also rebooted
# at 22:55 (the laptop it was powered from was folded shut); the CO2 sensor then
# read far too high while it re-conditioned, so 22:55-23:25 is dropped as a
# sensor warm-up artefact, not real air quality.
NIGHTS = [
    Night("Đêm 1: đóng kín, 2 người", ["device-monitor-261118-225755.log"],
          "2026-11-18 23:00", 8.0),
    Night("Đêm 2: cửa ra ngoài trời mở, 2 người", ["device-monitor-261119-225314.log"],
          "2026-11-19 23:00", 8.0),
    Night("Đêm 3: cửa mở, 1 người", ["device-monitor-261120-162923.log",
                                     "device-monitor-261120-212215.log"],
          "2026-11-20 23:00", 5.0,
          skip=[("2026-11-20 22:55", "2026-11-20 23:25")]),
]

# CO2 alert limits, for reference lines.
LIMITS = [(1000.0, "Lưu ý 1000"), (1500.0, "Cảnh báo 1500")]


def drop_ranges(series: pd.Series, ranges: list[tuple[str, str]]) -> pd.Series:
    """Remove samples whose timestamp falls in any (start, end) range."""
    keep = pd.Series(True, index=series.index)
    for start, end in ranges:
        keep &= ~((series.index >= pd.Timestamp(start)) &
                  (series.index <= pd.Timestamp(end)))
    return series[keep]


def night_minutes(night: Night, raw_dir: Path) -> pd.Series:
    """Cleaned one-minute CO2 of a night, concatenated across its files."""
    parts = []
    for name in night.logs:
        samples = read_serial_log(raw_dir / name).samples
        parts.append(clean_co2(samples["co2_raw"]))
    series = pd.concat(parts).sort_index()
    series = series[~series.index.duplicated(keep="first")]
    series = drop_ranges(series, night.skip)
    return series.resample("1min").mean()


def elapsed_from_reference(minutes: pd.Series, reference: pd.Timestamp,
                           hours: float) -> pd.Series:
    window = minutes[reference:reference + pd.Timedelta(hours=hours)].dropna()
    elapsed = (window.index - reference).total_seconds().to_numpy() / 3600.0
    return pd.Series(window.to_numpy(), index=elapsed)


def slope_ppm_per_hour(curve: pd.Series) -> float:
    if len(curve) < 2:
        return float("nan")
    coefficients = np.polyfit(curve.index.to_numpy(), curve.to_numpy(), 1)
    return float(coefficients[0])


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--raw-dir", type=Path, default=RAW)
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    plotting.apply_style()
    figure, axis = plt.subplots(figsize=(9, 5.0))

    for limit, text in LIMITS:
        axis.axhline(limit, color=plotting.AXIS, linewidth=1.0, linestyle="--")
        axis.annotate(text, xy=(0.0, limit), xycoords=("axes fraction", "data"),
                      xytext=(2, 3), textcoords="offset points", ha="left", va="bottom",
                      fontsize=8, color=plotting.INK_MUTED)

    print("overnight CO2 slope (ppm/h), hours after 23:00")
    for night, colour in zip(NIGHTS, plotting.SERIES):
        minutes = night_minutes(night, args.raw_dir)
        curve = elapsed_from_reference(minutes, pd.Timestamp(night.reference), night.hours)
        if curve.empty:
            print(f"  {night.label}: no data in window")
            continue
        slope = slope_ppm_per_hour(curve)
        print(f"  {night.label}: {slope:+.0f}  "
              f"({curve.iloc[0]:.0f} -> {curve.iloc[-1]:.0f} ppm over {curve.index[-1]:.1f} h)")
        axis.plot(curve.index.to_numpy(), curve.to_numpy(), color=colour, linewidth=1.8,
                  label=f"{night.label}  ({slope:+.0f} ppm/h)")

    axis.set_title("CO2 ban đêm (ppm) theo giờ kể từ 23:00")
    axis.set_xlabel("Giờ kể từ 23:00")
    axis.set_xlim(left=0.0)
    axis.legend(loc="upper left")
    figure.tight_layout()

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    path = args.figure_dir / "nights_comparison.png"
    figure.savefig(path)
    print(f"figure: {path}")


if __name__ == "__main__":
    main()
