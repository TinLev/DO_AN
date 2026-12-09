"""Fit the on-device AR model and write its coefficients as a C++ header.

    python -m aqm_forecast.export data/interim/<name>_1min.csv

The header replaces firmware/lib/forecasting/forecast_coefficients.h, so the
coefficients are never copied by hand.
"""

from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import pandas as pd

from .dataset import fill_short_gaps
from .models import AutoRegressive

REPO_ROOT = Path(__file__).resolve().parents[4]
DEFAULT_HEADER = REPO_ROOT / "firmware" / "lib" / "forecasting" / "forecast_coefficients.h"


def c_float(value: float) -> str:
    """A C++ float literal; the digits must contain '.' or an exponent."""
    text = f"{value:.8g}"
    if "." not in text and "e" not in text:
        text += ".0"
    return text + "f"


def render_header(model: AutoRegressive, source: str, points: int) -> str:
    lags = ", ".join(c_float(value) for value in model.coefficients)
    return f"""#pragma once

#include <stddef.h>

// GENERATED FILE - do not edit. Regenerate with:
//   python -m aqm_forecast.export <table>_1min.csv
//
// Source data: {source} ({points} one-minute points)
// Generated:   {datetime.now():%Y-%m-%d %H:%M}
//
// AR({model.order}) on first differences of the one-minute CO2 series (ppm).
namespace coeffs {{

constexpr size_t kArOrder = {model.order};
constexpr float kArIntercept = {c_float(model.intercept)};
// kArLags[0] multiplies the most recent difference.
constexpr float kArLags[kArOrder] = {{{lags}}};
constexpr float kArExogGain = {c_float(model.exog_gain)};

}}  // namespace coeffs
"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("table", type=Path)
    parser.add_argument("--order", type=int, default=5)
    parser.add_argument("--with-occupancy", action="store_true",
                        help="include the occupancy input (needs a working presence sensor)")
    parser.add_argument("--out", type=Path, default=DEFAULT_HEADER)
    parser.add_argument("--json", type=Path, default=None,
                        help="also write the model for the cloud forecast service, e.g. "
                             "cloud/forecast_service/model/ar_model.json")
    args = parser.parse_args()

    frame = pd.read_csv(args.table, index_col=0, parse_dates=True)
    # The device forecasts on minute means of the filtered signal.
    column = "co2_clean" if "co2_clean" in frame.columns else "co2_filt"
    co2 = fill_short_gaps(frame[column]).to_numpy()
    exog = frame["occupied"].to_numpy() if args.with_occupancy else None

    model = AutoRegressive(order=args.order, use_exog=args.with_occupancy).fit(co2, exog)
    args.out.write_text(render_header(model, args.table.name, len(co2)), encoding="utf-8")

    print(f"order {model.order}, intercept {model.intercept:.5f}, exog gain {model.exog_gain:.5f}")
    print("lags:", ", ".join(f"{value:.5f}" for value in model.coefficients))
    print(f"written: {args.out}")

    if args.json is not None:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps({
            "source": args.table.name,
            "order": model.order,
            "intercept": model.intercept,
            "lags": [float(value) for value in model.coefficients],
            "exog_gain": model.exog_gain,
        }, indent=2), encoding="utf-8")
        print(f"written: {args.json}")


if __name__ == "__main__":
    main()
