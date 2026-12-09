"""Walk-forward evaluation of forecasts and of the early warning they drive."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


@dataclass
class WalkForwardResult:
    """Forecasts made at every test origin.

    `forecasts[h]` and `actuals[h]` are aligned on `origins` and hold the
    value predicted for, and observed at, origin + h steps.
    """

    model: str
    origins: np.ndarray
    forecasts: dict[int, np.ndarray]
    actuals: dict[int, np.ndarray]

    def errors(self) -> pd.DataFrame:
        rows = []
        for horizon, predicted in self.forecasts.items():
            error = predicted - self.actuals[horizon]
            rows.append({
                "model": self.model,
                "horizon": horizon,
                "mae": float(np.mean(np.abs(error))),
                "rmse": float(np.sqrt(np.mean(error ** 2))),
                "bias": float(np.mean(error)),
                "n": int(len(error)),
            })
        return pd.DataFrame(rows)


def walk_forward(model, y: np.ndarray, train_end: int, horizons: list[int],
                 exog: np.ndarray | None = None, stride: int = 1,
                 fit: bool = True) -> WalkForwardResult:
    """Fit on y[:train_end], then forecast from every later origin.

    The model only ever sees data up to the origin, as it would on the device.
    An origin is used only if its history window and all its targets are free
    of gaps, so every horizon is scored on the same set of origins.

    With `fit=False` the model is used as it is (fitted elsewhere, for
    instance on other nights) and `train_end` is only the first origin.
    """
    y = np.asarray(y, dtype=float)
    if fit:
        model.fit(y[:train_end], None if exog is None else exog[:train_end])

    max_horizon = max(horizons)
    lookback = model.min_history
    origins, rows = [], []
    for t in range(max(train_end, lookback - 1), len(y) - max_horizon, stride):
        window = y[t - lookback + 1:t + 1]
        targets = y[[t + h for h in horizons]]
        if np.isnan(window).any() or np.isnan(targets).any():
            continue
        exog_argument = None
        if exog is not None:
            # A model either takes the present value of the exogenous input,
            # or the whole history of it (models that read a window).
            if getattr(model, "wants_exog_history", False):
                exog_argument = exog[:t + 1]
                if np.isnan(exog_argument[-lookback:]).any():
                    continue
            else:
                if np.isnan(exog[t]):
                    continue
                exog_argument = float(exog[t])
        path = model.predict(y[:t + 1], max_horizon, exog_argument)
        origins.append(t)
        rows.append([path[h - 1] for h in horizons])

    predicted = np.asarray(rows, dtype=float).reshape(len(origins), len(horizons))
    origin_index = np.asarray(origins, dtype=int)
    return WalkForwardResult(
        model=model.name,
        origins=origin_index,
        forecasts={h: predicted[:, i] for i, h in enumerate(horizons)},
        actuals={h: y[origin_index + h] for h in horizons},
    )


def skill_table(results: list[WalkForwardResult], reference: str = "persistence") -> pd.DataFrame:
    """Error table with the RMSE skill score relative to the reference model.

    skill = 1 - rmse / rmse_reference: positive means better than the reference.
    """
    table = pd.concat([result.errors() for result in results], ignore_index=True)
    baseline = table[table["model"] == reference].set_index("horizon")["rmse"]
    table["skill"] = 1.0 - table["rmse"] / table["horizon"].map(baseline)
    return table


@dataclass
class EarlyWarningScore:
    threshold: float
    horizon: int
    events: int
    detected: int
    missed: int
    false_alarms: int
    mean_lead_steps: float


def upward_crossings(y: np.ndarray, threshold: float, hysteresis: float = 0.0) -> list[int]:
    """Indices at which the series reaches `threshold` from below.

    With a hysteresis the series must first fall below threshold - hysteresis
    before a new crossing counts, exactly as the device's threshold monitor
    re-arms. Without it, noise riding on a level close to the threshold is
    counted as many separate events.
    """
    crossings = []
    armed = None            # unknown until the first valid sample
    for t, value in enumerate(y):
        if np.isnan(value):
            continue
        if armed is None:
            armed = value < threshold
            continue
        if armed and value >= threshold:
            crossings.append(t)
            armed = False
        elif not armed and value < threshold - hysteresis:
            armed = True
    return crossings


def confirmed(calls: np.ndarray, origins: np.ndarray, steps: int) -> np.ndarray:
    """A warning counts only from the `steps`-th consecutive forecast that
    calls for it, as on the device (Co2Forecaster, warningConfirmSteps).
    Origins that are not adjacent in time break a run."""
    if steps <= 1:
        return calls
    out = np.zeros(len(calls), dtype=bool)
    run = 0
    for i, call in enumerate(calls):
        adjacent = i > 0 and origins[i] - origins[i - 1] == 1
        run = (run + 1 if adjacent else 1) if call else 0
        out[i] = run >= steps
    return out


def period_errors(result: WalkForwardResult, times: pd.DatetimeIndex,
                  periods: list[tuple[str, str]]) -> pd.DataFrame:
    """RMSE and bias of one model inside each daily period ("HH:MM", "HH:MM").

    A period may run past midnight ("22:00", "06:00"). An origin belongs to
    the period its own time falls in.
    """
    clock = times[result.origins].strftime("%H:%M")
    rows = []
    for start, end in periods:
        inside = (clock >= start) & (clock < end) if start <= end \
            else (clock >= start) | (clock < end)
        for horizon, predicted in result.forecasts.items():
            error = predicted[inside] - result.actuals[horizon][inside]
            if len(error) == 0:
                continue
            rows.append({
                "period": f"{start}-{end}",
                "model": result.model,
                "horizon": horizon,
                "rmse": float(np.sqrt(np.mean(error ** 2))),
                "bias": float(np.mean(error)),
                "n": int(len(error)),
            })
    return pd.DataFrame(rows)


def early_warning_score(result: WalkForwardResult, y: np.ndarray, threshold: float,
                        horizon: int, tolerance: int = 0,
                        hysteresis: float = 0.0, confirm_steps: int = 1) -> EarlyWarningScore:
    """Score the warning "the series will exceed `threshold` within `horizon` steps".

    An event is an upward crossing of the threshold in the observed series
    (see `upward_crossings` for the role of `hysteresis`).
    A warning is raised at an origin where the series is still below the
    threshold but the forecast `horizon` steps ahead is at or above it.

    - detected: an event preceded by a warning within the previous `horizon`
      steps; its lead time is the distance to the earliest such warning.
    - missed: an event with no warning in that window.
    - false alarm: a run of warnings not followed by an event within
      `horizon + tolerance` steps of its first warning.
    """
    y = np.asarray(y, dtype=float)
    origins = result.origins
    predicted = result.forecasts[horizon]
    warning = confirmed((y[origins] < threshold) & (predicted >= threshold), origins,
                        confirm_steps)
    warning_at = set(origins[warning].tolist())

    scored = set(origins.tolist())
    crossings = [t for t in upward_crossings(y, threshold, hysteresis) if (t - 1) in scored]

    leads, detected = [], 0
    for crossing in crossings:
        earlier = [t for t in range(crossing - horizon, crossing) if t in warning_at]
        if earlier:
            detected += 1
            leads.append(crossing - min(earlier))

    false_alarms = 0
    previous = None
    for t in sorted(warning_at):
        starts_run = previous is None or t - previous > 1
        previous = t
        if not starts_run:
            continue
        if not any(t < crossing <= t + horizon + tolerance for crossing in crossings):
            false_alarms += 1

    return EarlyWarningScore(
        threshold=threshold,
        horizon=horizon,
        events=len(crossings),
        detected=detected,
        missed=len(crossings) - detected,
        false_alarms=false_alarms,
        mean_lead_steps=float(np.mean(leads)) if leads else float("nan"),
    )
