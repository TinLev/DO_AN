#pragma once

#include <stddef.h>

// The present level carried forward along a slowly estimated drift:
//
//   forecast(h) = level + gain * slope * h
//   level = mean of the last `levelSteps` points
//   slope = (level now - level `window` steps ago) / window
//
// On the measured CO2 the minute-to-minute changes behave like a random
// walk, so a slope taken over a few minutes is mostly noise (the straight
// line through 10 minutes did far worse than holding the last value). The
// drift is therefore taken over hours, and a gain below 1 shrinks it towards
// simply holding the level. Same computation as DriftPersistence in
// analysis/python/src/aqm_forecast/models.py.
//
// Until `windowSteps` of history exist, the longest available span is used,
// down to `minWindowSteps`.
class DriftPredictor {
 public:
  DriftPredictor(size_t windowSteps, size_t levelSteps, size_t minWindowSteps, float gain)
      : window_(windowSteps < 2 ? 2 : windowSteps),
        level_(levelSteps < 1 ? 1 : levelSteps),
        minWindow_(minWindowSteps < 2 ? 2 : minWindowSteps),
        gain_(gain) {
    if (minWindow_ > window_) {
      minWindow_ = window_;
    }
  }

  size_t minHistory() const { return minWindow_ + level_; }

  // `history` is ordered oldest to newest. Writes the forecast for 1..steps
  // points ahead into `path`. Returns false if the history is too short.
  bool predict(const float* history, size_t length, float* path, size_t steps) const {
    if (length < minHistory()) {
      return false;
    }
    const size_t window = (length >= window_ + level_) ? window_ : length - level_;

    float now = 0.0f;
    float earlier = 0.0f;
    for (size_t i = 0; i < level_; ++i) {
      now += history[length - 1 - i];
      earlier += history[length - 1 - i - window];
    }
    now /= static_cast<float>(level_);
    earlier /= static_cast<float>(level_);

    const float slope = gain_ * (now - earlier) / static_cast<float>(window);
    for (size_t step = 0; step < steps; ++step) {
      path[step] = now + slope * static_cast<float>(step + 1);
    }
    return true;
  }

 private:
  size_t window_;
  size_t level_;
  size_t minWindow_;
  float gain_;
};
