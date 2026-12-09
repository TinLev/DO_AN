#include "time_source.h"

#include <atomic>

#if defined(ARDUINO)
#include <esp_timer.h>
#else
#include <chrono>
#endif

namespace {

std::atomic<bool> epochKnown{false};
std::atomic<uint32_t> epochAtBoot{0};

}  // namespace

namespace timesource {

#if defined(ARDUINO)

uint32_t uptimeSeconds() {
  return static_cast<uint32_t>(esp_timer_get_time() / 1000000LL);
}

#else

// Host build (unit tests): time since the first call.
uint32_t uptimeSeconds() {
  static const auto start = std::chrono::steady_clock::now();
  const auto elapsed = std::chrono::steady_clock::now() - start;
  return static_cast<uint32_t>(std::chrono::duration_cast<std::chrono::seconds>(elapsed).count());
}

#endif

void setEpoch(uint32_t epochSeconds) {
  epochAtBoot = epochSeconds - uptimeSeconds();
  epochKnown = true;
}

bool hasEpoch() {
  return epochKnown;
}

Stamp now() {
  const uint32_t uptime = uptimeSeconds();
  if (epochKnown) {
    return {epochAtBoot + uptime, true};
  }
  return {uptime, false};
}

uint32_t toEpoch(uint32_t uptimeS) {
  return epochAtBoot + uptimeS;
}

}  // namespace timesource
