"""Run from analysis/python:

    .venv\\Scripts\\python.exe -m unittest discover -s tests
"""

import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from aqm_forecast.dataset import (device_forecasts, fill_short_gaps, read_serial_log,
                                  to_regular)
from aqm_forecast.evaluation import early_warning_score, skill_table, walk_forward
from aqm_forecast.models import AutoRegressive, LinearTrend, Persistence

HEADER = ("uptime_ms,co2_raw,co2_filt,pm25_raw,pm25_filt,"
          "temp_c,rh_pct,press_hpa,occupied,co2_level")


def write_log(folder: str, name: str, lines: list[str]) -> Path:
    path = Path(folder) / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


class ReadingLogs(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.folder.cleanup()

    def test_plain_log_uses_file_name_and_uptime(self):
        path = write_log(self.folder.name, "device-monitor-261117-220000.log", [
            "# sensor stcc4 ok", HEADER,
            "5000,600,600.0,nan,nan,27.00,60.0,nan,0,normal",
            "6000,610,601.0,nan,nan,27.10,60.1,nan,1,normal",
        ])
        log = read_serial_log(path)
        self.assertEqual(list(log.samples.index.strftime("%Y-%m-%d %H:%M:%S")),
                         ["2026-11-17 22:00:00", "2026-11-17 22:00:01"])
        self.assertTrue(np.isnan(log.samples["pm25_raw"].iloc[0]))
        self.assertEqual(log.samples["occupied"].tolist(), [0, 1])
        self.assertEqual(log.events["text"].tolist(), ["sensor stcc4 ok"])

    def test_time_prefix_midnight_and_reboot(self):
        path = write_log(self.folder.name, "device-monitor-261117-235958.log", [
            f"23:59:58.300 > {HEADER}",
            "23:59:59.500 > 2500,390,390.0,nan,nan,31.65,65.1,nan,0,normal",
            "00:00:00.500 > 3500,392,390.4,nan,nan,31.66,65.1,nan,0,normal",
            "00:00:05.000 > 1500,400,400.0,nan,nan,31.60,65.0,nan,0,normal",
            "this is not a data row",
        ])
        samples = read_serial_log(path).samples
        self.assertEqual(str(samples.index[1]), "2026-11-18 00:00:00.500000")
        self.assertEqual(samples["boot"].tolist(), [0, 0, 1])

    def test_control_columns_are_read_from_the_header(self):
        path = write_log(self.folder.name, "device-monitor-261120-220000.log", [
            HEADER + ",fan_pct,purifier,hum_relay",
            "1000,990,985.0,nan,nan,27.10,61.0,nan,0,normal,0,0,0",
            "2000,1012,1001.0,nan,nan,27.10,61.0,nan,0,notice,35,1,0",
        ])
        samples = read_serial_log(path).samples
        self.assertEqual(samples["fan_pct"].tolist(), [0.0, 35.0])
        self.assertEqual(samples["co2_level"].tolist(), ["normal", "notice"])

    def test_regular_grid_leaves_thin_minutes_empty(self):
        index = pd.date_range("2026-11-17 22:00:00", periods=70, freq="1s")
        frame = pd.DataFrame({"co2_raw": 600.0, "co2_filt": 600.0, "occupied": 1}, index=index)
        for column in ("pm25_raw", "pm25_filt", "temp_c", "rh_pct", "press_hpa"):
            frame[column] = np.nan
        frame["boot"] = 0
        frame["uptime_ms"] = np.arange(70) * 1000.0
        frame["co2_level"] = "normal"
        minute = to_regular(frame, "1min")
        self.assertEqual(minute["n"].tolist(), [60, 10])
        self.assertEqual(minute["co2_raw"].iloc[0], 600.0)
        self.assertTrue(np.isnan(minute["co2_raw"].iloc[1]))

    def test_only_short_gaps_are_filled(self):
        index = pd.date_range("2026-11-17", periods=12, freq="1min")
        series = pd.Series([1, 2, np.nan, 4, 5, np.nan, np.nan, np.nan, np.nan, 10, 11, 12],
                           index=index, dtype=float)
        filled = fill_short_gaps(series, max_gap=2)
        self.assertEqual(filled.iloc[2], 3.0)
        self.assertTrue(filled.iloc[5:9].isna().all())

    def test_device_forecast_lines(self):
        events = pd.DataFrame({
            "time": pd.to_datetime(["2026-11-18 23:10", "2026-11-18 23:11"]),
            "text": ["forecast co2 now=950 p15=1012 p30=1090 limit=1000 eta_min=12",
                     "alert co2 normal -> notice at 1001 ppm"],
        })
        forecasts = device_forecasts(events)
        self.assertEqual(len(forecasts), 1)
        self.assertEqual(forecasts["p15"].iloc[0], 1012.0)
        self.assertEqual(forecasts["eta_min"].iloc[0], 12)


class Models(unittest.TestCase):
    def test_persistence_and_trend(self):
        ramp = 500.0 + 4.0 * np.arange(40)
        self.assertTrue(np.all(Persistence().predict(ramp, 3) == ramp[-1]))
        np.testing.assert_allclose(LinearTrend(10).predict(ramp, 3),
                                   ramp[-1] + 4.0 * np.arange(1, 4))

    def test_ar_recovers_known_coefficients(self):
        rng = np.random.default_rng(0)
        differences = np.zeros(4000)
        for t in range(2, len(differences)):
            differences[t] = (0.5 * differences[t - 1] - 0.2 * differences[t - 2]
                              + rng.normal(0.0, 1.0))
        series = 800.0 + np.cumsum(differences)
        model = AutoRegressive(order=2).fit(series)
        np.testing.assert_allclose(model.coefficients, [0.5, -0.2], atol=0.05)
        self.assertAlmostEqual(model.intercept, 0.0, delta=0.05)

    def test_ar_on_a_ramp_continues_it(self):
        ramp = 500.0 + 3.0 * np.arange(200)
        model = AutoRegressive(order=3).fit(ramp)
        np.testing.assert_allclose(model.predict(ramp, 5), ramp[-1] + 3.0 * np.arange(1, 6),
                                   atol=0.05)

    def test_ar_refuses_too_little_data(self):
        with self.assertRaises(ValueError):
            AutoRegressive(order=5).fit(np.arange(6.0))


class Evaluation(unittest.TestCase):
    def test_walk_forward_scores_exactly_on_a_ramp(self):
        ramp = 500.0 + 2.0 * np.arange(300)
        horizons = [5, 15]
        persistence = walk_forward(Persistence(), ramp, 150, horizons)
        trend = walk_forward(LinearTrend(10), ramp, 150, horizons)
        table = skill_table([persistence, trend])

        baseline = table[table["model"] == "persistence"].set_index("horizon")
        self.assertAlmostEqual(baseline.loc[5, "mae"], 10.0)
        self.assertAlmostEqual(baseline.loc[15, "rmse"], 30.0)
        better = table[table["model"] == "trend(10)"]
        self.assertTrue((better["rmse"] < 1e-6).all())
        self.assertTrue((better["skill"] > 0.999).all())

    def test_origins_touching_a_gap_are_skipped(self):
        ramp = 500.0 + 2.0 * np.arange(300)
        ramp[200] = np.nan
        result = walk_forward(LinearTrend(10), ramp, 150, [5])
        self.assertNotIn(195, result.origins)     # target at 200 is missing
        self.assertNotIn(205, result.origins)     # history window contains 200
        self.assertIn(211, result.origins)

    def test_early_warning_counts(self):
        # Rises through 1000 at index 250 (2 ppm per step from 500).
        series = np.minimum(500.0 + 2.0 * np.arange(400), 1200.0)
        crossing = 250
        trend = walk_forward(LinearTrend(10), series, 100, [15])
        score = early_warning_score(trend, series, 1000.0, 15)
        self.assertEqual((score.events, score.detected, score.missed, score.false_alarms),
                         (1, 1, 0, 0))
        self.assertEqual(score.mean_lead_steps, 15.0)

        persistence = walk_forward(Persistence(), series, 100, [15])
        blind = early_warning_score(persistence, series, 1000.0, 15)
        self.assertEqual((blind.events, blind.detected, blind.missed), (1, 0, 1))
        self.assertEqual(series[crossing], 1000.0)


if __name__ == "__main__":
    unittest.main()
