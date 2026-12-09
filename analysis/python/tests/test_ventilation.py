import unittest

import numpy as np
import pandas as pd

from aqm_forecast import ventilation


def transient(rate_per_hour, start_ppm, end_ppm, minutes, noise_ppm=0.0, seed=1):
    index = pd.date_range("2026-11-19 16:00", periods=minutes, freq="1min")
    hours = np.arange(minutes) / 60.0
    values = end_ppm + (start_ppm - end_ppm) * np.exp(-rate_per_hour * hours)
    values = values + np.random.default_rng(seed).normal(0.0, noise_ppm, minutes)
    return pd.Series(values, index=index)


class VentilationFitTest(unittest.TestCase):
    def test_recovers_a_noise_free_decay(self):
        series = transient(4.5, 1680.0, 1200.0, 45)
        fit = ventilation.fit_window(series, series.index[0], series.index[-1])
        self.assertAlmostEqual(fit.rate_per_hour, 4.5, delta=0.02)
        self.assertAlmostEqual(fit.end_ppm, 1200.0, delta=1.0)
        self.assertAlmostEqual(fit.start_ppm, 1680.0, delta=1.0)
        self.assertAlmostEqual(fit.time_constant_min, 60.0 / 4.5, delta=0.1)

    def test_recovers_a_noisy_decay_within_a_tenth(self):
        series = transient(4.5, 1680.0, 1200.0, 60, noise_ppm=10.0)
        fit = ventilation.fit_window(series, series.index[0], series.index[-1])
        self.assertAlmostEqual(fit.rate_per_hour, 4.5, delta=0.45)
        self.assertAlmostEqual(fit.end_ppm, 1200.0, delta=15.0)
        self.assertLess(fit.rmse_ppm, 15.0)

    def test_recovers_a_rise_towards_a_higher_level(self):
        series = transient(0.6, 500.0, 1500.0, 240)
        fit = ventilation.fit_window(series, series.index[0], series.index[-1])
        self.assertAlmostEqual(fit.rate_per_hour, 0.6, delta=0.02)
        self.assertAlmostEqual(fit.end_ppm, 1500.0, delta=5.0)

    def test_a_window_with_too_few_values_is_refused(self):
        series = transient(4.5, 1680.0, 1200.0, 5)
        with self.assertRaises(ValueError):
            ventilation.fit_window(series, series.index[0], series.index[-1])

    def test_window_variants_include_the_chosen_window(self):
        start, end = pd.Timestamp("2026-11-19 16:00"), pd.Timestamp("2026-11-19 16:40")
        variants = ventilation.window_variants(start, end)
        self.assertIn((start, end), variants)
        self.assertEqual(len(variants), 9)


if __name__ == "__main__":
    unittest.main()
