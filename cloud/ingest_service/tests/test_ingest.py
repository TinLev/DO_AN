"""Run from cloud/ingest_service with cloud/common on PYTHONPATH:

    python -m unittest discover -s tests
"""

import json
import os
import tempfile
import unittest
from datetime import datetime, timezone

from aqm_cloud.storage import Storage
from app import messages
from app.handler import handle

TS = 1794900000
LIVE = {"ts": TS, "co2": 612, "co2_f": 608.4, "co2_p15": 655, "co2_p30": None,
        "pm25": None, "tvoc": 231, "tvoc_f": 229, "temp": 27.35, "rh": 61.2, "occ": 0,
        "level": "normal", "voc_level": "normal"}
BACKLOG = {"ts": TS + 60, "agg": 1, "n": 60, "co2_f": 640.2, "co2_min": 612, "co2_max": 671,
           "temp": 27.31, "rh": 61.4, "occ": 0.0}


class MessageParsing(unittest.TestCase):
    def test_topic(self):
        self.assertEqual(messages.parse_topic("aqm/aqm-01/telemetry"), ("aqm-01", "telemetry"))
        self.assertIsNone(messages.parse_topic("other/aqm-01/telemetry"))
        self.assertIsNone(messages.parse_topic("aqm/aqm-01"))

    def test_live_row(self):
        row = messages.telemetry_row("aqm-01", LIVE)
        self.assertEqual(row["ts"], datetime.fromtimestamp(TS, tz=timezone.utc))
        self.assertEqual(row["agg"], 0)
        self.assertEqual(row["co2"], 612.0)
        self.assertIsNone(row["co2_p30"])
        self.assertIsNone(row["pm25"])
        self.assertEqual(row["level"], "normal")
        self.assertEqual(row["tvoc"], 231.0)
        self.assertEqual(row["tvoc_f"], 229.0)
        self.assertEqual(row["voc_level"], "normal")

    def test_message_from_a_device_without_voc_sensor(self):
        row = messages.telemetry_row("aqm-01", {"ts": TS, "co2": 612})
        self.assertIsNone(row["tvoc"])
        self.assertIsNone(row["voc_level"])

    def test_rejects_missing_or_absurd_time(self):
        self.assertIsNone(messages.telemetry_row("d", {"up": 120, "co2": 500}))
        self.assertIsNone(messages.telemetry_row("d", {"ts": 12, "co2": 500}))
        self.assertIsNone(messages.telemetry_row("d", {"ts": "soon", "co2": 500}))

    def test_non_numeric_values_become_null(self):
        row = messages.telemetry_row("d", {"ts": TS, "co2": "high", "temp": True})
        self.assertIsNone(row["co2"])
        self.assertIsNone(row["temp"])


class Handling(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        path = os.path.join(self.folder.name, "test.db").replace("\\", "/")
        self.storage = Storage(f"sqlite:///{path}")
        self.storage.migrate()

    def tearDown(self):
        self.storage._conn.close()
        self.folder.cleanup()

    def send(self, kind, data):
        payload = data if isinstance(data, bytes) else json.dumps(data).encode()
        return handle(self.storage, f"aqm/aqm-01/{kind}", payload)

    def test_store_then_duplicate(self):
        self.assertEqual(self.send("telemetry", LIVE), "stored")
        self.assertEqual(self.send("telemetry", LIVE), "duplicate")

    def test_live_and_aggregate_for_the_same_time_are_both_kept(self):
        same_time = dict(BACKLOG, ts=TS)
        self.assertEqual(self.send("telemetry", LIVE), "stored")
        self.assertEqual(self.send("backlog", same_time), "stored")

    def test_backlog_resend_after_power_loss_is_harmless(self):
        self.assertEqual(self.send("backlog", BACKLOG), "stored")
        self.assertEqual(self.send("backlog", BACKLOG), "duplicate")

    def test_backlog_without_wall_clock_goes_to_untimed(self):
        record = {"up": 3600, "boot": 7, "agg": 1, "n": 60, "co2": 700.0}
        self.assertEqual(self.send("backlog", record), "untimed")
        self.assertEqual(self.send("backlog", record), "duplicate")

    def test_event_and_status(self):
        event = {"ts": TS, "quantity": "co2", "from": "normal", "to": "notice", "value": 1003.2}
        self.assertEqual(self.send("event", event), "stored")
        self.assertEqual(self.send("event", event), "duplicate")
        self.assertEqual(self.send("status", b"online"), "status")
        self.assertEqual(self.send("status", b"rebooting"), "ignored")

    def test_garbage_is_ignored(self):
        self.assertEqual(self.send("telemetry", b"\xff\xfe not json"), "ignored")
        self.assertEqual(self.send("telemetry", b"[1, 2, 3]"), "ignored")
        self.assertEqual(self.send("unknown", LIVE), "ignored")

    def test_stored_values_can_be_read_back(self):
        self.send("telemetry", LIVE)
        points = self.storage.live_co2_since(
            "aqm-01", datetime.fromtimestamp(TS - 10, tz=timezone.utc))
        self.assertEqual(len(points), 1)
        self.assertAlmostEqual(points[0][1], 608.4, places=3)
        self.assertEqual(points[0][0], datetime.fromtimestamp(TS, tz=timezone.utc))


if __name__ == "__main__":
    unittest.main()
