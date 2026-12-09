#pragma once

#include <stdint.h>

enum class AlertLevel : uint8_t { Normal = 0, Notice, Warning, Critical };

const char* toString(AlertLevel level);

// Maps a value onto four alert levels. A level is entered as soon as its
// limit is reached and left only once the value falls below that limit by
// more than the hysteresis, so noise around a limit does not toggle it.
class ThresholdMonitor {
 public:
  ThresholdMonitor(float noticeLimit, float warningLimit, float criticalLimit,
                   float hysteresis);

  // `hold` keeps the level at Normal regardless of the value, used during the
  // sensor warm-up after boot when the first readings cannot be trusted. Once
  // `hold` goes back to false the level tracks the value again from Normal.
  AlertLevel update(float value, bool hold = false);
  AlertLevel level() const { return level_; }

 private:
  float limits_[3];
  float hysteresis_;
  AlertLevel level_ = AlertLevel::Normal;
};
