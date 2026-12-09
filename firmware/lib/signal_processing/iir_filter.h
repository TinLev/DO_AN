#pragma once

#include <math.h>

// First-order IIR low-pass: y[n] = y[n-1] + alpha * (x[n] - y[n-1]).
class FirstOrderLowPass {
 public:
  explicit FirstOrderLowPass(float alpha) : alpha_(alpha) {}

  // alpha for a -3 dB cutoff at cutoffHz when sampled at sampleRateHz.
  static float alphaForCutoff(float cutoffHz, float sampleRateHz) {
    return 1.0f - expf(-2.0f * static_cast<float>(M_PI) * cutoffHz / sampleRateHz);
  }

  float update(float sample) {
    if (!primed_) {
      state_ = sample;
      primed_ = true;
    } else {
      state_ += alpha_ * (sample - state_);
    }
    return state_;
  }

  float value() const { return state_; }
  void reset() { primed_ = false; }

 private:
  float alpha_;
  float state_ = 0.0f;
  bool primed_ = false;
};
