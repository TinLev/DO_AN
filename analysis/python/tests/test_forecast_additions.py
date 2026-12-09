import unittest

import numpy as np

from aqm_forecast.evaluation import early_warning_score, upward_crossings, walk_forward
from aqm_forecast.models import DriftPersistence, Persistence


class DriftPersistenceTest(unittest.TestCase):
    def test_a_ramp_is_continued_with_the_chosen_gain(self):
        ramp = 500.0 + 2.0 * np.arange(300)
        full = DriftPersistence(window=120, level_window=5, gain=1.0)
        level = ramp[-5:].mean()
        np.testing.assert_allclose(full.predict(ramp, 3), level + 2.0 * np.array([1, 2, 3]))
        shrunk = DriftPersistence(window=120, level_window=5, gain=0.5)
        np.testing.assert_allclose(shrunk.predict(ramp, 2), level + 1.0 * np.array([1, 2]))

    def test_a_flat_series_is_held(self):
        flat = np.full(200, 800.0)
        np.testing.assert_allclose(DriftPersistence().predict(flat, 60), 800.0)

    def test_beats_persistence_on_a_noisy_steady_rise(self):
        rng = np.random.default_rng(4)
        series = 600.0 + 2.0 * np.arange(600) + np.cumsum(rng.normal(0.0, 5.0, 600))
        drift = walk_forward(DriftPersistence(window=120), series, 200, [30, 60])
        hold = walk_forward(Persistence(), series, 200, [30, 60])
        for horizon in (30, 60):
            drift_rmse = np.sqrt(np.mean((drift.forecasts[horizon] - drift.actuals[horizon]) ** 2))
            hold_rmse = np.sqrt(np.mean((hold.forecasts[horizon] - hold.actuals[horizon]) ** 2))
            self.assertLess(drift_rmse, 0.8 * hold_rmse)


class UpwardCrossingsTest(unittest.TestCase):
    def test_noise_at_the_limit_counts_once_with_a_hysteresis(self):
        series = np.array([900, 960, 1005, 990, 1010, 985, 1020, 940, 1001], dtype=float)
        self.assertEqual(upward_crossings(series, 1000.0), [2, 4, 6, 8])
        self.assertEqual(upward_crossings(series, 1000.0, hysteresis=50.0), [2, 8])

    def test_a_series_that_starts_above_the_limit_has_no_first_event(self):
        series = np.array([1100, 1050, 940, 1000], dtype=float)
        self.assertEqual(upward_crossings(series, 1000.0, hysteresis=50.0), [3])

    def test_gaps_are_skipped(self):
        series = np.array([900, np.nan, 1010, np.nan, 1020], dtype=float)
        self.assertEqual(upward_crossings(series, 1000.0), [2])

    def test_the_early_warning_score_uses_the_same_events(self):
        rise = np.concatenate([np.linspace(800, 1100, 61), np.full(40, 1100.0)])
        jitter = rise.copy()
        jitter[41:60:2] -= 30.0          # dips back under the limit while rising through it
        result = walk_forward(Persistence(), jitter, 5, [15])
        plain = early_warning_score(result, jitter, 1000.0, 15)
        held = early_warning_score(result, jitter, 1000.0, 15, hysteresis=50.0)
        self.assertGreater(plain.events, 1)
        self.assertEqual(held.events, 1)


class ConfirmationAndPeriodsTest(unittest.TestCase):
    def test_a_warning_counts_from_the_third_call_in_a_row(self):
        from aqm_forecast.evaluation import confirmed
        calls = np.array([1, 1, 0, 1, 1, 1, 1, 0, 1], dtype=bool)
        origins = np.arange(10, 19)
        np.testing.assert_array_equal(
            confirmed(calls, origins, 3),
            np.array([0, 0, 0, 0, 0, 1, 1, 0, 0], dtype=bool))
        np.testing.assert_array_equal(confirmed(calls, origins, 1), calls)

    def test_a_gap_between_origins_breaks_the_run(self):
        from aqm_forecast.evaluation import confirmed
        calls = np.ones(5, dtype=bool)
        origins = np.array([10, 11, 20, 21, 22])
        np.testing.assert_array_equal(
            confirmed(calls, origins, 3), np.array([0, 0, 0, 0, 1], dtype=bool))

    def test_errors_are_split_by_time_of_day(self):
        import pandas as pd
        from aqm_forecast.evaluation import period_errors
        times = pd.date_range("2026-11-19 22:00", periods=600, freq="1min")
        ramp = 500.0 + 1.0 * np.arange(600)
        result = walk_forward(Persistence(), ramp, 10, [30])
        table = period_errors(result, times, [("22:00", "02:00"), ("02:00", "08:00")])
        self.assertEqual(list(table["period"]), ["22:00-02:00", "02:00-08:00"])
        # Persistence on a ramp of 1 ppm per minute is 30 ppm low everywhere.
        np.testing.assert_allclose(table["bias"], -30.0)
        self.assertEqual(int(table["n"].sum()), len(result.origins))


if __name__ == "__main__":
    unittest.main()
