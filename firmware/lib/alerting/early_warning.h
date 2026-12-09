#pragma once

#include <stddef.h>
#include <stdint.h>

// Result of comparing a forecast path with a limit.
struct EarlyWarning {
  bool active;             // limit not reached yet, but forecast to be reached
  uint16_t minutesToLimit; // time until the forecast first reaches it; 0 if inactive
  float limit;
};

// `path[i]` is the forecast (i + 1) steps ahead, each step `stepMinutes`
// long. The warning is active only while the current value is still below
// the limit: once the limit is reached, the ordinary threshold alert takes
// over.
EarlyWarning evaluateEarlyWarning(float current, const float* path, size_t steps, float limit,
                                  uint16_t stepMinutes);

// The lowest of `limits` (ascending) that `value` has not reached yet, or
// NaN if it is at or above all of them.
float nextLimitAbove(float value, const float* limits, size_t count);
