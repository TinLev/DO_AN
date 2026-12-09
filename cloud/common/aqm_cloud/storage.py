"""Database access shared by the cloud services.

PostgreSQL in deployment; SQLite for tests and for running a service on a
laptop without Docker. Both are driven with the same SQL: the statements
below stick to what the two engines have in common.
"""

from __future__ import annotations

import sqlite3
import threading
from datetime import datetime, timezone

TELEMETRY_COLUMNS = [
    "device", "ts", "agg", "n",
    "co2", "co2_f", "co2_min", "co2_max", "co2_p15", "co2_p30",
    "pm1", "pm25", "pm25_f", "pm25_min", "pm25_max", "pm10",
    "tvoc", "tvoc_f",
    "temp", "rh", "press", "occ", "level", "voc_level",
]

_SCHEMA = """
CREATE TABLE IF NOT EXISTS telemetry (
    device   TEXT NOT NULL,
    ts       {ts} NOT NULL,
    agg      SMALLINT NOT NULL DEFAULT 0,
    n        SMALLINT,
    co2      REAL, co2_f REAL, co2_min REAL, co2_max REAL, co2_p15 REAL, co2_p30 REAL,
    pm1      REAL, pm25 REAL, pm25_f REAL, pm25_min REAL, pm25_max REAL, pm10 REAL,
    tvoc     REAL, tvoc_f REAL,
    temp     REAL, rh REAL, press REAL, occ REAL,
    level    TEXT,
    voc_level TEXT,
    PRIMARY KEY (device, ts, agg)
);
CREATE TABLE IF NOT EXISTS untimed (
    device   TEXT NOT NULL,
    boot     INTEGER NOT NULL,
    up       INTEGER NOT NULL,
    received {ts} NOT NULL,
    payload  TEXT NOT NULL,
    PRIMARY KEY (device, boot, up)
);
CREATE TABLE IF NOT EXISTS events (
    device     TEXT NOT NULL,
    ts         {ts} NOT NULL,
    quantity   TEXT NOT NULL,
    from_level TEXT,
    to_level   TEXT,
    value      REAL,
    PRIMARY KEY (device, ts, quantity)
);
CREATE TABLE IF NOT EXISTS device_status (
    device   TEXT PRIMARY KEY,
    state    TEXT NOT NULL,
    changed  {ts} NOT NULL
);
CREATE TABLE IF NOT EXISTS forecasts (
    device      TEXT NOT NULL,
    made_at     {ts} NOT NULL,
    horizon_min SMALLINT NOT NULL,
    co2         REAL NOT NULL,
    model       TEXT NOT NULL,
    PRIMARY KEY (device, made_at, horizon_min, model)
);
"""


class Storage:
    """One connection, serialised with a lock; reconnects once on failure."""

    def __init__(self, url: str) -> None:
        self._url = url
        self._sqlite = url.startswith("sqlite:///")
        self._mark = "?" if self._sqlite else "%s"
        self._lock = threading.Lock()
        self._conn = None
        self._connect()

    def _connect(self) -> None:
        if self._sqlite:
            self._conn = sqlite3.connect(self._url[len("sqlite:///"):], check_same_thread=False,
                                         isolation_level=None)
        else:
            import psycopg  # imported lazily so that tests need no PostgreSQL driver

            self._conn = psycopg.connect(self._url, autocommit=True)

    def _time(self, value: datetime):
        # SQLite has no timestamp type: store ISO 8601 text in UTC, which sorts correctly.
        if self._sqlite:
            return value.astimezone(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")
        return value

    def _execute(self, sql: str, params: tuple = ()):
        sql = sql.replace("?", self._mark)
        with self._lock:
            try:
                return self._run(sql, params)
            except Exception:
                if self._sqlite:
                    raise
                self._connect()
                return self._run(sql, params)

    def _run(self, sql: str, params: tuple):
        cursor = self._conn.cursor()
        cursor.execute(sql, params)
        rows = cursor.fetchall() if cursor.description else []
        count = cursor.rowcount
        cursor.close()
        return rows, count

    def migrate(self) -> None:
        schema = _SCHEMA.format(ts="TEXT" if self._sqlite else "TIMESTAMPTZ")
        for statement in schema.split(";"):
            if statement.strip():
                self._execute(statement)

    # --- writes ---------------------------------------------------------

    def insert_telemetry(self, row: dict) -> bool:
        """Returns False if the row was already stored (a re-sent record)."""
        values = [row.get(column) for column in TELEMETRY_COLUMNS]
        values[1] = self._time(row["ts"])
        marks = ", ".join("?" for _ in TELEMETRY_COLUMNS)
        _, count = self._execute(
            f"INSERT INTO telemetry ({', '.join(TELEMETRY_COLUMNS)}) VALUES ({marks}) "
            "ON CONFLICT DO NOTHING", tuple(values))
        return count > 0

    def insert_untimed(self, device: str, boot: int, up: int, received: datetime,
                       payload: str) -> bool:
        _, count = self._execute(
            "INSERT INTO untimed (device, boot, up, received, payload) VALUES (?, ?, ?, ?, ?) "
            "ON CONFLICT DO NOTHING", (device, boot, up, self._time(received), payload))
        return count > 0

    def insert_event(self, row: dict) -> bool:
        _, count = self._execute(
            "INSERT INTO events (device, ts, quantity, from_level, to_level, value) "
            "VALUES (?, ?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
            (row["device"], self._time(row["ts"]), row["quantity"], row.get("from_level"),
             row.get("to_level"), row.get("value")))
        return count > 0

    def set_status(self, device: str, state: str, changed: datetime) -> None:
        self._execute(
            "INSERT INTO device_status (device, state, changed) VALUES (?, ?, ?) "
            "ON CONFLICT (device) DO UPDATE SET state = excluded.state, changed = excluded.changed",
            (device, state, self._time(changed)))

    def insert_forecast(self, device: str, made_at: datetime, horizon_min: int, co2: float,
                        model: str) -> None:
        self._execute(
            "INSERT INTO forecasts (device, made_at, horizon_min, co2, model) "
            "VALUES (?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
            (device, self._time(made_at), horizon_min, co2, model))

    # --- reads ----------------------------------------------------------

    def devices(self) -> list[str]:
        rows, _ = self._execute("SELECT DISTINCT device FROM telemetry ORDER BY device")
        return [row[0] for row in rows]

    def _from_db_time(self, value) -> datetime:
        if isinstance(value, str):
            return datetime.strptime(value, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
        return value

    def events_after(self, device: str, after: datetime) -> list[dict]:
        rows, _ = self._execute(
            "SELECT ts, quantity, from_level, to_level, value FROM events "
            "WHERE device = ? AND ts > ? ORDER BY ts", (device, self._time(after)))
        return [{"ts": self._from_db_time(ts), "quantity": quantity, "from_level": from_level,
                 "to_level": to_level, "value": value}
                for ts, quantity, from_level, to_level, value in rows]

    def live_co2_since(self, device: str, since: datetime) -> list[tuple[datetime, float]]:
        """Filtered CO2 of the live (non-aggregated) rows, oldest first."""
        rows, _ = self._execute(
            "SELECT ts, co2_f FROM telemetry "
            "WHERE device = ? AND agg = 0 AND ts >= ? AND co2_f IS NOT NULL ORDER BY ts",
            (device, self._time(since)))
        return [(self._from_db_time(ts), float(value)) for ts, value in rows]
