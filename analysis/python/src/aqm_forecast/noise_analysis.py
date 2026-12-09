"""Characterise the fluctuation of the measured CO2 on two time scales.

    python -m aqm_forecast.noise_analysis path/to/device-monitor-....log

Second to second: the difference between consecutive raw samples, outside
breath plumes, bounds the white measurement noise of the sensor.

Minute to minute: the one-minute means of the cleaned signal, compared with
their own slow trend (a centred 61-minute mean), show how far and for how
long the reading wanders around the level of the room, and how the change
over k minutes grows with k. A change that grows like sqrt(k) is what a
random walk does, and it decides what a forecast can achieve.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import plotting
from .dataset import read_serial_log
from .spike_filter import clean_co2

REPO_ROOT = Path(__file__).resolve().parents[4]
PLUME_STEP_PPM = 15.0      # a jump this large between two samples is a plume
TREND_WINDOW_MIN = 61
LAGS_MIN = [1, 2, 3, 5, 8, 12, 20, 30]
SPANS_MIN = [1, 2, 5, 10, 15, 30, 60]


def autocorrelation(x: np.ndarray, lag: int) -> float:
    return float(np.corrcoef(x[:-lag], x[lag:])[0, 1])


def fast_noise(raw: pd.Series) -> dict[str, float]:
    """Statistics of the sample-to-sample differences outside plumes."""
    step = raw.diff().dropna().to_numpy()
    calm = np.abs(step) < PLUME_STEP_PPM
    # A sample next to a plume step is left out as well.
    calm[1:] &= calm[:-1]
    quiet = step[calm]
    return {
        "samples": int(len(step)),
        "plume_fraction": float(1.0 - calm.mean()),
        "step_std": float(quiet.std()),
        "step_lag1": autocorrelation(quiet, 1),
        # Independent noise of variance s2 on each sample gives a step
        # variance of 2*s2, so this is an upper bound for the white noise.
        "white_noise_bound": float(quiet.std() / np.sqrt(2.0)),
    }


def slow_fluctuation(minutes: pd.Series) -> dict:
    trend = minutes.rolling(TREND_WINDOW_MIN, center=True, min_periods=TREND_WINDOW_MIN).mean()
    residual = (minutes - trend).dropna().to_numpy()
    values = minutes.dropna().to_numpy()
    one_step = np.diff(values)
    return {
        "residual_std": float(residual.std()),
        "autocorrelation": {lag: autocorrelation(residual, lag) for lag in LAGS_MIN},
        "step_std": float(one_step.std()),
        "change_std": {span: float((values[span:] - values[:-span]).std()) for span in SPANS_MIN},
        "trend": trend,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--start", default=None, help='optional, e.g. "2026-11-19 03:00"')
    parser.add_argument("--end", default=None)
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    raw = read_serial_log(args.log).samples["co2_raw"].dropna()
    minutes = clean_co2(raw).resample("1min").mean()
    if args.start or args.end:
        raw = raw[args.start:args.end]
        minutes = minutes[args.start:args.end]

    fast = fast_noise(raw)
    slow = slow_fluctuation(minutes)

    print(f"{raw.index[0]:%d/%m %H:%M} – {raw.index[-1]:%d/%m %H:%M}, {fast['samples']} samples")
    print("\nsecond to second (raw, outside plumes)")
    print(f"  samples in or next to a plume step   {100 * fast['plume_fraction']:.2f} %")
    print(f"  std of the 1-s difference            {fast['step_std']:.2f} ppm")
    print(f"  lag-1 autocorrelation of differences {fast['step_lag1']:+.2f}")
    print(f"  white measurement noise, at most     {fast['white_noise_bound']:.2f} ppm")
    print("\nminute to minute (cleaned, one-minute means)")
    print(f"  std around the {TREND_WINDOW_MIN}-minute trend       {slow['residual_std']:.1f} ppm")
    print("  autocorrelation of that residual     "
          + "  ".join(f"{lag} min {value:+.2f}" for lag, value in slow["autocorrelation"].items()))
    print(f"  std of the 1-minute change           {slow['step_std']:.1f} ppm")
    print("  std of the change over k minutes (measured / random walk from the 1-minute value)")
    for span, value in slow["change_std"].items():
        print(f"    {span:>2} min  {value:6.1f} / {slow['step_std'] * np.sqrt(span):6.1f}")

    plotting.apply_style()
    figure, (signal_axis, corr_axis, growth_axis) = plt.subplots(
        1, 3, figsize=(13, 4.2), gridspec_kw={"width_ratios": [1.5, 1, 1]})

    # Four hours from the middle of the record show the wander most clearly.
    middle = minutes.index[len(minutes) // 2]
    window = minutes[middle - pd.Timedelta(hours=2):middle + pd.Timedelta(hours=2)]
    signal_axis.plot(window.index, window.to_numpy(), color=plotting.INK_MUTED, linewidth=1.0,
                     label="Trung bình 1 phút")
    signal_axis.plot(window.index, slow["trend"][window.index].to_numpy(),
                     color=plotting.SERIES[1], label=f"Xu hướng {TREND_WINDOW_MIN} phút")
    signal_axis.set_title("CO2 (ppm), bốn giờ giữa bản ghi")
    signal_axis.xaxis.set_major_formatter(plt.matplotlib.dates.DateFormatter("%H:%M"))
    signal_axis.legend(loc="best")

    lags = list(slow["autocorrelation"])
    corr_axis.axhline(0.0, color=plotting.AXIS, linewidth=1.0)
    corr_axis.plot(lags, list(slow["autocorrelation"].values()), color=plotting.SERIES[0],
                   marker="o", markersize=6, markeredgecolor=plotting.SURFACE)
    corr_axis.set_title("Tự tương quan của phần dư")
    corr_axis.set_xlabel("Độ trễ (phút)")
    corr_axis.set_ylim(-0.5, 1.0)

    spans = np.array(list(slow["change_std"]))
    growth_axis.plot(spans, list(slow["change_std"].values()), color=plotting.SERIES[0],
                     marker="o", markersize=6, markeredgecolor=plotting.SURFACE, label="Đo được")
    growth_axis.plot(spans, slow["step_std"] * np.sqrt(spans), color=plotting.INK_MUTED,
                     linestyle="--", linewidth=1.5, label="Bước ngẫu nhiên (căn bậc hai)")
    growth_axis.set_title("Độ lệch chuẩn của độ thay đổi (ppm)")
    growth_axis.set_xlabel("Khoảng thời gian (phút)")
    growth_axis.set_ylim(bottom=0)
    growth_axis.legend(loc="lower right")
    figure.tight_layout()

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    path = args.figure_dir / f"{args.log.stem}_noise.png"
    figure.savefig(path)
    print(f"\nfigure: {path}")


if __name__ == "__main__":
    main()
