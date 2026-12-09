#include "ar_predictor.h"

ArPredictor::ArPredictor(const float* lagCoefficients, size_t order, float intercept,
                         float exogGain)
    : lagCoefficients_(lagCoefficients),
      order_(order > kMaxOrder ? kMaxOrder : order),
      intercept_(intercept),
      exogGain_(exogGain) {}

bool ArPredictor::predict(const float* history, size_t length, float exog, float* path,
                          size_t steps) const {
  if (length < order_ + 1) {
    return false;
  }

  // lags[0] is the most recent difference.
  float lags[kMaxOrder];
  for (size_t i = 0; i < order_; ++i) {
    lags[i] = history[length - 1 - i] - history[length - 2 - i];
  }

  float level = history[length - 1];
  for (size_t step = 0; step < steps; ++step) {
    float delta = intercept_ + exogGain_ * exog;
    for (size_t i = 0; i < order_; ++i) {
      delta += lagCoefficients_[i] * lags[i];
    }
    level += delta;
    path[step] = level;

    for (size_t i = order_; i > 1; --i) {
      lags[i - 1] = lags[i - 2];
    }
    if (order_ > 0) {
      lags[0] = delta;
    }
  }
  return true;
}
