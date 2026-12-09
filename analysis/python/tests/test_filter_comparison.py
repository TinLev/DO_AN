import unittest

import numpy as np

from aqm_forecast import filter_comparison


class SyntheticSignalTest(unittest.TestCase):
    def test_truth_rises_then_steps(self):
        truth, measured, impulse_at = filter_comparison.synthetic_signal(seed=1)
        self.assertEqual(truth.size, 3600)
        # Monotonic rise before the step.
        self.assertTrue(np.all(np.diff(truth[:2400]) >= 0))
        # The 150 ppm step shows up across t=2400.
        self.assertAlmostEqual(truth[2400] - truth[2399], 150.0, delta=1.0)
        # Impulses make the measurement spike well above the truth there.
        self.assertGreater(measured[impulse_at[0]] - truth[impulse_at[0]], 100.0)


class TrailingMedianTest(unittest.TestCase):
    def test_removes_an_isolated_impulse(self):
        x = np.array([800.0, 800.0, 2000.0, 800.0, 800.0])
        out = filter_comparison.trailing_median(x)
        self.assertLess(out[2], 1000.0)  # the spike is rejected


class FilterBankTest(unittest.TestCase):
    def test_has_the_eight_candidates(self):
        bank = filter_comparison.filter_bank()
        self.assertEqual(len(bank), 8)
        self.assertIn("Giới hạn tốc độ + Kalman", bank)

    def test_no_filter_is_identity(self):
        bank = filter_comparison.filter_bank()
        x = np.array([1.0, 2.0, 3.0])
        np.testing.assert_allclose(bank["Không lọc"](x), x)


class MetricsTest(unittest.TestCase):
    def test_lag_detection_finds_a_known_shift(self):
        base = np.sin(np.linspace(0, 20, 500))
        reference = base
        shift = 7
        y = np.empty_like(base)
        y[:shift] = base[0]
        y[shift:] = base[:-shift]  # output lags the reference by `shift`
        valid = slice(60, 440)
        m = filter_comparison.part_b_metrics(base, y, reference, valid)
        self.assertAlmostEqual(m["lag_s"], float(shift), delta=1.0)

    def test_no_filter_steps_immediately(self):
        truth, measured, impulse_at = filter_comparison.synthetic_signal(seed=2)
        m = filter_comparison.part_a_metrics(truth, measured, impulse_at)
        self.assertLessEqual(m["step90_s"], 2.0)


if __name__ == "__main__":
    unittest.main()
