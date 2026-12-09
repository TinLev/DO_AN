"""Compare the baseline CO2 forecast models on a 1-minute table.

    python -m aqm_forecast.run_baselines data/interim/<name>_1min.csv

The first part of the series is used to fit the models, the rest to score
them, walking forward one minute at a time.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from . import plotting
from .dataset import fill_short_gaps
from .evaluation import early_warning_score, period_errors, skill_table, walk_forward
from .models import AutoRegressive, DriftPersistence, LinearTrend, Persistence

REPO_ROOT = Path(__file__).resolve().parents[4]
HORIZONS_MIN = [5, 15, 30, 60]


def error_figure(table: pd.DataFrame, title: str):
    plotting.apply_style()
    figure, axis = plt.subplots(figsize=(8, 4.5))
    ends = []
    for color, (model, rows) in zip(plotting.SERIES, table.groupby("model", sort=False)):
        axis.plot(rows["horizon"], rows["rmse"], color=color, marker="o", markersize=7,
                  markeredgecolor=plotting.SURFACE, markeredgewidth=1.5, label=model)
        ends.append((float(rows["rmse"].iloc[-1]), float(rows["horizon"].iloc[-1]), model))

    # End-of-line labels, pushed apart where two lines finish close together.
    min_gap = 0.06 * max(end for end, _, _ in ends)
    label_y = None
    for end, horizon, model in sorted(ends):
        label_y = end if label_y is None else max(end, label_y + min_gap)
        axis.annotate(model, xy=(horizon, end), xytext=(horizon * 1.03, label_y),
                      va="center", fontsize=9, color=plotting.INK_SECONDARY)
    axis.set_xticks(HORIZONS_MIN)
    axis.set_xlabel("Tầm dự báo (phút)")
    axis.set_title("Sai số RMSE của dự báo CO2 (ppm)")
    axis.set_ylim(bottom=0)
    axis.margins(x=0.12)
    axis.legend(loc="upper left")
    figure.suptitle(title, x=0.01, ha="left", fontsize=12, fontweight="bold")
    figure.tight_layout()
    return figure


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("table", type=Path)
    parser.add_argument("--train-fraction", type=float, default=0.6)
    parser.add_argument("--threshold", type=float, default=1000.0,
                        help="CO2 limit (ppm) used to score the early warning")
    parser.add_argument("--hysteresis", type=float, default=100.0,
                        help="an event counts again only after CO2 has fallen this far "
                             "below the limit (the device's alert hysteresis)")
    parser.add_argument("--confirm", type=int, default=3,
                        help="consecutive one-minute forecasts needed before a warning "
                             "counts (kEarlyWarningConfirmMinutes on the device)")
    parser.add_argument("--periods", default="",
                        help='also score inside daily periods, e.g. '
                             '"02:00-07:30,08:00-15:30,16:00-22:00"')
    parser.add_argument("--lstm", action="store_true",
                        help="also train and score the LSTM models (needs PyTorch)")
    parser.add_argument("--figure-dir", type=Path,
                        default=REPO_ROOT / "analysis" / "python" / "figures")
    args = parser.parse_args()

    frame = pd.read_csv(args.table, index_col=0, parse_dates=True)
    # Prefer the series filtered with the current chain (plumes removed).
    column = next(c for c in ("co2_clean", "co2_filt", "co2_raw") if c in frame.columns)
    co2 = fill_short_gaps(frame[column]).to_numpy()
    occupied = frame["occupied"].to_numpy()
    train_end = int(len(co2) * args.train_fraction)

    models = [
        (Persistence(), None),
        (LinearTrend(window=10), None),
        (DriftPersistence(window=120), None),
        (AutoRegressive(order=5), None),
    ]
    # Occupancy is only informative if the sensor actually reported both states.
    occupancy_informative = pd.Series(occupied[:train_end]).nunique(dropna=True) > 1
    if occupancy_informative:
        models.append((AutoRegressive(order=5, use_exog=True), occupied))

    if args.lstm:
        from .lstm import LstmForecaster   # imported here so that PyTorch stays optional

        models.append((LstmForecaster(HORIZONS_MIN), None))
        if occupancy_informative:
            models.append((LstmForecaster(HORIZONS_MIN, use_exog=True), occupied))

    results = [walk_forward(model, co2, train_end, HORIZONS_MIN, exog=exog)
               for model, exog in models]
    table = skill_table(results)

    print(f"series: {len(co2)} min, fit on first {train_end}, "
          f"scored on {len(results[0].origins)} forecast origins")
    print(table.to_string(index=False, float_format=lambda v: f"{v:8.2f}"))

    if args.periods:
        periods = [tuple(part.strip().split("-")) for part in args.periods.split(",")]
        by_period = pd.concat([period_errors(result, frame.index, periods) for result in results],
                              ignore_index=True)
        reference = by_period[by_period["model"] == "persistence"].set_index(
            ["period", "horizon"])["rmse"]
        by_period["skill"] = 1.0 - by_period["rmse"] / pd.MultiIndex.from_frame(
            by_period[["period", "horizon"]]).map(reference)
        print("\nRMSE (ppm) and skill against persistence, by period:")
        for period, rows in by_period.groupby("period", sort=False):
            print(f"  {period}  ({int(rows['n'].iloc[0])} origins)")
            for model, model_rows in rows.groupby("model", sort=False):
                cells = "  ".join(f"{r.rmse:6.1f} ({r.skill:+.2f})" for r in model_rows.itertuples())
                print(f"    {model:<12} {cells}")

    print(f"\nearly warning, limit {args.threshold:.0f} ppm, "
          f"hysteresis {args.hysteresis:.0f} ppm, confirmed by {args.confirm} forecasts:")
    for result in results:
        for horizon in (15, 30):
            score = early_warning_score(result, co2, args.threshold, horizon, tolerance=10,
                                        hysteresis=args.hysteresis,
                                        confirm_steps=args.confirm)
            print(f"  {result.model:<12} h={horizon:>2} min  events={score.events} "
                  f"detected={score.detected} missed={score.missed} "
                  f"false_alarms={score.false_alarms} mean_lead={score.mean_lead_steps:.1f} min")

    args.figure_dir.mkdir(parents=True, exist_ok=True)
    stem = args.table.stem.removesuffix("_1min")
    figure_path = args.figure_dir / f"{stem}_baseline_rmse.png"
    error_figure(table, f"So sánh mô hình nền, {stem}").savefig(figure_path)
    print(f"\nfigure: {figure_path}")


if __name__ == "__main__":
    main()
