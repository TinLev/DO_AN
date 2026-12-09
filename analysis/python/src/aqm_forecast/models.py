"""Forecast models for a regularly sampled series.

Every model exposes
    fit(y, exog=None)                 -> self
    predict(history, steps, exog_last=None) -> array of `steps` values
where `history` is the series up to and including the forecast origin.
"""

from __future__ import annotations

import numpy as np


class Persistence:
    """Tomorrow equals today: the last observed value, held."""

    name = "persistence"
    min_history = 1

    def fit(self, y: np.ndarray, exog: np.ndarray | None = None) -> "Persistence":
        return self

    def predict(self, history: np.ndarray, steps: int, exog_last: float | None = None) -> np.ndarray:
        return np.full(steps, history[-1], dtype=float)


class LinearTrend:
    """Extrapolates the least-squares slope of the last `window` points."""

    def __init__(self, window: int = 10) -> None:
        self.window = window
        self.name = f"trend({window})"
        self.min_history = window

    def fit(self, y: np.ndarray, exog: np.ndarray | None = None) -> "LinearTrend":
        return self

    def predict(self, history: np.ndarray, steps: int, exog_last: float | None = None) -> np.ndarray:
        recent = np.asarray(history[-self.window:], dtype=float)
        t = np.arange(len(recent), dtype=float)
        slope, intercept = np.polyfit(t, recent, 1)
        future = len(recent) - 1 + np.arange(1, steps + 1)
        return intercept + slope * future


class DriftPersistence:
    """The present level carried forward along a slowly estimated drift.

        forecast(h) = level + gain * slope * h
        level = mean of the last `level_window` points
        slope = (level now - level `window` steps ago) / window

    On the measured CO2 the minute-to-minute changes behave like a random
    walk (their sum over k minutes grows as sqrt(k)), so a slope taken over
    a few minutes is mostly noise. The drift is therefore taken over hours,
    and `gain` below 1 shrinks it towards plain persistence, which costs
    little when the drift is real and protects when it has just changed.
    """

    def __init__(self, window: int = 120, level_window: int = 5, gain: float = 0.7) -> None:
        self.window = window
        self.level_window = level_window
        self.gain = gain
        self.name = f"drift({window})"
        self.min_history = window + level_window

    def fit(self, y: np.ndarray, exog: np.ndarray | None = None) -> "DriftPersistence":
        return self

    def predict(self, history: np.ndarray, steps: int, exog_last: float | None = None) -> np.ndarray:
        history = np.asarray(history, dtype=float)
        # With less history than the full window the longest available span
        # is used, as the firmware does in the first hours after start.
        window = min(self.window, len(history) - self.level_window)
        level = history[-self.level_window:].mean()
        earlier = history[len(history) - self.level_window - window:len(history) - window].mean()
        slope = (level - earlier) / window
        return level + self.gain * slope * np.arange(1, steps + 1)


class AutoRegressive:
    """AR(p) on first differences, fitted by ridge-regularised least squares.

        d[t] = c + sum_i a[i] * d[t-i] (+ b * exog[t])        d[t] = y[t] - y[t-1]

    Differencing removes the slowly moving level, which an AR model on the
    raw series would otherwise have to learn as a near-unit root. Multi-step
    forecasts are produced recursively; the exogenous input (occupancy) is
    assumed to keep its last value over the horizon.
    """

    def __init__(self, order: int = 5, use_exog: bool = False, ridge: float = 1e-3) -> None:
        self.order = order
        self.use_exog = use_exog
        self.ridge = ridge
        self.name = f"arx({order})" if use_exog else f"ar({order})"
        self.min_history = order + 1
        self.intercept = 0.0
        self.coefficients = np.zeros(order)
        self.exog_gain = 0.0

    def fit(self, y: np.ndarray, exog: np.ndarray | None = None) -> "AutoRegressive":
        y = np.asarray(y, dtype=float)
        d = np.diff(y)
        p = self.order

        rows, targets = [], []
        for t in range(p, len(d)):
            window = d[t - p:t + 1]
            if np.isnan(window).any():
                continue
            row = [1.0, *window[:-1][::-1]]
            if self.use_exog:
                if exog is None or np.isnan(exog[t + 1]):
                    continue
                row.append(float(exog[t + 1]))
            rows.append(row)
            targets.append(window[-1])

        parameters = 1 + p + (1 if self.use_exog else 0)
        if len(rows) <= parameters:
            raise ValueError("not enough complete data to fit the model")

        design = np.asarray(rows)
        target = np.asarray(targets)
        penalty = self.ridge * np.eye(design.shape[1])
        penalty[0, 0] = 0.0
        solution = np.linalg.solve(design.T @ design + penalty, design.T @ target)

        self.intercept = float(solution[0])
        self.coefficients = solution[1:1 + p]
        self.exog_gain = float(solution[1 + p]) if self.use_exog else 0.0
        return self

    def predict(self, history: np.ndarray, steps: int, exog_last: float | None = None) -> np.ndarray:
        history = np.asarray(history, dtype=float)
        lags = list(np.diff(history[-(self.order + 1):])[::-1])
        drive = self.exog_gain * (exog_last if (self.use_exog and exog_last is not None) else 0.0)

        level = history[-1]
        forecast = np.empty(steps)
        for step in range(steps):
            delta = self.intercept + float(np.dot(self.coefficients, lags)) + drive
            level += delta
            forecast[step] = level
            lags = [delta, *lags[:-1]]
        return forecast
