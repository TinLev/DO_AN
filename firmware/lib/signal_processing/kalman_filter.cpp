#include "kalman_filter.h"

ScalarKalmanFilter::ScalarKalmanFilter(float processVariance, float measurementVariance)
    : processVariance_(processVariance), measurementVariance_(measurementVariance) {}

float ScalarKalmanFilter::update(float measurement) {
  if (!primed_) {
    estimate_ = measurement;
    errorVariance_ = measurementVariance_;
    primed_ = true;
    return estimate_;
  }

  const float predictedVariance = errorVariance_ + processVariance_;
  gain_ = predictedVariance / (predictedVariance + measurementVariance_);
  estimate_ += gain_ * (measurement - estimate_);
  errorVariance_ = (1.0f - gain_) * predictedVariance;
  return estimate_;
}
