"""Closed-loop simulation of the CO2 ventilation control, used to choose gains.

    python -m aqm_forecast.control_sim

The room is the single-zone mass balance used elsewhere in the project,
with the fan adding air changes in proportion to its speed:

    dC/dt = n*G/V*1e6 - (ACH0 + ACH_fan * u) * (C - C_out)        u in [0, 1]

The controllers are the same difference equations as in firmware/lib/control,
stepped once per second. The room parameters are assumptions, so the gains
found here are a starting point to be re-tuned on measurements.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from . import plotting

REPO_ROOT = Path(__file__).resolve().parents[4]

ROOM_VOLUME_M3 = 90.0
BASE_AIR_CHANGES_PER_HOUR = 0.3
FAN_AIR_CHANGES_PER_HOUR = 0.7
OUTDOOR_CO2_PPM = 420.0
CO2_PER_PERSON_M3_PER_HOUR = 0.013
OCCUPANTS = 2
SENSOR_NOISE_PPM = 12.0
KALMAN_GAIN = 0.12

SETPOINT_PPM = 1000.0
ON_ABOVE_PPM = 1000.0
OFF_BELOW_PPM = 900.0
MIN_FAN_FRACTION = 0.2


class Hysteresis:
    def __init__(self, on_above: float, off_below: float) -> None:
        self.on_above, self.off_below, self.on = on_above, off_below, False

    def update(self, value: float, dt: float) -> float:
        if value >= self.on_above:
            self.on = True
        elif value <= self.off_below:
            self.on = False
        return 1.0 if self.on else 0.0


class Pi:
    """PI with output clamping and conditional integration (anti-windup)."""

    def __init__(self, kp: float, ki: float) -> None:
        self.kp, self.ki, self.integral = kp, ki, 0.0

    def update(self, value: float, dt: float) -> float:
        error = value - SETPOINT_PPM
        unclamped = self.kp * error + self.integral + self.ki * error * dt
        output = min(max(unclamped, 0.0), 1.0)
        if output == unclamped:
            self.integral += self.ki * error * dt
        return output


class NoControl:
    def update(self, value: float, dt: float) -> float:
        return 0.0


@dataclass
class Run:
    name: str
    hours: np.ndarray
    co2: np.ndarray
    fan: np.ndarray

    def metrics(self) -> dict[str, float]:
        dt_h = self.hours[1] - self.hours[0]
        return {
            "peak_ppm": float(self.co2.max()),
            "hours_above_setpoint": float(np.sum(self.co2 > SETPOINT_PPM + 50.0) * dt_h),
            "fan_equivalent_hours": float(np.sum(self.fan) * dt_h),
            "fan_starts": int(np.sum((self.fan[1:] > 0) & (self.fan[:-1] == 0))),
        }


def simulate(name: str, controller, hours: float = 9.0, seed: int = 3) -> Run:
    rng = np.random.default_rng(seed)
    steps = int(hours * 3600)
    source = OCCUPANTS * CO2_PER_PERSON_M3_PER_HOUR / ROOM_VOLUME_M3 * 1.0e6

    level = 600.0
    estimate = level
    command = 0.0
    co2 = np.empty(steps)
    fan = np.empty(steps)
    for i in range(steps):
        # A fan cannot run reliably below its minimum speed.
        speed = 0.0 if command < 0.02 else max(command, MIN_FAN_FRACTION)
        ach = BASE_AIR_CHANGES_PER_HOUR + FAN_AIR_CHANGES_PER_HOUR * speed
        level += (source - ach * (level - OUTDOOR_CO2_PPM)) / 3600.0
        estimate += KALMAN_GAIN * (level + rng.normal(0.0, SENSOR_NOISE_PPM) - estimate)
        command = controller.update(estimate, 1.0)
        co2[i], fan[i] = level, speed
    return Run(name, np.arange(steps) / 3600.0, co2, fan)


FIRMWARE_MODES = [
    ("off", "Không điều khiển"),
    ("on-off", "Đóng cắt có vùng trễ"),
    ("pi", "PI"),
    ("predictive", "Đóng cắt theo dự báo"),
    ("pi-predictive", "PI theo dự báo"),
]


def load_firmware_runs(folder: Path) -> list[Run]:
    """Nights simulated by the firmware's own code (test_closed_loop), one CSV per mode."""
    runs = []
    for mode, label in FIRMWARE_MODES:
        path = folder / f"firmware_sim_{mode}.csv"
        if not path.is_file():
            continue
        table = np.genfromtxt(path, delimiter=",", names=True)
        runs.append(Run(label, table["hour"], table["co2"], table["fan"]))
    if not runs:
        raise SystemExit(f"no firmware_sim_*.csv in {folder}; run the firmware test "
                         "test_closed_loop with AQM_SIM_OUT set to that folder")
    return runs


def comparison_figure(runs: list[Run]):
    plotting.apply_style()
    figure, (co2_axis, fan_axis) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True,
                                               height_ratios=[1.6, 1])
    for color, run in zip(plotting.SERIES, runs):
        co2_axis.plot(run.hours, run.co2, color=color, label=run.name)
        fan_axis.plot(run.hours, 100.0 * run.fan, color=color, linewidth=1.5)
    co2_axis.axhline(SETPOINT_PPM, color=plotting.AXIS, linewidth=1.2, linestyle="--")
    co2_axis.annotate(f"Giá trị đặt {SETPOINT_PPM:.0f}", xy=(1.0, SETPOINT_PPM),
                      xycoords=("axes fraction", "data"), xytext=(-4, 3),
                      textcoords="offset points", ha="right", va="bottom", fontsize=8,
                      color=plotting.INK_SECONDARY)
    co2_axis.set_title("CO2 trong phòng (ppm), mô phỏng")
    co2_axis.legend(loc="upper left", ncols=2)
    fan_axis.set_title("Tốc độ quạt (%)")
    fan_axis.set_xlabel("Thời gian từ lúc đi ngủ (giờ)")
    fan_axis.set_ylim(-5, 105)
    figure.tight_layout()
    return figure


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--kp", type=float, default=0.005, help="fan fraction per ppm")
    parser.add_argument("--ki", type=float, default=4.0e-6, help="fan fraction per ppm per s")
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    parser.add_argument("--from-firmware", type=Path, default=None, metavar="FOLDER",
                        help="plot the nights simulated by the firmware code instead of "
                             "simulating here (CSV files written by test_closed_loop)")
    args = parser.parse_args()

    if args.from_firmware is not None:
        runs = load_firmware_runs(args.from_firmware)
        figure_name = "control_simulation_firmware.png"
    else:
        runs = [
            simulate("Không điều khiển", NoControl()),
            simulate("Đóng cắt có vùng trễ", Hysteresis(ON_ABOVE_PPM, OFF_BELOW_PPM)),
            simulate("PI", Pi(args.kp, args.ki)),
        ]
        figure_name = "control_simulation.png"
    for run in runs:
        m = run.metrics()
        print(f"{run.name:<22} peak={m['peak_ppm']:7.0f} ppm  "
              f"above_setpoint={m['hours_above_setpoint']:5.2f} h  "
              f"fan={m['fan_equivalent_hours']:5.2f} h  starts={m['fan_starts']}")

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    path = args.figure_dir / figure_name
    comparison_figure(runs).savefig(path)
    print(f"figure: {path}")


if __name__ == "__main__":
    main()
