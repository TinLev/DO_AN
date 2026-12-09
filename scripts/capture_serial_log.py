"""Record the device's serial output to a file, unattended.

    python scripts/capture_serial_log.py              (port is found automatically)
    python scripts/capture_serial_log.py --port COM3

Meant for overnight runs:
  - every line is stamped with the computer's clock (HH:MM:SS.mmm > ...),
    the format read by aqm_forecast.dataset.read_serial_log;
  - if the cable is unplugged or the port disappears, it waits and resumes
    in the same file;
  - the computer is kept awake while it runs (closing the lid may still
    put it to sleep, depending on the power settings);
  - the device is not reset when the port is opened.

Stop with Ctrl+C. Files go to data/raw/device-monitor-YYMMDD-HHMMSS.log.
"""

from __future__ import annotations

import argparse
import ctypes
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import serial
from serial.tools import list_ports

REPO_ROOT = Path(__file__).resolve().parents[1]
USB_SERIAL_HINTS = ("CH343", "CH340", "CH910", "CP210", "USB-SERIAL", "USB SERIAL", "UART")
RETRY_SECONDS = 2.0
SYNC_SECONDS = 30.0
STATUS_SECONDS = 60.0

ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001


def keep_awake(enable: bool) -> None:
    if os.name != "nt":
        return
    flags = ES_CONTINUOUS | (ES_SYSTEM_REQUIRED if enable else 0)
    ctypes.windll.kernel32.SetThreadExecutionState(flags)


def find_port() -> str | None:
    ports = list(list_ports.comports())
    for port in ports:
        text = f"{port.description} {port.manufacturer or ''}".upper()
        if any(hint in text for hint in USB_SERIAL_HINTS):
            return port.device
    return ports[0].device if len(ports) == 1 else None


def open_port(name: str, baud: int) -> serial.Serial:
    port = serial.serial_for_url(name, do_not_open=True)
    port.baudrate = baud
    port.timeout = 1.0
    # Asserting DTR/RTS would reset the board or hold it in download mode.
    port.dtr = False
    port.rts = False
    port.open()
    return port


def stamp(now: datetime | None = None) -> str:
    now = now or datetime.now()
    return now.strftime("%H:%M:%S.") + f"{now.microsecond // 1000:03d}"


class LogFile:
    def __init__(self, path: Path) -> None:
        self.path = path
        self._handle = path.open("a", encoding="utf-8", newline="\n")
        self._last_sync = time.monotonic()
        self.data_rows = 0
        self.last_row = ""

    def write(self, line: str) -> None:
        self._handle.write(f"{stamp()} > {line}\n")
        self._handle.flush()
        if line and line[0].isdigit():
            self.data_rows += 1
            self.last_row = line
        if time.monotonic() - self._last_sync >= SYNC_SECONDS:
            # Push the data to the disk, so a power cut loses at most this interval.
            os.fsync(self._handle.fileno())
            self._last_sync = time.monotonic()

    def note(self, text: str) -> None:
        """A line from the logger itself; read back as an event."""
        self.write(f"# logger: {text}")
        print(f"[{stamp()}] {text}", flush=True)

    def close(self) -> None:
        self._handle.flush()
        os.fsync(self._handle.fileno())
        self._handle.close()


def summarise(row: str) -> str:
    fields = row.split(",")
    if len(fields) < 7:
        return row
    return f"CO2 {fields[1]} ppm, {fields[5]} C, {fields[6]} %"


def capture(log: LogFile, port_name: str | None, baud: int, max_seconds: float | None,
            preload: bytes = b"") -> None:
    started = time.monotonic()
    last_status = started
    port = None
    waiting_announced = False

    while max_seconds is None or time.monotonic() - started < max_seconds:
        if port is None:
            name = port_name or find_port()
            if name is None:
                if not waiting_announced:
                    log.note("no serial port found, waiting for the device")
                    waiting_announced = True
                time.sleep(RETRY_SECONDS)
                continue
            try:
                port = open_port(name, baud)
            except (serial.SerialException, OSError) as error:
                if not waiting_announced:
                    log.note(f"cannot open {name} ({error}); is another monitor using it? retrying")
                    waiting_announced = True
                time.sleep(RETRY_SECONDS)
                continue
            waiting_announced = False
            log.note(f"recording from {name} at {baud} baud")
            if preload:
                port.write(preload)

        try:
            raw = port.readline()
        except (serial.SerialException, OSError) as error:
            log.note(f"port lost ({error}), waiting for it to come back")
            try:
                port.close()
            except Exception:
                pass
            port = None
            time.sleep(RETRY_SECONDS)
            continue

        if raw:
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            if line:
                log.write(line)

        if time.monotonic() - last_status >= STATUS_SECONDS:
            last_status = time.monotonic()
            detail = summarise(log.last_row) if log.last_row else "no data rows yet"
            print(f"[{stamp()}] {log.data_rows} samples recorded; latest: {detail}", flush=True)

    if port is not None:
        port.close()


def self_test_lines() -> bytes:
    rows = [
        "# aqm-indoor firmware, build self-test",
        "uptime_ms,co2_raw,co2_filt,pm25_raw,pm25_filt,temp_c,rh_pct,press_hpa,occupied,co2_level",
        "1000,612,610.2,nan,nan,27.31,61.2,nan,0,normal",
        "2000,615,611.0,nan,nan,27.30,61.2,nan,0,normal",
        "# alert co2 normal -> notice at 1001 ppm",
        "3000,1010,1001.0,nan,nan,27.30,61.3,nan,0,notice",
    ]
    return ("\r\n".join(rows) + "\r\n").encode("utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--port", help="e.g. COM3; found automatically if omitted")
    parser.add_argument("--baud", type=int, default=115200)
    parser.add_argument("--out-dir", type=Path, default=REPO_ROOT / "data" / "raw")
    parser.add_argument("--max-seconds", type=float, default=None,
                        help="stop after this long (default: run until Ctrl+C)")
    parser.add_argument("--self-test", action="store_true",
                        help="record a few built-in lines through a loop-back port, no device needed")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    path = args.out_dir / f"device-monitor-{datetime.now():%y%m%d-%H%M%S}.log"
    log = LogFile(path)
    print(f"file: {path}")
    print("stop with Ctrl+C")

    keep_awake(True)
    try:
        if args.self_test:
            capture(log, "loop://", args.baud, args.max_seconds or 3.0, preload=self_test_lines())
        else:
            capture(log, args.port, args.baud, args.max_seconds)
    except KeyboardInterrupt:
        pass
    finally:
        keep_awake(False)
        log.note(f"stopped, {log.data_rows} samples in this file")
        log.close()
    print(f"saved: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
