"""Forecast service: once a minute, forecasts CO2 for every device, stores
the forecast and sends early warnings and alerts to Telegram.

Configuration (environment):
    DATABASE_URL          postgresql://... or sqlite:///path
    CO2_LIMITS            alert limits in ppm, ascending   (default 1000,1500,2000)
    WARNING_LEAD_MINUTES  warn when a limit is forecast within this time (default 30)
    FORECAST_METHOD       drift (default, as on the device), trend or ar
    WARNING_CONFIRM_MINUTES  consecutive forecasts needed before a warning (default 3)
    MODEL_FILE            AR coefficients as JSON, for FORECAST_METHOD=ar
    TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID   optional
"""

from __future__ import annotations

import logging
import os
import time
from datetime import datetime, timezone

from aqm_cloud.storage import Storage

from . import inference
from .data_access import co2_history
from .notifier import Notifier

log = logging.getLogger("forecast")
HORIZONS_MIN = (15, 30)
LEVEL_ORDER = {"normal": 0, "notice": 1, "warning": 2, "critical": 3}
LEVEL_NAMES = {"notice": "LƯU Ý", "warning": "CẢNH BÁO", "critical": "NGUY HIỂM"}
# Quantities whose alerts are relayed: name in the message and unit.
QUANTITY_TEXT = {"co2": ("CO2", "ppm"), "voc": ("TVOC", "ppb")}


def forecast_device(storage: Storage, device: str, now: datetime,
                    model: inference.ArModel | None, limits: list[float],
                    lead_minutes: int, notifier: Notifier, method: str = "trend",
                    confirm_steps: int = 1, warning_runs: dict | None = None) -> dict | None:
    """One forecasting step for one device. Returns what was computed.

    `method` is "drift", "trend" or "ar" ("ar" needs `model` and falls back
    to the trend without it). A warning is sent only once `confirm_steps`
    consecutive calls have asked for it against the same limit; the counts
    live in `warning_runs`, which the caller keeps between calls.
    """
    history = co2_history(storage, device, now)
    steps = max(HORIZONS_MIN)

    path, model_name = None, method
    if method == "drift":
        path = inference.drift_forecast(history, steps)
    else:
        if method == "ar" and model is not None:
            path, model_name = inference.ar_forecast(history, steps, model), "ar"
        if path is None:
            path, model_name = inference.trend_forecast(history, steps), "trend"
    if path is None:
        if warning_runs is not None:
            warning_runs.pop(device, None)
        return None

    made_at = now.replace(second=0, microsecond=0)
    for horizon in HORIZONS_MIN:
        storage.insert_forecast(device, made_at, horizon, path[horizon - 1], model_name)

    current = history[-1]
    limit = inference.next_limit(current, limits)
    eta = inference.minutes_to_limit(current, path, limit)

    called = 0 < eta <= lead_minutes
    run = 1 if called else 0
    if warning_runs is not None:
        previous_limit, previous_run = warning_runs.get(device, (None, 0))
        if called and previous_limit == limit:
            run = previous_run + 1
        warning_runs[device] = (limit, run)
    if called and run >= confirm_steps:
        notifier.notify(
            f"{device}:warn:{limit:.0f}",
            f"[{device}] Cảnh báo sớm: CO2 đang {current:.0f} ppm, dự báo chạm "
            f"{limit:.0f} ppm sau khoảng {eta} phút.",
            now,
        )
    return {"model": model_name, "current": current, "eta": eta, "limit": limit,
            "forecast": {h: path[h - 1] for h in HORIZONS_MIN}}


def forward_alerts(storage: Storage, device: str, after: datetime, now: datetime,
                   notifier: Notifier) -> datetime:
    """Relays the device's own threshold alerts (level going up). Returns the
    time of the newest event seen, to resume from on the next call."""
    newest = after
    for event in storage.events_after(device, after):
        newest = max(newest, event["ts"])
        rising = LEVEL_ORDER.get(event["to_level"], 0) > LEVEL_ORDER.get(event["from_level"], 0)
        if event["quantity"] not in QUANTITY_TEXT or not rising:
            continue
        name = LEVEL_NAMES.get(event["to_level"], event["to_level"])
        label, unit = QUANTITY_TEXT[event["quantity"]]
        notifier.notify(
            f"{device}:alert:{event['quantity']}:{event['to_level']}",
            f"[{device}] {name}: {label} đạt {event['value']:.0f} {unit}.",
            now,
        )
    return newest


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

    storage = Storage(os.environ.get("DATABASE_URL", "sqlite:///aqm.db"))
    storage.migrate()
    limits = [float(v) for v in os.environ.get("CO2_LIMITS", "1000,1500,2000").split(",")]
    lead_minutes = int(os.environ.get("WARNING_LEAD_MINUTES", "30"))
    model = inference.load_model(os.environ.get("MODEL_FILE", "model/ar_model.json"))
    method = os.environ.get("FORECAST_METHOD", "drift")
    confirm_steps = int(os.environ.get("WARNING_CONFIRM_MINUTES", "3"))
    warning_runs: dict = {}
    notifier = Notifier(os.environ.get("TELEGRAM_BOT_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID"))
    log.info("method: %s (AR model file %s), limits: %s, confirm: %d", method,
             "found" if model else "absent", limits, confirm_steps)

    started = datetime.now(timezone.utc)
    last_event: dict[str, datetime] = {}
    while True:
        now = datetime.now(timezone.utc)
        try:
            for device in storage.devices():
                result = forecast_device(storage, device, now, model, limits, lead_minutes,
                                         notifier, method, confirm_steps, warning_runs)
                if result:
                    log.info("%s %s", device, result)
                last_event[device] = forward_alerts(
                    storage, device, last_event.get(device, started), now, notifier)
        except Exception:
            log.exception("forecast cycle failed")
        # Run shortly after each minute boundary, when the last minute is complete.
        time.sleep(60 - datetime.now(timezone.utc).second + 5)


if __name__ == "__main__":
    main()
