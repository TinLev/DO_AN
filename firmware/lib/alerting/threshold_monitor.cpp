#include "threshold_monitor.h"

const char* toString(AlertLevel level) {
  switch (level) {
    case AlertLevel::Normal:
      return "normal";
    case AlertLevel::Notice:
      return "notice";
    case AlertLevel::Warning:
      return "warning";
    case AlertLevel::Critical:
      return "critical";
  }
  return "unknown";
}

ThresholdMonitor::ThresholdMonitor(float noticeLimit, float warningLimit,
                                   float criticalLimit, float hysteresis)
    : limits_{noticeLimit, warningLimit, criticalLimit}, hysteresis_(hysteresis) {}

AlertLevel ThresholdMonitor::update(float value, bool hold) {
  if (hold) {
    level_ = AlertLevel::Normal;
    return level_;
  }

  uint8_t level = static_cast<uint8_t>(level_);

  while (level < 3 && value >= limits_[level]) {
    ++level;
  }
  while (level > 0 && value < limits_[level - 1] - hysteresis_) {
    --level;
  }

  level_ = static_cast<AlertLevel>(level);
  return level_;
}
