#pragma once

#include <stddef.h>

// Autoregressive forecast on first differences, with an optional exogenous
// input (room occupancy):
//
//   d[t] = c + sum_i a[i] * d[t-i] + b * x,      d[t] = y[t] - y[t-1]
//
// The coefficients are fitted offline (analysis/python, aqm_forecast.export)
// and compiled in. Multi-step forecasts are produced recursively, feeding
// each predicted difference back in; the exogenous input is held constant.
class ArPredictor {
 public:
  static constexpr size_t kMaxOrder = 16;

  // `lagCoefficients[0]` multiplies the most recent difference.
  ArPredictor(const float* lagCoefficients, size_t order, float intercept, float exogGain);

  size_t minHistory() const { return order_ + 1; }

  // `history` is ordered oldest to newest. Writes the forecast for 1..steps
  // points ahead into `path`. Returns false if the history is too short.
  bool predict(const float* history, size_t length, float exog, float* path,
               size_t steps) const;

 private:
  const float* lagCoefficients_;
  size_t order_;
  float intercept_;
  float exogGain_;
};
