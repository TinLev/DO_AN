import unittest

import numpy as np
import pandas as pd

from aqm_forecast import noise_analysis


class FastNoiseTest(unittest.TestCase):
    def test_white_noise_is_recovered_and_plumes_are_left_out(self):
        rng = np.random.default_rng(2)
        values = 600.0 + rng.normal(0.0, 3.0, 20000)
        values[5000:5030] += 2000.0          # one breath plume
        raw = pd.Series(values, index=pd.date_range("2026-11-19", periods=20000, freq="1s"))
        result = noise_analysis.fast_noise(raw)
        self.assertAlmostEqual(result["white_noise_bound"], 3.0, delta=0.3)
        self.assertLess(result["plume_fraction"], 0.01)
        # Differences of independent noise are negatively correlated.
        self.assertAlmostEqual(result["step_lag1"], -0.5, delta=0.1)


class SlowFluctuationTest(unittest.TestCase):
    def test_a_random_walk_grows_with_the_square_root_of_time(self):
        rng = np.random.default_rng(5)
        walk = 800.0 + np.cumsum(rng.normal(0.0, 10.0, 6000))
        minutes = pd.Series(walk, index=pd.date_range("2026-11-19", periods=6000, freq="1min"))
        result = noise_analysis.slow_fluctuation(minutes)
        self.assertAlmostEqual(result["step_std"], 10.0, delta=0.5)
        for span in (5, 15, 30):
            self.assertAlmostEqual(result["change_std"][span], 10.0 * np.sqrt(span),
                                   delta=0.15 * 10.0 * np.sqrt(span))

    def test_white_noise_around_a_level_does_not_grow(self):
        rng = np.random.default_rng(6)
        level = 800.0 + rng.normal(0.0, 10.0, 6000)
        minutes = pd.Series(level, index=pd.date_range("2026-11-19", periods=6000, freq="1min"))
        result = noise_analysis.slow_fluctuation(minutes)
        self.assertAlmostEqual(result["residual_std"], 10.0, delta=1.0)
        self.assertAlmostEqual(result["change_std"][30], result["change_std"][1], delta=1.5)
        self.assertLess(abs(result["autocorrelation"][5]), 0.1)


if __name__ == "__main__":
    unittest.main()
