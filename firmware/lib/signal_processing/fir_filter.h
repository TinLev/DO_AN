#pragma once

#include <stddef.h>

#include "ring_buffer.h"

// Direct-form FIR filter: y[n] = sum(h[k] * x[n-k]), k = 0..N-1.
// While the delay line is filling, the output is renormalised by the taps
// in use so the DC gain stays at its steady-state value.
template <size_t N>
class FirFilter {
 public:
  explicit FirFilter(const float* taps) : taps_(taps) {}

  float update(float sample) {
    delayLine_.push(sample);

    const size_t count = delayLine_.size();
    float acc = 0.0f;
    float usedGain = 0.0f;
    for (size_t k = 0; k < count; ++k) {
      acc += taps_[k] * delayLine_[count - 1 - k];
      usedGain += taps_[k];
    }
    if (count == N || usedGain == 0.0f) {
      return acc;
    }

    float fullGain = usedGain;
    for (size_t k = count; k < N; ++k) {
      fullGain += taps_[k];
    }
    return acc * (fullGain / usedGain);
  }

  void reset() { delayLine_.clear(); }

 private:
  const float* taps_;
  RingBuffer<float, N> delayLine_;
};
