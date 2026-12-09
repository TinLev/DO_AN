"""Generate a serial log from a simulated bedroom, to test the tool chain.

    python -m aqm_forecast.synthetic out_dir --days 3

The output has the same format as a real device log, so the whole pipeline
can be exercised before enough measured nights are available. Results
obtained on it say nothing about the real room.
"""

from __future__ import annotations

import argparse
from datetime import datetime
from pathlib import Path

import numpy as np

# Single-zone mass balance, same model as firmware/lib/drivers/sensor_simulator.cpp.
ROOM_VOLUME_M3 = 30.0
AIR_CHANGES_PER_HOUR = 0.5
OUTDOOR_CO2_PPM = 420.0
CO2_PER_PERSON_M3_PER_HOUR = 0.013
OCCUPANTS = 2
BEDTIME_HOUR = 23.0
WAKE_HOUR = 7.0


def simulate(days: float, start: datetime, seed: int = 1) -> list[str]:
    rng = np.random.default_rng(seed)
    count = int(days * 86400)
    hour_of_day = (start.hour + start.minute / 60.0 + np.arange(count) / 3600.0) % 24.0
    occupied = (hour_of_day >= BEDTIME_HOUR) | (hour_of_day < WAKE_HOUR)

    source = OCCUPANTS * CO2_PER_PERSON_M3_PER_HOUR / ROOM_VOLUME_M3 * 1.0e6
    co2 = np.empty(count)
    level = 550.0
    for i in range(count):
        gain = source if occupied[i] else 0.0
        level += (gain - AIR_CHANGES_PER_HOUR * (level - OUTDOOR_CO2_PPM)) / 3600.0
        co2[i] = level

    raw = np.round(co2 + rng.normal(0.0, 12.0, count))
    filtered = np.empty(count)
    estimate = raw[0]
    for i in range(count):
        estimate += 0.12 * (raw[i] - estimate)
        filtered[i] = estimate

    temperature = 27.0 - 1.5 * occupied + rng.normal(0.0, 0.05, count)
    humidity = 60.0 + 4.0 * occupied + rng.normal(0.0, 0.3, count)

    lines = ["uptime_ms,co2_raw,co2_filt,pm25_raw,pm25_filt,"
             "temp_c,rh_pct,press_hpa,occupied,co2_level"]
    for i in range(count):
        level_name = ("critical" if filtered[i] >= 2000 else "warning" if filtered[i] >= 1500
                      else "notice" if filtered[i] >= 1000 else "normal")
        lines.append(f"{(i + 1) * 1000},{raw[i]:.0f},{filtered[i]:.1f},nan,nan,"
                     f"{temperature[i]:.2f},{humidity[i]:.1f},nan,{int(occupied[i])},{level_name}")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--days", type=float, default=3.0)
    parser.add_argument("--start", default="2026-11-01T18:00:00")
    args = parser.parse_args()

    start = datetime.fromisoformat(args.start)
    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"synthetic-{start:%y%m%d-%H%M%S}.log"
    path.write_text("\n".join(simulate(args.days, start)) + "\n", encoding="utf-8")
    print(path)


if __name__ == "__main__":
    main()
