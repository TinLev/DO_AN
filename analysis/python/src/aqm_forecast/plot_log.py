"""Turn a serial log into data tables and an overview figure.

    python -m aqm_forecast.plot_log path/to/device-monitor-YYMMDD-HHMMSS.log

Writes <name>_1s.csv and <name>_1min.csv to data/interim and
<name>_overview.png to analysis/python/figures.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt

from . import plotting
from .dataset import read_serial_log, to_regular
from .spike_filter import clean_co2

REPO_ROOT = Path(__file__).resolve().parents[4]

# Must match the limits in firmware/include/app_config.h.
CO2_LIMITS = {"notice": 1000.0, "warning": 1500.0, "critical": 2000.0}
LIMIT_LABELS = {"notice": "Lưu ý", "warning": "Cảnh báo", "critical": "Nguy hiểm"}


def overview_figure(samples, minute, title: str):
    plotting.apply_style()
    figure, (co2_axis, temp_axis, rh_axis) = plt.subplots(
        3, 1, figsize=(10, 8), sharex=True, height_ratios=[2.2, 1, 1],
    )

    co2_axis.plot(samples.index, samples["co2_raw"], color=plotting.SERIES[0],
                  linewidth=1.0, label="Giá trị đo")
    co2_axis.plot(samples.index, samples["co2_clean"], color=plotting.SERIES[1],
                  label="Sau lọc (giới hạn tốc độ, Kalman)")
    # The axis follows the room level; plumes near the sensor reach many
    # times that and would flatten everything else if they set the scale.
    top = max(float(samples["co2_clean"].max()) * 1.3, 700.0)
    clipped = int((samples["co2_raw"] > top).sum())
    co2_axis.set_ylim(float(samples["co2_raw"].min()) - 20.0, top)
    if clipped:
        co2_axis.annotate(f"{clipped} mẫu vượt khung hình (đợt vọt cục bộ, lớn nhất "
                          f"{samples['co2_raw'].max():.0f} ppm)", xy=(0.995, 0.97),
                          xycoords="axes fraction", ha="right", va="top", fontsize=8,
                          color=plotting.INK_SECONDARY)
    for level, limit in CO2_LIMITS.items():
        if limit > top:
            continue
        co2_axis.axhline(limit, color=plotting.STATUS[level], linewidth=1.2, linestyle="--")
        co2_axis.annotate(f"{LIMIT_LABELS[level]} {limit:.0f}", xy=(1.0, limit),
                          xycoords=("axes fraction", "data"), xytext=(-4, 3),
                          textcoords="offset points", ha="right", va="bottom",
                          fontsize=8, color=plotting.INK_SECONDARY)
    co2_axis.set_title("Nồng độ CO2 (ppm)")
    co2_axis.legend(loc="upper left", ncols=2, handlelength=1.6, columnspacing=2.0)

    temp_axis.plot(minute.index, minute["temp_c"], color=plotting.SERIES[0])
    temp_axis.set_title("Nhiệt độ (°C), trung bình 1 phút")

    rh_axis.plot(minute.index, minute["rh_pct"], color=plotting.SERIES[0])
    rh_axis.set_title("Độ ẩm tương đối (%), trung bình 1 phút")

    span_hours = (samples.index[-1] - samples.index[0]).total_seconds() / 3600.0
    rh_axis.xaxis.set_major_locator(mdates.AutoDateLocator(maxticks=9))
    rh_axis.xaxis.set_major_formatter(
        mdates.DateFormatter("%H:%M" if span_hours <= 24 else "%d/%m %H:%M"))
    figure.suptitle(title, x=0.01, ha="left", fontsize=12, fontweight="bold")
    figure.tight_layout()
    return figure


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("--data-dir", type=Path, default=REPO_ROOT / "data" / "interim")
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    log = read_serial_log(args.log)
    samples = log.samples
    if samples.empty:
        raise SystemExit(f"no data rows found in {args.log}")
    # Recomputed here rather than taken from the log, so that every night is
    # filtered the same way whatever firmware recorded it.
    samples["co2_clean"] = clean_co2(samples["co2_raw"])
    minute = to_regular(samples, "1min")

    args.data_dir.mkdir(parents=True, exist_ok=True)
    args.figure_dir.mkdir(parents=True, exist_ok=True)
    stem = args.log.stem
    samples.to_csv(args.data_dir / f"{stem}_1s.csv")
    minute.to_csv(args.data_dir / f"{stem}_1min.csv")
    if not log.events.empty:
        log.events.to_csv(args.data_dir / f"{stem}_events.csv", index=False)

    span = f"{samples.index[0]:%d/%m/%Y %H:%M} – {samples.index[-1]:%d/%m/%Y %H:%M}"
    figure = overview_figure(samples, minute, f"Số liệu đo, {span}")
    figure_path = args.figure_dir / f"{stem}_overview.png"
    figure.savefig(figure_path)

    duration = samples.index[-1] - samples.index[0]
    print(f"samples:   {len(samples)} over {duration}, {samples['boot'].nunique()} boot(s)")
    print(f"co2 raw (ppm):      min {samples['co2_raw'].min():.0f}, "
          f"mean {samples['co2_raw'].mean():.0f}, max {samples['co2_raw'].max():.0f}")
    print(f"co2 filtered (ppm): min {samples['co2_clean'].min():.0f}, "
          f"mean {samples['co2_clean'].mean():.0f}, max {samples['co2_clean'].max():.0f}")
    print(f"events:    {len(log.events)}")
    print(f"tables:    {args.data_dir / (stem + '_1min.csv')}")
    print(f"figure:    {figure_path}")


if __name__ == "__main__":
    main()
