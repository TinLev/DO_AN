#pragma once

#include <stddef.h>

#include "ring_buffer.h"

// Sliding-window median. Until the window fills, the median of the samples
// seen so far is returned.
template <size_t N>
class MedianFilter {
 public:
  float update(float sample) {
    window_.push(sample);

    const size_t count = window_.size();
    float sorted[N];
    for (size_t i = 0; i < count; ++i) {
      const float value = window_[i];
      size_t j = i;
      while (j > 0 && sorted[j - 1] > value) {
        sorted[j] = sorted[j - 1];
        --j;
      }
      sorted[j] = value;
    }

    if (count % 2 == 1) {
      return sorted[count / 2];
    }
    return 0.5f * (sorted[count / 2 - 1] + sorted[count / 2]);
  }

  void reset() { window_.clear(); }

 private:
  RingBuffer<float, N> window_;
};
