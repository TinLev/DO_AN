"""Estimate the air-exchange rate of the room from a recorded CO2 transient.

    python -m aqm_forecast.ventilation path/to/device-monitor-....log \
        --start "2026-11-19 16:02" --end "2026-11-19 16:45" --volume 90

After the ventilation of a room changes (a door or window is opened, a fan
starts), the single-zone mass balance

    dC/dt = S - lambda * (C - C_in)

gives an exponential approach to a new level:

    C(t) = C_end + (C_start - C_end) * exp(-lambda * t)

`lambda` is the air-exchange rate in changes per hour, and C_end is the level
the room settles at: the concentration of the incoming air plus S / lambda.
The three parameters are fitted to the one-minute means of the cleaned CO2.

The window is chosen by hand, so the fit is repeated with the window shifted
and shortened; the spread of those fits is reported as the uncertainty.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import plotting
from .dataset import read_serial_log
from .spike_filter import clean_co2

REPO_ROOT = Path(__file__).resolve().parents[4]

RATES_PER_HOUR = np.arange(0.02, 30.0, 0.01)
MIN_POINTS = 10


@dataclass
class Fit:
    rate_per_hour: float
    end_ppm: float
    start_ppm: float
    rmse_ppm: float
    points: int

    @property
    def time_constant_min(self) -> float:
        return 60.0 / self.rate_per_hour


def fit_exponential(hours: np.ndarray, ppm: np.ndarray) -> Fit:
    """Least squares over a grid of rates; for each rate the two remaining
    parameters enter linearly and are solved exactly."""
    best = None
    for rate in RATES_PER_HOUR:
        design = np.column_stack([np.ones_like(hours), np.exp(-rate * hours)])
        coefficients, *_ = np.linalg.lstsq(design, ppm, rcond=None)
        residual = float(((design @ coefficients - ppm) ** 2).sum())
        if best is None or residual < best[0]:
            best = (residual, rate, coefficients)
    residual, rate, (end, amplitude) = best
    return Fit(float(rate), float(end), float(end + amplitude),
               float(np.sqrt(residual / len(ppm))), len(ppm))


def fit_window(minutes: pd.Series, start: pd.Timestamp, end: pd.Timestamp) -> Fit:
    segment = minutes[start:end].dropna()
    if len(segment) < MIN_POINTS:
        raise ValueError(f"only {len(segment)} one-minute values between {start} and {end}")
    hours = (segment.index - segment.index[0]).total_seconds().to_numpy() / 3600.0
    return fit_exponential(hours, segment.to_numpy())


def window_variants(start: pd.Timestamp, end: pd.Timestamp) -> list[tuple[pd.Timestamp, pd.Timestamp]]:
    """The chosen window, moved by a few minutes at the start and shortened or
    lengthened by a quarter at the end."""
    span = end - start
    variants = []
    for shift_min in (-2, 0, 2):
        for scale in (0.75, 1.0, 1.25):
            variants.append((start + pd.Timedelta(minutes=shift_min), start + span * scale))
    return variants


def one_minute_means(log: Path) -> pd.Series:
    samples = read_serial_log(log).samples
    return clean_co2(samples["co2_raw"]).resample("1min").mean()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--start", required=True, help='e.g. "2026-11-19 16:02"')
    parser.add_argument("--end", required=True)
    parser.add_argument("--volume", type=float, default=None,
                        help="room volume in m3, to express the rate as an air flow")
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    start, end = pd.Timestamp(args.start), pd.Timestamp(args.end)
    minutes = one_minute_means(args.log)
    fit = fit_window(minutes, start, end)

    rates, ends = [], []
    for variant_start, variant_end in window_variants(start, end):
        try:
            variant = fit_window(minutes, variant_start, variant_end)
        except ValueError:
            continue
        rates.append(variant.rate_per_hour)
        ends.append(variant.end_ppm)

    print(f"window {start:%d/%m %H:%M} – {end:%H:%M}, {fit.points} one-minute values")
    print(f"air-exchange rate   {fit.rate_per_hour:5.2f} /h   "
          f"(window variants {min(rates):.2f} – {max(rates):.2f})")
    print(f"time constant       {fit.time_constant_min:5.1f} min")
    print(f"level at start      {fit.start_ppm:5.0f} ppm")
    print(f"level settled at    {fit.end_ppm:5.0f} ppm  "
          f"(window variants {min(ends):.0f} – {max(ends):.0f})")
    print(f"fit error (rms)     {fit.rmse_ppm:5.1f} ppm")
    if args.volume is not None:
        print(f"equivalent air flow {fit.rate_per_hour * args.volume:5.0f} m3/h   "
              f"({min(rates) * args.volume:.0f} – {max(rates) * args.volume:.0f}) "
              f"for {args.volume:.0f} m3")

    plotting.apply_style()
    margin = (end - start) * 0.6
    shown = minutes[start - margin:end + margin].dropna()
    segment = minutes[start:end].dropna()
    hours = (segment.index - segment.index[0]).total_seconds().to_numpy() / 3600.0
    model = fit.end_ppm + (fit.start_ppm - fit.end_ppm) * np.exp(-fit.rate_per_hour * hours)

    figure, axis = plt.subplots(figsize=(9, 4.8))
    axis.plot(shown.index, shown.to_numpy(), color=plotting.INK_MUTED, linewidth=1.2,
              label="CO2 đo được (trung bình 1 phút)")
    axis.plot(segment.index, model, color=plotting.SERIES[1], linewidth=2.2,
              label=f"Hàm mũ khớp: {fit.rate_per_hour:.1f} lần/giờ, "
                    f"hằng số thời gian {fit.time_constant_min:.0f} phút")
    axis.axhline(fit.end_ppm, color=plotting.AXIS, linewidth=1.0, linestyle="--")
    axis.annotate(f"Mức ổn định {fit.end_ppm:.0f} ppm", xy=(1.0, fit.end_ppm),
                  xycoords=("axes fraction", "data"), xytext=(-4, 3),
                  textcoords="offset points", ha="right", va="bottom", fontsize=8,
                  color=plotting.INK_SECONDARY)
    axis.set_title("CO2 (ppm) sau khi thay đổi thông gió")
    axis.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
    axis.legend(loc="upper right")
    figure.tight_layout()

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    path = args.figure_dir / f"{args.log.stem}_ventilation_{start:%H%M}.png"
    figure.savefig(path)
    print(f"figure: {path}")


if __name__ == "__main__":
    main()
