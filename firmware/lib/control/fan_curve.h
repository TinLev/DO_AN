#pragma once

// Maps a controller command (0..1) to the speed a real fan is driven at.
// A fan stalls below some minimum speed, so a small non-zero request is
// raised to that minimum, and a request that is practically zero stops it.
constexpr float kFanOffThreshold = 0.02f;

inline float fanSpeedForCommand(float command, float minFraction) {
  if (!(command >= kFanOffThreshold)) {   // also catches NaN
    return 0.0f;
  }
  if (command < minFraction) {
    return minFraction;
  }
  return command > 1.0f ? 1.0f : command;
}
