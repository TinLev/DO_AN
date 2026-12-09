#include "trend_predictor.h"

bool TrendPredictor::predict(const float* history, size_t length, float* path,
                             size_t steps) const {
  if (length < window_) {
    return false;
  }
  const float* recent = history + (length - window_);
  const float n = static_cast<float>(window_);

  // Least squares on t = 0 .. window-1.
  const float meanT = (n - 1.0f) / 2.0f;
  float meanY = 0.0f;
  for (size_t i = 0; i < window_; ++i) {
    meanY += recent[i];
  }
  meanY /= n;

  float covariance = 0.0f;
  float variance = 0.0f;
  for (size_t i = 0; i < window_; ++i) {
    const float dt = static_cast<float>(i) - meanT;
    covariance += dt * (recent[i] - meanY);
    variance += dt * dt;
  }
  const float slope = covariance / variance;
  const float fittedLast = meanY + slope * (n - 1.0f - meanT);

  for (size_t step = 0; step < steps; ++step) {
    path[step] = fittedLast + slope * static_cast<float>(step + 1);
  }
  return true;
}
