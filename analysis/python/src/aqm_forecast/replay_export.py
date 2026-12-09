"""Write the raw CO2 of a recorded log as a file the firmware tests can replay.

    python -m aqm_forecast.replay_export path/to/device-monitor-....log out.csv

The output has the columns second,co2, one row per sample ("nan" for a
missing reading). The native firmware test `test_replay` reads it when the
environment variable AQM_REPLAY_LOG points to it, and runs the recorded day
through the device's own filter, alert, forecast and buzzer code:

    set AQM_REPLAY_LOG=out.csv
    pio test -e native -f test_replay -v
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

from .dataset import read_serial_log


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("log", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()

    raw = read_serial_log(args.log).samples["co2_raw"]
    table = pd.DataFrame({"second": np.arange(len(raw)), "co2": raw.to_numpy()})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(args.output, index=False, na_rep="nan", float_format="%.0f")
    print(f"{len(table)} samples from {raw.index[0]} to {raw.index[-1]} -> {args.output}")


if __name__ == "__main__":
    main()
