#include "early_warning.h"

#include <math.h>

EarlyWarning evaluateEarlyWarning(float current, const float* path, size_t steps, float limit,
                                  uint16_t stepMinutes) {
  EarlyWarning result = {false, 0, limit};
  if (isnan(limit) || isnan(current) || current >= limit) {
    return result;
  }
  for (size_t i = 0; i < steps; ++i) {
    if (path[i] >= limit) {
      result.active = true;
      result.minutesToLimit = static_cast<uint16_t>((i + 1) * stepMinutes);
      break;
    }
  }
  return result;
}

float nextLimitAbove(float value, const float* limits, size_t count) {
  for (size_t i = 0; i < count; ++i) {
    if (value < limits[i]) {
      return limits[i];
    }
  }
  return NAN;
}
