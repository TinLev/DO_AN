"""Run from cloud/forecast_service with cloud/common on PYTHONPATH:

    python -m unittest discover -s tests
"""

import os
import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from aqm_cloud.storage import Storage
from app import inference
from app.main import forecast_device, forward_alerts
from app.notifier import Notifier

NOW = datetime(2026, 11, 20, 23, 30, 20, tzinfo=timezone.utc)


class Models(unittest.TestCase):
    def test_trend_continues_a_straight_line(self):
        history = [500.0 + 10.0 * i for i in range(12)]
        path = inference.trend_forecast(history, 3)
        for step, value in enumerate(path, start=1):
            self.assertAlmostEqual(value, history[-1] + 10.0 * step, places=6)

    def test_trend_needs_enough_history(self):
        self.assertIsNone(inference.trend_forecast([1.0, 2.0, 3.0], 5))

    def test_ar_with_unit_lag_repeats_the_last_step(self):
        model = inference.ArModel(intercept=0.0, lags=[1.0])
        self.assertEqual(inference.ar_forecast([100.0, 104.0], 3, model), [108.0, 112.0, 116.0])

    def test_ar_with_zero_coefficients_is_persistence(self):
        model = inference.ArModel(intercept=0.0, lags=[0.0, 0.0])
        self.assertEqual(inference.ar_forecast([5.0, 6.0, 9.0], 2, model), [9.0, 9.0])

    def test_minute_series_marks_gaps_and_skips_the_running_minute(self):
        base = NOW.replace(second=0, microsecond=0)
        points = [(base - timedelta(minutes=3) + timedelta(seconds=5), 10.0),
                  (base - timedelta(minutes=3) + timedelta(seconds=35), 20.0),
                  (base - timedelta(minutes=1) + timedelta(seconds=5), 40.0),
                  (base + timedelta(seconds=5), 99.0)]
        self.assertEqual(inference.minute_series(points, NOW, 3), [15.0, None, 40.0])
        self.assertEqual(inference.recent_run([15.0, None, 40.0]), [40.0])

    def test_time_to_limit(self):
        self.assertEqual(inference.next_limit(950.0, [1000.0, 1500.0]), 1000.0)
        self.assertIsNone(inference.next_limit(2500.0, [1000.0, 1500.0]))
        self.assertEqual(inference.minutes_to_limit(950.0, [970.0, 990.0, 1010.0], 1000.0), 3)
        self.assertEqual(inference.minutes_to_limit(950.0, [960.0, 970.0], 1000.0), 0)
        self.assertEqual(inference.minutes_to_limit(1100.0, [1200.0], 1000.0), 0)


class Service(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        path = os.path.join(self.folder.name, "test.db").replace("\\", "/")
        self.storage = Storage(f"sqlite:///{path}")
        self.storage.migrate()
        self.notifier = Notifier(None, None)

    def tearDown(self):
        self.storage._conn.close()
        self.folder.cleanup()

    def fill(self, minutes, start_ppm, ppm_per_minute):
        """Live rows every 5 s for the given number of minutes before NOW."""
        first = NOW.replace(second=0, microsecond=0) - timedelta(minutes=minutes)
        for second in range(0, minutes * 60, 5):
            value = start_ppm + ppm_per_minute * second / 60.0
            self.storage.insert_telemetry({"device": "aqm-01", "agg": 0, "co2_f": value,
                                           "ts": first + timedelta(seconds=second)})

    def test_rising_co2_gives_a_forecast_and_one_warning(self):
        self.fill(minutes=20, start_ppm=700.0, ppm_per_minute=10.0)
        result = forecast_device(self.storage, "aqm-01", NOW, None, [1000.0, 1500.0], 30,
                                 self.notifier)
        self.assertEqual(result["model"], "trend")
        self.assertAlmostEqual(result["forecast"][15], result["current"] + 150.0, delta=1.0)
        self.assertEqual(result["limit"], 1000.0)
        self.assertTrue(0 < result["eta"] <= 30)
        # The warning for this limit has been sent; it is not repeated at once.
        self.assertFalse(self.notifier.due("aqm-01:warn:1000", NOW + timedelta(minutes=1)))
        self.assertTrue(self.notifier.due("aqm-01:warn:1000", NOW + timedelta(minutes=61)))

    def test_drift_method_matches_the_device_and_needs_35_minutes(self):
        # Same input and expected output as the firmware test
        # test_drift_matches_the_python_reference.
        history = [500, 512, 521, 533, 541, 552, 560, 571, 583, 590, 598, 610]
        path = inference.drift_forecast(history, 3, window=6, level_window=2, min_window=6,
                                        gain=0.5)
        self.assertAlmostEqual(path[0], 608.7917, places=3)
        self.assertAlmostEqual(path[2], 618.3750, places=3)
        self.assertIsNone(inference.drift_forecast([1.0] * 34, 3))
        self.assertIsNotNone(inference.drift_forecast([1.0] * 35, 3))

        self.fill(minutes=20, start_ppm=700.0, ppm_per_minute=10.0)
        self.assertIsNone(forecast_device(self.storage, "aqm-01", NOW, None, [1000.0], 30,
                                          self.notifier, "drift"))

    def test_drift_method_on_a_long_rise(self):
        self.fill(minutes=100, start_ppm=600.0, ppm_per_minute=2.0)
        result = forecast_device(self.storage, "aqm-01", NOW, None, [1000.0, 1500.0], 30,
                                 self.notifier, "drift")
        self.assertEqual(result["model"], "drift")
        # 2 ppm per minute shrunk by 0.7, over 30 minutes.
        self.assertAlmostEqual(result["forecast"][30], result["current"] - 4.0 + 42.0, delta=2.0)

    def test_a_warning_is_sent_only_after_consecutive_confirmations(self):
        self.fill(minutes=20, start_ppm=700.0, ppm_per_minute=10.0)
        runs = {}
        for call in range(2):
            result = forecast_device(self.storage, "aqm-01", NOW, None, [1000.0], 30,
                                     self.notifier, "trend", 3, runs)
            self.assertTrue(0 < result["eta"] <= 30)
            self.assertTrue(self.notifier.due("aqm-01:warn:1000", NOW), f"sent at call {call}")
        forecast_device(self.storage, "aqm-01", NOW, None, [1000.0], 30, self.notifier,
                        "trend", 3, runs)
        self.assertFalse(self.notifier.due("aqm-01:warn:1000", NOW + timedelta(minutes=1)))

    def test_steady_co2_gives_no_warning(self):
        self.fill(minutes=20, start_ppm=600.0, ppm_per_minute=0.0)
        result = forecast_device(self.storage, "aqm-01", NOW, None, [1000.0], 30, self.notifier)
        self.assertEqual(result["eta"], 0)
        self.assertTrue(self.notifier.due("aqm-01:warn:1000", NOW))

    def test_too_little_data_gives_no_forecast(self):
        self.fill(minutes=4, start_ppm=600.0, ppm_per_minute=5.0)
        self.assertIsNone(forecast_device(self.storage, "aqm-01", NOW, None, [1000.0], 30,
                                          self.notifier))

    def test_only_rising_alerts_are_forwarded(self):
        before = NOW - timedelta(minutes=10)
        self.storage.insert_event({"device": "aqm-01", "ts": NOW - timedelta(minutes=5),
                                   "quantity": "co2", "from_level": "normal",
                                   "to_level": "notice", "value": 1003.0})
        self.storage.insert_event({"device": "aqm-01", "ts": NOW - timedelta(minutes=2),
                                   "quantity": "co2", "from_level": "notice",
                                   "to_level": "normal", "value": 940.0})
        newest = forward_alerts(self.storage, "aqm-01", before, NOW, self.notifier)
        self.assertEqual(newest, NOW - timedelta(minutes=2))
        self.assertFalse(self.notifier.due("aqm-01:alert:co2:notice", NOW))
        self.assertTrue(self.notifier.due("aqm-01:alert:co2:normal", NOW))

    def test_voc_alerts_are_forwarded_separately_from_co2(self):
        before = NOW - timedelta(minutes=10)
        self.storage.insert_event({"device": "aqm-01", "ts": NOW - timedelta(minutes=5),
                                   "quantity": "voc", "from_level": "normal",
                                   "to_level": "notice", "value": 512.0})
        forward_alerts(self.storage, "aqm-01", before, NOW, self.notifier)
        self.assertFalse(self.notifier.due("aqm-01:alert:voc:notice", NOW))
        # A CO2 alert of the same level is still due: the two do not share a key.
        self.assertTrue(self.notifier.due("aqm-01:alert:co2:notice", NOW))


if __name__ == "__main__":
    unittest.main()
