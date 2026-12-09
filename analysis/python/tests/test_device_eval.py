import unittest

import numpy as np
import pandas as pd

from aqm_forecast.device_eval import forecast_errors, warning_outcomes


def ramp_minutes(start: str, minutes: int, first: float, per_minute: float) -> pd.Series:
    index = pd.date_range(start, periods=minutes, freq="1min")
    return pd.Series(first + per_minute * np.arange(minutes), index=index)


def forecasts_at(times, now, p15, p30, limit, eta) -> pd.DataFrame:
    return pd.DataFrame({"now": now, "p15": p15, "p30": p30, "limit": limit, "eta_min": eta},
                        index=pd.to_datetime(times))


class ForecastErrors(unittest.TestCase):
    def test_exact_and_biased_forecasts(self):
        # CO2 rises 10 ppm per minute from 500 at 22:00.
        actual = ramp_minutes("2026-11-20 22:00", 120, 500.0, 10.0)
        made_at = ["2026-11-20 22:10", "2026-11-20 22:20"]
        now = [600.0, 700.0]
        forecasts = forecasts_at(made_at, now, p15=[750.0, 850.0], p30=[920.0, 1020.0],
                                 limit=1000.0, eta=0)
        table = forecast_errors(forecasts, actual).set_index("horizon_min")

        self.assertAlmostEqual(table.loc[15, "rmse"], 0.0)          # exact
        self.assertAlmostEqual(table.loc[30, "bias"], 20.0)         # 20 ppm too high
        self.assertAlmostEqual(table.loc[15, "persistence_rmse"], 150.0)
        self.assertAlmostEqual(table.loc[15, "skill"], 1.0)
        self.assertEqual(table.loc[15, "n"], 2)

    def test_forecasts_without_a_later_measurement_are_left_out(self):
        actual = ramp_minutes("2026-11-20 22:00", 20, 500.0, 10.0)      # ends 22:19
        forecasts = forecasts_at(["2026-11-20 22:00", "2026-11-20 22:10"], [500.0, 600.0],
                                 p15=[650.0, 750.0], p30=[800.0, 900.0], limit=1000.0, eta=0)
        table = forecast_errors(forecasts, actual).set_index("horizon_min")
        self.assertEqual(table.loc[15, "n"], 1)      # only 22:00 + 15 is covered
        self.assertNotIn(30, table.index)


class Warnings(unittest.TestCase):
    def test_a_run_of_warnings_counts_once_and_gets_its_real_lead_time(self):
        # Reaches 1000 ppm at 22:50.
        actual = ramp_minutes("2026-11-20 22:00", 120, 500.0, 10.0)
        times = pd.date_range("2026-11-20 22:35", periods=5, freq="1min")
        forecasts = forecasts_at(times, now=[850, 860, 870, 880, 890], p15=1000.0, p30=1150.0,
                                 limit=1000.0, eta=[15, 14, 13, 12, 11])
        outcomes = warning_outcomes(forecasts, actual)

        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes["outcome"].iloc[0], "correct")
        self.assertEqual(outcomes["announced_min"].iloc[0], 15)
        self.assertAlmostEqual(outcomes["actual_min"].iloc[0], 15.0)

    def test_a_warning_that_does_not_come_true_is_a_false_alarm(self):
        actual = pd.Series(900.0, index=pd.date_range("2026-11-20 22:00", periods=180, freq="1min"))
        forecasts = forecasts_at(["2026-11-20 22:10", "2026-11-20 22:11", "2026-11-20 22:40"],
                                 now=900.0, p15=1010.0, p30=1100.0, limit=1000.0,
                                 eta=[12, 0, 9])
        outcomes = warning_outcomes(forecasts, actual)
        # Two separate warnings (interrupted in between), neither came true.
        self.assertEqual(outcomes["outcome"].tolist(), ["false alarm", "false alarm"])
        self.assertTrue(outcomes["reached_at"].isna().all())

    def test_no_warnings(self):
        actual = ramp_minutes("2026-11-20 22:00", 60, 500.0, 1.0)
        forecasts = forecasts_at(["2026-11-20 22:10"], [510.0], p15=[525.0], p30=[540.0],
                                 limit=1000.0, eta=0)
        self.assertTrue(warning_outcomes(forecasts, actual).empty)


if __name__ == "__main__":
    unittest.main()
