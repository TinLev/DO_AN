#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>

#include "ring_buffer.h"

// Turns the 1 Hz sample stream into the slower series the forecast works
// on: each point is the mean of `samplesPerPoint` consecutive samples, and
// the last N points are kept.
//
// The predictors assume evenly spaced points, so a point that would be built
// from fewer than half of its samples (sensor missing) is not stored and the
// history restarts from empty.
template <size_t N>
class DecimatedSeries {
 public:
  explicit DecimatedSeries(uint16_t samplesPerPoint) : samplesPerPoint_(samplesPerPoint) {}

  // Returns true when a new point has just been appended.
  bool add(float sample) {
    if (!isnan(sample)) {
      sum_ += sample;
      ++valid_;
    }
    if (++seen_ < samplesPerPoint_) {
      return false;
    }

    const bool usable = valid_ * 2 >= samplesPerPoint_;
    if (usable) {
      points_.push(sum_ / static_cast<float>(valid_));
    } else {
      points_.clear();
    }
    sum_ = 0.0f;
    valid_ = 0;
    seen_ = 0;
    return usable;
  }

  size_t size() const { return points_.size(); }

  // Copies the points, oldest first. `out` must hold N values.
  size_t copyTo(float* out) const {
    for (size_t i = 0; i < points_.size(); ++i) {
      out[i] = points_[i];
    }
    return points_.size();
  }

 private:
  RingBuffer<float, N> points_;
  uint16_t samplesPerPoint_;
  uint16_t seen_ = 0;
  uint16_t valid_ = 0;
  float sum_ = 0.0f;
};
