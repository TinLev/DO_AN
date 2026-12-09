#pragma once

// Scalar Kalman filter for a random-walk state observed directly:
//   x[n] = x[n-1] + w,  w ~ N(0, Q)
//   z[n] = x[n] + v,    v ~ N(0, R)
class ScalarKalmanFilter {
 public:
  ScalarKalmanFilter(float processVariance, float measurementVariance);

  float update(float measurement);

  float estimate() const { return estimate_; }
  float errorVariance() const { return errorVariance_; }
  float gain() const { return gain_; }
  void reset() { primed_ = false; }

 private:
  float processVariance_;
  float measurementVariance_;
  float estimate_ = 0.0f;
  float errorVariance_ = 0.0f;
  float gain_ = 0.0f;
  bool primed_ = false;
};
