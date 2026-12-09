#pragma once

#include <stdint.h>

// One stored row. It is written to flash byte for byte, so this layout is
// the on-disk format.
struct Record {
  // Unix time if recordflags::kEpochTime is set, otherwise seconds since the
  // boot identified by bootId.
  uint32_t timestampS;
  uint16_t bootId;
  uint8_t flags;
  uint8_t sampleCount;

  float co2MeanPpm;   // mean of the filtered CO2
  float co2MinPpm;    // extremes of the raw measurement
  float co2MaxPpm;
  float pm25MeanUgM3;
  float pm25MinUgM3;
  float pm25MaxUgM3;
  float temperatureC;
  float humidityPct;
  float pressureHpa;
  float occupiedFraction;
  float tvocMeanPpb;  // mean of the filtered TVOC
};

static_assert(sizeof(Record) == 52, "Record layout changed: on-disk format break");

namespace recordflags {

constexpr uint8_t kAggregated = 0x01;
constexpr uint8_t kEpochTime = 0x02;

}  // namespace recordflags
