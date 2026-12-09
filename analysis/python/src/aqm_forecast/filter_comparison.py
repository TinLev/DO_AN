"""Compare the candidate filters on a signal with a known truth and on real
measured CO2, the Python replacement for the MATLAB script s03.

    python -m aqm_forecast.filter_comparison <log>

Part A builds a synthetic signal whose true value is known (a slow room-like
rise, a sudden 150 ppm step and isolated impulses, plus white noise), so the
error of every filter can be measured exactly. Part B applies the same filters
to the measured CO2, where the truth is unknown, and uses a non-causal centred
average as the reference to show how far each real-time filter lags. Filter
parameters match the firmware.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from . import plotting
from .dataset import read_serial_log
from .filter_design import (EMA_ALPHA, FIR_CUTOFF_HZ, FIR_LENGTH, FS_HZ,
                            KALMAN_Q, KALMAN_R, MA_LENGTH, fir_lowpass, lfilter)
from .spike_filter import kalman, slew_limit

REPO_ROOT = Path(__file__).resolve().parents[4]
MEDIAN_WINDOW = 5
SIGMA = float(np.sqrt(KALMAN_R))


def trailing_median(x: np.ndarray, window: int = MEDIAN_WINDOW) -> np.ndarray:
    """Causal median over the last `window` samples (impulse rejection)."""
    return pd.Series(x).rolling(window, min_periods=1).median().to_numpy()


def filter_bank() -> dict:
    """Name -> causal filter, each a function of a 1-D array to a 1-D array."""
    fir_b = fir_lowpass(FIR_LENGTH, FIR_CUTOFF_HZ, FS_HZ)
    ema_b, ema_a = np.array([EMA_ALPHA]), np.array([1.0, -(1.0 - EMA_ALPHA)])
    ma_b = np.ones(MA_LENGTH) / MA_LENGTH
    return {
        "Không lọc": lambda x: np.asarray(x, dtype=float),
        "Trung vị": lambda x: trailing_median(x),
        "Trung bình trượt": lambda x: lfilter(ma_b, [1.0], x),
        "FIR thông thấp": lambda x: lfilter(fir_b, [1.0], x),
        "IIR bậc 1": lambda x: lfilter(ema_b, ema_a, x),
        "Kalman": lambda x: kalman(np.asarray(x, dtype=float)),
        "Trung vị + IIR bậc 1": lambda x: lfilter(ema_b, ema_a, trailing_median(x)),
        "Giới hạn tốc độ + Kalman": lambda x: kalman(slew_limit(np.asarray(x, dtype=float))),
    }


def synthetic_signal(seed: int = 7):
    """A room-like rise with a step and impulses, plus its noisy measurement."""
    n = 3600
    time_s = np.arange(n, dtype=float)
    truth = 600.0 + 900.0 * (1.0 - np.exp(-time_s / 1500.0))
    truth[time_s >= 2400] += 150.0
    rng = np.random.default_rng(seed)
    measured = truth + SIGMA * rng.standard_normal(n)
    impulse_at = np.array([500, 1300, 2000, 3100])
    measured[impulse_at] += 12.0 * SIGMA
    return truth, measured, impulse_at


def part_a_metrics(truth: np.ndarray, y: np.ndarray, impulse_at: np.ndarray) -> dict:
    """Exact error against the known truth."""
    settled = slice(200, None)
    error = y - truth
    rmse = float(np.sqrt(np.mean(error[settled] ** 2)))
    second = int(impulse_at[1])
    peak = float(np.max(np.abs(error[second:second + 31])))
    after = slice(2400, 2700)
    covered = np.where(y[after] - truth[2399] >= 0.9 * 150.0)[0]
    step90 = float(covered[0] / FS_HZ) if covered.size else float("nan")
    return {"rmse_true": rmse, "peak_after_impulse": peak, "step90_s": step90}


def part_b_metrics(x: np.ndarray, y: np.ndarray, reference: np.ndarray,
                   valid: slice) -> dict:
    """Lag and smoothness against a non-causal reference (truth unknown)."""
    rmse = float(np.sqrt(np.mean((y[valid] - reference[valid]) ** 2)))
    roughness = float(np.std(np.diff(y[valid])))
    start, stop = valid.start, valid.stop
    best, lag = np.inf, 0.0
    for shift in range(61):
        mismatch = np.mean((y[start:stop] - reference[start - shift:stop - shift]) ** 2)
        if mismatch < best:
            best, lag = mismatch, shift / FS_HZ
    return {"rmse_ref": rmse, "lag_s": lag, "roughness": roughness}


def longest_run(series: pd.Series) -> np.ndarray:
    """Values of the longest stretch without a gap, on the 1 s grid."""
    s = series.dropna()
    grid = s.resample("1s").mean()
    gap = grid.isna()
    group = (gap != gap.shift()).cumsum()
    runs = [g.dropna() for _, g in grid.groupby(group) if not g.dropna().empty]
    longest = max(runs, key=len)
    return longest.to_numpy()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path, help="serial log for part B")
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    bank = filter_bank()
    plotting.apply_style()

    # Part A.
    truth, measured, impulse_at = synthetic_signal(args.seed)
    rows = {}
    outputs_a = {}
    for name, fn in bank.items():
        y = fn(measured)
        outputs_a[name] = y
        rows[name] = part_a_metrics(truth, y, impulse_at)

    # Part B.
    raw = read_serial_log(args.log).samples["co2_raw"]
    x = longest_run(raw)
    window = 121
    reference = pd.Series(x).rolling(window, center=True, min_periods=window).mean().to_numpy()
    edge = (window - 1) // 2 + 200
    if x.size < 2 * edge + 600:
        raise SystemExit(f"longest run has only {x.size} samples; need {2 * edge + 600}")
    valid = slice(edge, x.size - edge)
    outputs_b = {}
    for name, fn in bank.items():
        y = fn(x)
        outputs_b[name] = y
        rows[name].update(part_b_metrics(x, y, reference, valid))

    header = (f"{'filter':<26}{'rmse_true':>11}{'peak_imp':>10}{'step90_s':>10}"
              f"{'rmse_ref':>10}{'lag_s':>8}{'rough':>8}")
    print(header)
    for name, m in rows.items():
        print(f"{name:<26}{m['rmse_true']:>11.2f}{m['peak_after_impulse']:>10.1f}"
              f"{m['step90_s']:>10.0f}{m['rmse_ref']:>10.2f}{m['lag_s']:>8.0f}"
              f"{m['roughness']:>8.2f}")

    shown = ["Trung bình trượt", "Trung vị + IIR bậc 1", "Giới hạn tốc độ + Kalman"]

    # Figure A: synthetic signal, zoom on the step.
    fig_a, (top, bottom) = plt.subplots(2, 1, figsize=(9, 6.2))
    t = np.arange(truth.size)
    top.plot(t, measured, color=plotting.SERIES[0], linewidth=0.5, alpha=0.35)
    for name, colour in zip(shown, plotting.SERIES):
        top.plot(t, outputs_a[name], color=colour, linewidth=1.2, label=name)
    top.plot(t, truth, "--", color=plotting.INK, linewidth=1.0, label="Giá trị thật")
    top.set_title("Tín hiệu thử có giá trị thật đã biết (ppm)")
    top.legend(loc="lower right", fontsize=8)
    zoom = slice(2350, 2600)
    bottom.plot(t[zoom], measured[zoom], color=plotting.SERIES[0], linewidth=0.5, alpha=0.35)
    for name, colour in zip(shown, plotting.SERIES):
        bottom.plot(t[zoom], outputs_a[name][zoom], color=colour, linewidth=1.2)
    bottom.plot(t[zoom], truth[zoom], "--", color=plotting.INK, linewidth=1.0)
    bottom.set_title("Phóng to quanh bước nhảy 150 ppm")
    bottom.set_xlabel("Thời gian (s)")
    fig_a.tight_layout()

    # Figure B: measured data after each filter.
    fig_b, ax_b = plt.subplots(figsize=(9, 4.2))
    tb = np.arange(x.size)
    ax_b.plot(tb, x, color=plotting.SERIES[0], linewidth=0.5, alpha=0.35, label="Giá trị đo")
    for name, colour in zip(shown, plotting.SERIES):
        ax_b.plot(tb, outputs_b[name], color=colour, linewidth=1.2, label=name)
    ax_b.set_title("Số liệu đo thật sau từng bộ lọc (ppm)")
    ax_b.set_xlabel("Mẫu (1 giây)")
    ax_b.legend(loc="best", fontsize=8)
    fig_b.tight_layout()

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    a_path = args.figure_dir / "filter_comparison_synthetic.png"
    b_path = args.figure_dir / "filter_comparison_measured.png"
    fig_a.savefig(a_path)
    fig_b.savefig(b_path)
    print(f"\nfigures: {a_path}\n         {b_path}")


if __name__ == "__main__":
    main()
