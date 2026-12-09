"""Design and describe the candidate digital filters by their frequency and
step responses, the Python replacement for the MATLAB script s02.

    python -m aqm_forecast.filter_design

The four linear filters compared in the thesis are a moving average, a
windowed-sinc FIR low-pass, a first-order IIR (exponential moving average) and
the steady state of the scalar Kalman filter (itself an EMA whose coefficient
follows from the measurement and process variances). Each is described by its
-3 dB cut-off, the fraction of white-noise standard deviation it lets through,
its low-frequency group delay and its 10-90 % step rise time. The parameters
match `firmware/include/app_config.h`, so the figures describe the filter that
actually runs on the device.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from . import plotting

REPO_ROOT = Path(__file__).resolve().parents[4]

# Design parameters (same values as the firmware and the old aqm_design.m).
FS_HZ = 1.0
MA_LENGTH = 10
FIR_LENGTH = 21          # odd, so the delay is a whole number of samples
FIR_CUTOFF_HZ = 0.02
EMA_ALPHA = 0.12
KALMAN_Q = 4.0           # process variance, ppm^2 per step
KALMAN_R = 225.0         # measurement variance, ppm^2


def fir_lowpass(length: int, cutoff_hz: float, fs: float) -> np.ndarray:
    """Windowed-sinc (Hamming) low-pass FIR, normalised to unit DC gain."""
    fc = cutoff_hz / fs                       # cycles per sample
    n = np.arange(length)
    middle = (length - 1) / 2.0
    x = n - middle
    with np.errstate(invalid="ignore"):
        taps = np.where(x == 0.0, 2.0 * fc, np.sin(2.0 * np.pi * fc * x) / (np.pi * x))
    window = 0.54 - 0.46 * np.cos(2.0 * np.pi * n / (length - 1))
    taps = taps * window
    return taps / taps.sum()


def kalman_steady_gain(q: float, r: float) -> float:
    """Steady-state gain of a scalar random-walk Kalman filter."""
    p_prior = (q + np.sqrt(q ** 2 + 4.0 * q * r)) / 2.0
    return float(p_prior / (p_prior + r))


def lfilter(b: np.ndarray, a: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Direct-form filtering of `x`, like scipy/MATLAB `filter` (a[0] != 0)."""
    b = np.atleast_1d(np.asarray(b, dtype=float))
    a = np.atleast_1d(np.asarray(a, dtype=float))
    y = np.zeros(len(x), dtype=float)
    for n in range(len(x)):
        acc = 0.0
        for k in range(len(b)):
            if n - k >= 0:
                acc += b[k] * x[n - k]
        for k in range(1, len(a)):
            if n - k >= 0:
                acc -= a[k] * y[n - k]
        y[n] = acc / a[0]
    return y


def freq_response(b: np.ndarray, a: np.ndarray, f: np.ndarray, fs: float) -> np.ndarray:
    """Complex frequency response at frequencies `f` (Hz)."""
    b = np.atleast_1d(np.asarray(b, dtype=float))
    a = np.atleast_1d(np.asarray(a, dtype=float))
    w = 2.0 * np.pi * np.asarray(f, dtype=float) / fs
    kb = np.arange(len(b))
    ka = np.arange(len(a))
    num = (b[None, :] * np.exp(-1j * w[:, None] * kb[None, :])).sum(axis=1)
    den = (a[None, :] * np.exp(-1j * w[:, None] * ka[None, :])).sum(axis=1)
    return num / den


@dataclass
class Filter:
    label: str
    b: np.ndarray
    a: np.ndarray


def candidate_filters() -> list[Filter]:
    ma = Filter(f"Trung bình trượt N={MA_LENGTH}",
                np.ones(MA_LENGTH) / MA_LENGTH, np.array([1.0]))
    fir = Filter(f"FIR N={FIR_LENGTH}, fc={FIR_CUTOFF_HZ:g} Hz",
                 fir_lowpass(FIR_LENGTH, FIR_CUTOFF_HZ, FS_HZ), np.array([1.0]))
    ema = Filter(f"IIR bậc 1, α={EMA_ALPHA:.2f}",
                 np.array([EMA_ALPHA]), np.array([1.0, -(1.0 - EMA_ALPHA)]))
    gain = kalman_steady_gain(KALMAN_Q, KALMAN_R)
    kal = Filter(f"Kalman xác lập, K={gain:.3f}",
                 np.array([gain]), np.array([1.0, -(1.0 - gain)]))
    return [ma, fir, ema, kal]


def cutoff_hz(b: np.ndarray, a: np.ndarray, fs: float) -> float:
    """-3 dB cut-off frequency, NaN if the response never drops that far."""
    f = np.logspace(-4, np.log10(fs / 2.0), 600)
    magnitude_db = 20.0 * np.log10(np.abs(freq_response(b, a, f, fs)))
    below = np.where(magnitude_db <= -3.0)[0]
    return float(f[below[0]]) if below.size else float("nan")


def filter_metrics(b: np.ndarray, a: np.ndarray, fs: float) -> dict:
    """Cut-off, white-noise std fraction, low-frequency delay and t90."""
    impulse = lfilter(b, a, np.concatenate([[1.0], np.zeros(4999)]))
    noise_std = float(np.sqrt(np.sum(impulse ** 2)))
    delay_s = float(np.sum(np.arange(impulse.size) * impulse) / impulse.sum() / fs)
    step = lfilter(b, a, np.ones(120))
    reached = np.where(step >= 0.9)[0]
    t90_s = float(reached[0] / fs) if reached.size else float("nan")
    return {
        "cutoff_hz": cutoff_hz(b, a, fs),
        "noise_std": noise_std,
        "delay_s": delay_s,
        "t90_s": t90_s,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    filters = candidate_filters()
    plotting.apply_style()

    # Figure 1 - magnitude response.
    f = np.logspace(-4, np.log10(FS_HZ / 2.0), 600)
    fig_mag, ax_mag = plt.subplots(figsize=(8, 4.5))
    print(f"{'filter':<26}{'fc -3dB (Hz)':>14}{'noise std (x)':>15}"
          f"{'delay (s)':>12}{'t90 (s)':>10}")
    for filt, colour in zip(filters, plotting.SERIES):
        magnitude_db = 20.0 * np.log10(np.abs(freq_response(filt.b, filt.a, f, FS_HZ)))
        ax_mag.semilogx(f, magnitude_db, color=colour, linewidth=1.6, label=filt.label)
        m = filter_metrics(filt.b, filt.a, FS_HZ)
        print(f"{filt.label:<26}{m['cutoff_hz']:>14.4f}{m['noise_std']:>15.3f}"
              f"{m['delay_s']:>12.1f}{m['t90_s']:>10.0f}")
    ax_mag.axhline(-3.0, color=plotting.AXIS, linewidth=1.0, linestyle="--")
    ax_mag.annotate("-3 dB", xy=(f[0], -3.0), xytext=(2, 3),
                    textcoords="offset points", fontsize=8, color=plotting.INK_MUTED)
    ax_mag.set_ylim(-60, 5)
    ax_mag.set_title("Đáp ứng biên độ của các bộ lọc (dB)")
    ax_mag.set_xlabel("Tần số (Hz)")
    ax_mag.set_ylabel("Biên độ (dB)")
    ax_mag.legend(loc="lower left", fontsize=8)
    fig_mag.tight_layout()

    # Figure 2 - step response.
    fig_step, ax_step = plt.subplots(figsize=(8, 4.5))
    t = np.arange(120) / FS_HZ
    for filt, colour in zip(filters, plotting.SERIES):
        step = lfilter(filt.b, filt.a, np.ones(120))
        ax_step.plot(t, step, color=colour, linewidth=1.6, label=filt.label)
    ax_step.axhline(0.9, color=plotting.AXIS, linewidth=1.0, linestyle="--")
    ax_step.set_title("Đáp ứng bước của các bộ lọc")
    ax_step.set_xlabel("Thời gian (s)")
    ax_step.set_ylabel("Đầu ra (chuẩn hóa)")
    ax_step.legend(loc="lower right", fontsize=8)
    fig_step.tight_layout()

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    mag_path = args.figure_dir / "filter_magnitude_response.png"
    step_path = args.figure_dir / "filter_step_response.png"
    fig_mag.savefig(mag_path)
    fig_step.savefig(step_path)
    print(f"\nfigures: {mag_path}\n         {step_path}")


if __name__ == "__main__":
    main()
