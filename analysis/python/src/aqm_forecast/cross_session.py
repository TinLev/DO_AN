"""Score the forecast models on each recording with models fitted on the others.

    python -m aqm_forecast.cross_session data/interim/<a>_1min.csv data/interim/<b>_1min.csv ...

For every recording ("session") the fitted models (AR) get their
coefficients from all the other sessions and are then scored over the whole
of this one, so no number in the table comes from data the model has seen.
The models without fitted coefficients (persistence, trend, drift) are scored
on the same forecast origins.

The sessions are also written as one table, `data/processed/sessions_1min.csv`,
with a `session` column.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .dataset import fill_short_gaps
from .evaluation import WalkForwardResult, skill_table, walk_forward
from .models import AutoRegressive, DriftPersistence, LinearTrend, Persistence

REPO_ROOT = Path(__file__).resolve().parents[4]
HORIZONS_MIN = [5, 15, 30, 60]


def load_session(path: Path) -> pd.DataFrame:
    frame = pd.read_csv(path, index_col=0, parse_dates=True)
    column = next(c for c in ("co2_clean", "co2_filt", "co2_raw") if c in frame.columns)
    frame = frame.assign(co2=fill_short_gaps(frame[column]))
    frame.insert(0, "session", path.stem.removesuffix("_1min"))
    return frame


def joined(series: list[np.ndarray]) -> np.ndarray:
    """Series end to end with a gap between them, so that no fitted window
    runs from one session into the next."""
    parts: list[np.ndarray] = []
    for values in series:
        parts += [np.asarray(values, dtype=float), np.array([np.nan])]
    return np.concatenate(parts[:-1])


def make_models() -> list:
    return [Persistence(), LinearTrend(window=10), DriftPersistence(window=120),
            AutoRegressive(order=5)]


def leave_one_out(sessions: dict[str, np.ndarray],
                  horizons: list[int] = HORIZONS_MIN) -> dict[str, list[WalkForwardResult]]:
    """For each session: the results of every model, fitted on the other sessions."""
    if len(sessions) < 2:
        raise ValueError("at least two sessions are needed")
    out = {}
    for name, values in sessions.items():
        others = joined([v for other, v in sessions.items() if other != name])
        models = [model.fit(others) for model in make_models()]
        first_origin = max(model.min_history for model in models) - 1
        out[name] = [walk_forward(model, values, first_origin, horizons, fit=False)
                     for model in models]
    return out


def pooled(results: dict[str, list[WalkForwardResult]]) -> list[WalkForwardResult]:
    """All sessions' forecasts of each model put together."""
    names = [result.model for result in next(iter(results.values()))]
    merged = []
    for position, model in enumerate(names):
        parts = [session[position] for session in results.values()]
        horizons = list(parts[0].forecasts)
        merged.append(WalkForwardResult(
            model=model,
            origins=np.concatenate([part.origins for part in parts]),
            forecasts={h: np.concatenate([part.forecasts[h] for part in parts]) for h in horizons},
            actuals={h: np.concatenate([part.actuals[h] for part in parts]) for h in horizons},
        ))
    return merged


def print_table(title: str, results: list[WalkForwardResult]) -> None:
    table = skill_table(results)
    print(f"{title}  ({len(results[0].origins)} forecast origins)")
    print("  model         " + "".join(f"{h:>4} min      " for h in HORIZONS_MIN))
    for model, rows in table.groupby("model", sort=False):
        cells = "  ".join(f"{r.rmse:6.1f} ({r.skill:+.2f})" for r in rows.itertuples())
        print(f"  {model:<12} {cells}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("tables", type=Path, nargs="+")
    parser.add_argument("--out", type=Path,
                        default=REPO_ROOT / "data" / "processed" / "sessions_1min.csv")
    args = parser.parse_args()

    frames = [load_session(path) for path in args.tables]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    pd.concat(frames).to_csv(args.out)
    print(f"sessions table: {args.out}\n")

    sessions = {frame["session"].iloc[0]: frame["co2"].to_numpy() for frame in frames}
    results = leave_one_out(sessions)
    print("RMSE in ppm (skill against persistence); AR fitted on the other sessions\n")
    for name, session_results in results.items():
        print_table(name, session_results)
        print()
    print_table("all sessions together", pooled(results))


if __name__ == "__main__":
    main()
