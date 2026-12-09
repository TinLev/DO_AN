import unittest

import numpy as np
import pandas as pd

from aqm_forecast import compare_nights


class ElapsedFromReferenceTest(unittest.TestCase):
    def test_window_is_measured_in_hours_from_the_reference(self):
        index = pd.date_range("2026-11-20 22:00", periods=600, freq="1min")
        minutes = pd.Series(np.arange(600, dtype=float), index=index)
        reference = pd.Timestamp("2026-11-20 23:00")
        curve = compare_nights.elapsed_from_reference(minutes, reference, hours=2.0)
        # 23:00 is minute 60 of the series; the window spans two hours.
        self.assertAlmostEqual(curve.index[0], 0.0)
        self.assertAlmostEqual(curve.index[-1], 2.0)
        self.assertEqual(curve.iloc[0], 60.0)

    def test_values_before_the_reference_are_excluded(self):
        index = pd.date_range("2026-11-20 22:30", periods=120, freq="1min")
        minutes = pd.Series(np.ones(120), index=index)
        curve = compare_nights.elapsed_from_reference(
            minutes, pd.Timestamp("2026-11-20 23:00"), hours=1.0)
        self.assertTrue((curve.index >= 0).all())


class DropRangesTest(unittest.TestCase):
    def test_samples_inside_a_range_are_removed(self):
        index = pd.date_range("2026-11-20 22:50", periods=40, freq="1min")
        series = pd.Series(np.arange(40, dtype=float), index=index)
        kept = compare_nights.drop_ranges(
            series, [("2026-11-20 22:55", "2026-11-20 23:25")])
        self.assertTrue(((kept.index < pd.Timestamp("2026-11-20 22:55")) |
                         (kept.index > pd.Timestamp("2026-11-20 23:25"))).all())
        self.assertLess(len(kept), len(series))

    def test_no_ranges_keeps_everything(self):
        index = pd.date_range("2026-11-20 23:00", periods=10, freq="1min")
        series = pd.Series(np.ones(10), index=index)
        kept = compare_nights.drop_ranges(series, [])
        self.assertEqual(len(kept), len(series))


class SlopeTest(unittest.TestCase):
    def test_slope_of_a_steady_rise(self):
        curve = pd.Series([800.0, 900.0, 1000.0], index=[0.0, 1.0, 2.0])
        self.assertAlmostEqual(compare_nights.slope_ppm_per_hour(curve), 100.0)

    def test_slope_sign_follows_the_trend(self):
        falling = pd.Series([1000.0, 900.0], index=[0.0, 2.0])
        self.assertLess(compare_nights.slope_ppm_per_hour(falling), 0.0)

    def test_a_single_point_has_no_slope(self):
        self.assertTrue(np.isnan(compare_nights.slope_ppm_per_hour(
            pd.Series([800.0], index=[0.0]))))


if __name__ == "__main__":
    unittest.main()
