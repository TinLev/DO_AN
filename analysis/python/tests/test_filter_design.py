import unittest

import numpy as np

from aqm_forecast import filter_design


class FirLowpassTest(unittest.TestCase):
    def test_unit_dc_gain(self):
        taps = filter_design.fir_lowpass(21, 0.02, 1.0)
        self.assertAlmostEqual(taps.sum(), 1.0, places=12)

    def test_symmetric(self):
        taps = filter_design.fir_lowpass(21, 0.02, 1.0)
        np.testing.assert_allclose(taps, taps[::-1], atol=1e-12)


class KalmanGainTest(unittest.TestCase):
    def test_matches_the_closed_form(self):
        # q=4, r=225 -> p=(4+sqrt(16+3600))/2, K=p/(p+r).
        gain = filter_design.kalman_steady_gain(4.0, 225.0)
        self.assertAlmostEqual(gain, 0.1247, places=3)

    def test_gain_rises_with_process_variance(self):
        self.assertLess(filter_design.kalman_steady_gain(1.0, 225.0),
                        filter_design.kalman_steady_gain(16.0, 225.0))


class LfilterTest(unittest.TestCase):
    def test_moving_average_step_reaches_unity(self):
        b = np.ones(5) / 5.0
        step = filter_design.lfilter(b, [1.0], np.ones(10))
        self.assertAlmostEqual(step[-1], 1.0, places=12)
        self.assertAlmostEqual(step[0], 0.2, places=12)

    def test_ema_matches_its_recursion(self):
        alpha = 0.3
        x = np.array([1.0, 2.0, 3.0])
        y = filter_design.lfilter([alpha], [1.0, -(1.0 - alpha)], x)
        self.assertAlmostEqual(y[0], 0.3, places=12)
        self.assertAlmostEqual(y[1], 0.3 * 2 + 0.7 * 0.3, places=12)


class FreqResponseTest(unittest.TestCase):
    def test_dc_gain_is_one_for_every_candidate(self):
        for filt in filter_design.candidate_filters():
            h0 = filter_design.freq_response(filt.b, filt.a, np.array([0.0]), 1.0)
            self.assertAlmostEqual(abs(h0[0]), 1.0, places=9)

    def test_cutoff_is_below_nyquist(self):
        for filt in filter_design.candidate_filters():
            metrics = filter_design.filter_metrics(filt.b, filt.a, 1.0)
            self.assertTrue(0.0 < metrics["cutoff_hz"] < 0.5)


if __name__ == "__main__":
    unittest.main()
