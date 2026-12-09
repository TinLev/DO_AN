"""Morning routine: analyse the newest log in one step.

    python -m aqm_forecast.nightly            (newest log in data/raw or firmware/logs)
    python -m aqm_forecast.nightly path/to/file.log

Produces the tables and the overview figure, then, if the log is long
enough, the model comparison, and the comparison across all recordings.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

from . import cross_session, plot_log, run_baselines

REPO_ROOT = Path(__file__).resolve().parents[4]
LOG_FOLDERS = [REPO_ROOT / "data" / "raw", REPO_ROOT / "firmware" / "logs"]
MIN_MINUTES_FOR_MODELS = 180


def newest_log() -> Path | None:
    logs = [path for folder in LOG_FOLDERS if folder.is_dir() for path in folder.glob("*.log")]
    return max(logs, key=lambda path: path.stat().st_mtime) if logs else None


def run(module, arguments: list[str]) -> None:
    saved = sys.argv
    sys.argv = [module.__name__, *arguments]
    try:
        module.main()
    finally:
        sys.argv = saved


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path, nargs="?")
    args = parser.parse_args()

    log = args.log or newest_log()
    if log is None:
        raise SystemExit("no .log file found in " + " or ".join(str(f) for f in LOG_FOLDERS))
    print(f"log: {log}\n")

    run(plot_log, [str(log)])

    table = REPO_ROOT / "data" / "interim" / f"{log.stem}_1min.csv"
    minutes = int(pd.read_csv(table)["co2_raw"].notna().sum())
    if minutes < MIN_MINUTES_FOR_MODELS:
        print(f"\nonly {minutes} minutes of CO2 data: at least {MIN_MINUTES_FOR_MODELS} are "
              "needed for the model comparison, skipped")
        return

    print()
    try:
        run(run_baselines, [str(table)])
    except ValueError as error:
        print(f"model comparison skipped: {error}")

    # Every recording long enough to score, fitted on the others.
    tables = [path for path in sorted(table.parent.glob("*_1min.csv"))
              if int(pd.read_csv(path)["co2_raw"].notna().sum()) >= MIN_MINUTES_FOR_MODELS]
    if len(tables) >= 2:
        print()
        run(cross_session, [str(path) for path in tables])


if __name__ == "__main__":
    main()
