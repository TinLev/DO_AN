"""LSTM forecaster for the one-minute CO2 series.

Needs PyTorch (CPU build is enough):
    pip install torch --index-url https://download.pytorch.org/whl/cpu

The network reads the last `lookback` minutes and predicts, in one shot, the
change of CO2 at each forecast horizon relative to the present value
("direct" multi-horizon forecasting). Predicting changes rather than levels
keeps the targets small and centred, and makes "no change" the natural
default of an untrained network, i.e. the persistence baseline.

Inputs per time step:
  - the one-minute change of CO2,
  - the CO2 level (the rise slows down as the room approaches equilibrium),
  - optionally the occupancy signal.
All are standardised with statistics of the training part only.
"""

from __future__ import annotations

import numpy as np
import torch
from torch import nn


class _Network(nn.Module):
    def __init__(self, n_features: int, hidden: int, n_outputs: int) -> None:
        super().__init__()
        self.lstm = nn.LSTM(n_features, hidden, batch_first=True)
        self.head = nn.Linear(hidden, n_outputs)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        _, (state, _) = self.lstm(x)
        return self.head(state[-1])


class LstmForecaster:
    """Same interface as the models in models.py, for evaluation.walk_forward.

    predict() returns a path whose only filled entries are the trained
    horizons; the other steps are NaN.
    """

    wants_exog_history = True

    def __init__(self, horizons: list[int], lookback: int = 30, hidden: int = 32,
                 use_exog: bool = False, epochs: int = 60, patience: int = 8,
                 learning_rate: float = 3e-3, batch_size: int = 128, seed: int = 0) -> None:
        self.horizons = list(horizons)
        self.lookback = lookback
        self.hidden = hidden
        self.use_exog = use_exog
        self.epochs = epochs
        self.patience = patience
        self.learning_rate = learning_rate
        self.batch_size = batch_size
        self.seed = seed
        self.name = "lstm+occ" if use_exog else "lstm"
        self.min_history = lookback + 1
        self.network: _Network | None = None
        self.history_: list[tuple[float, float]] = []   # (train loss, validation loss) per epoch

    # --- features -------------------------------------------------------

    def _features(self, y_window: np.ndarray, exog_window: np.ndarray | None) -> np.ndarray:
        """y_window holds lookback + 1 values; returns (lookback, n_features)."""
        columns = [
            np.diff(y_window) / self.diff_scale_,
            (y_window[1:] - self.level_mean_) / self.level_scale_,
        ]
        if self.use_exog:
            columns.append(np.asarray(exog_window, dtype=float))
        return np.stack(columns, axis=1).astype(np.float32)

    def _dataset(self, y: np.ndarray, exog: np.ndarray | None):
        max_horizon = max(self.horizons)
        inputs, targets = [], []
        for t in range(self.lookback, len(y) - max_horizon):
            window = y[t - self.lookback:t + 1]
            future = y[[t + h for h in self.horizons]]
            if np.isnan(window).any() or np.isnan(future).any():
                continue
            exog_window = None
            if self.use_exog:
                exog_window = exog[t - self.lookback + 1:t + 1]
                if np.isnan(exog_window).any():
                    continue
            inputs.append(self._features(window, exog_window))
            targets.append((future - y[t]) / self.target_scale_)
        if not inputs:
            raise ValueError("not enough complete data to train the LSTM")
        return (torch.from_numpy(np.stack(inputs)),
                torch.from_numpy(np.stack(targets).astype(np.float32)))

    # --- training -------------------------------------------------------

    def fit(self, y: np.ndarray, exog: np.ndarray | None = None) -> "LstmForecaster":
        if self.use_exog and exog is None:
            raise ValueError("this model was configured with use_exog=True")
        y = np.asarray(y, dtype=float)
        exog = None if exog is None else np.asarray(exog, dtype=float)

        differences = np.diff(y)
        self.diff_scale_ = float(np.nanstd(differences)) or 1.0
        self.level_mean_ = float(np.nanmean(y))
        self.level_scale_ = float(np.nanstd(y)) or 1.0
        self.target_scale_ = np.array(
            [float(np.nanstd(y[h:] - y[:-h])) or 1.0 for h in self.horizons])

        inputs, targets = self._dataset(y, exog)
        # The most recent fifth is held out to decide when to stop; it is
        # later in time than the rest, as the test data will be.
        split = int(len(inputs) * 0.8)
        train_x, train_y = inputs[:split], targets[:split]
        valid_x, valid_y = inputs[split:], targets[split:]

        torch.manual_seed(self.seed)
        network = _Network(inputs.shape[2], self.hidden, len(self.horizons))
        optimiser = torch.optim.Adam(network.parameters(), lr=self.learning_rate)
        loss_function = nn.MSELoss()

        best_loss, best_state, stale = float("inf"), None, 0
        generator = torch.Generator().manual_seed(self.seed)
        self.history_ = []
        for _ in range(self.epochs):
            network.train()
            order = torch.randperm(len(train_x), generator=generator)
            total = 0.0
            for start in range(0, len(order), self.batch_size):
                batch = order[start:start + self.batch_size]
                optimiser.zero_grad()
                loss = loss_function(network(train_x[batch]), train_y[batch])
                loss.backward()
                nn.utils.clip_grad_norm_(network.parameters(), 1.0)
                optimiser.step()
                total += loss.item() * len(batch)

            network.eval()
            with torch.no_grad():
                validation = loss_function(network(valid_x), valid_y).item()
            self.history_.append((total / len(train_x), validation))

            if validation < best_loss - 1e-5:
                best_loss, stale = validation, 0
                best_state = {k: v.clone() for k, v in network.state_dict().items()}
            else:
                stale += 1
                if stale >= self.patience:
                    break

        network.load_state_dict(best_state)
        network.eval()
        self.network = network
        return self

    # --- inference ------------------------------------------------------

    def predict(self, history: np.ndarray, steps: int,
                exog_history: np.ndarray | None = None) -> np.ndarray:
        history = np.asarray(history, dtype=float)
        window = history[-(self.lookback + 1):]
        exog_window = None
        if self.use_exog:
            exog_window = np.asarray(exog_history, dtype=float)[-self.lookback:]
        features = torch.from_numpy(self._features(window, exog_window)).unsqueeze(0)
        with torch.no_grad():
            scaled = self.network(features).numpy()[0]

        path = np.full(steps, np.nan)
        for horizon, change in zip(self.horizons, scaled * self.target_scale_):
            if horizon <= steps:
                path[horizon - 1] = history[-1] + change
        return path
