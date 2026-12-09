#include "time_sync.h"

// Device only: depends on the Arduino network stack.
#if defined(ARDUINO)

#include <Arduino.h>
#include <time.h>

#include "time_source.h"

namespace {

// Any time before this (2023-11-14) means the clock has not been set yet.
constexpr time_t kEarliestValidEpoch = 1700000000;
constexpr uint32_t kRefreshPeriodMs = 3600000;

bool synced = false;
uint32_t lastRefreshMs = 0;

}  // namespace

namespace timesync {

void begin() {
  configTime(0, 0, "pool.ntp.org", "time.google.com");
}

bool service() {
  if (synced && millis() - lastRefreshMs < kRefreshPeriodMs) {
    return true;
  }
  const time_t now = time(nullptr);
  if (now < kEarliestValidEpoch) {
    return synced;
  }
  timesource::setEpoch(static_cast<uint32_t>(now));
  synced = true;
  lastRefreshMs = millis();
  return true;
}

}  // namespace timesync

#endif  // ARDUINO
