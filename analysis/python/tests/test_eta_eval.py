import unittest

import numpy as np

from aqm_forecast import eta_eval


class AlertLevelsTest(unittest.TestCase):
    def test_levels_rise_at_the_limit_and_fall_below_the_hysteresis(self):
        values = np.array([900, 1000, 950, 901, 899, 1600, 1450, 1399, 850], dtype=float)
        np.testing.assert_array_equal(eta_eval.alert_levels(values), [0, 1, 1, 1, 0, 2, 2, 1, 0])


class EstimateTest(unittest.TestCase):
    def test_a_steady_rise_is_timed_with_the_device_gain(self):
        values = 600.0 + 2.0 * np.arange(400)          # reaches 1000 at minute 200
        levels = eta_eval.alert_levels(values)
        eta, target = eta_eval.estimates(values, levels)
        actual = eta_eval.actual_times(levels, target)
        t = 150                                         # value 900, level mean 896
        self.assertEqual(target[t], 0)
        self.assertEqual(actual[t], 50)
        # Slope 2 ppm per minute shrunk by 0.7: (1000 - 896) / 1.4 = 74.3 minutes.
        self.assertEqual(eta[t], 75)

    def test_nothing_is_shown_for_a_falling_or_distant_level(self):
        falling = 900.0 - 1.0 * np.arange(300)
        eta, _ = eta_eval.estimates(falling, eta_eval.alert_levels(falling))
        self.assertTrue(np.isnan(eta).all())
        slow = 500.0 + 0.1 * np.arange(300)             # 1000 ppm is days away
        eta, _ = eta_eval.estimates(slow, eta_eval.alert_levels(slow))
        self.assertTrue(np.isnan(eta).all())

    def test_the_target_is_the_limit_above_the_active_level(self):
        # At the notice level and back under 1000: the next limit is 1500.
        values = np.concatenate([np.full(60, 1020.0), np.full(60, 950.0)])
        levels = eta_eval.alert_levels(values)
        _, target = eta_eval.estimates(values, levels)
        self.assertEqual(levels[-1], 1)
        self.assertEqual(target[-1], 1)

    def test_score_counts_hits_false_and_missed(self):
        eta = np.array([50.0, np.nan, 40.0, np.nan])
        actual = np.array([100.0, 30.0, np.nan, np.nan])
        result = eta_eval.score(eta, actual, np.ones(4, dtype=bool))
        self.assertEqual((result["hit"], result["false"], result["missed"]), (1, 1, 1))
        self.assertAlmostEqual(result["median_ratio"], 0.5)


if __name__ == "__main__":
    unittest.main()
