#pragma once

#include <stdint.h>

// Wall-clock time for timestamps. Until the clock has been set (NTP or RTC),
// time is counted in seconds since boot and marked as such, so that it can
// be converted once the real time becomes known.
namespace timesource {

struct Stamp {
  uint32_t seconds;
  bool isEpoch;
};

uint32_t uptimeSeconds();

void setEpoch(uint32_t epochSeconds);
bool hasEpoch();

Stamp now();

// Converts a seconds-since-boot value taken during the current boot to Unix
// time. Only valid once hasEpoch() is true.
uint32_t toEpoch(uint32_t uptimeS);

}  // namespace timesource
