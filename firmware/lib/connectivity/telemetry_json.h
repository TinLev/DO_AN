#pragma once

#include <stddef.h>

#include "measurement.h"
#include "record.h"
#include "time_source.h"

// JSON payloads; the format is specified in docs/interfaces/mqtt_topics.md.
// A missing value (NaN) is encoded as null. Each function returns the
// payload length, or 0 if it does not fit in the buffer.
namespace telemetry {

// Everything that goes into one live message.
struct LiveSample {
  Measurement raw;
  float co2Filtered;
  float pm25Filtered;
  float tvocFiltered;
  // CO2 expected at the short and long forecast horizons; NaN while no
  // forecast is available.
  float co2ForecastShort;
  float co2ForecastLong;
  const char* co2Level;
  const char* vocLevel;
};

size_t formatLive(const LiveSample& sample, timesource::Stamp stamp, char* out, size_t capacity);

// `stamp` is the record time, already converted to Unix time where possible.
size_t formatRecord(const Record& record, timesource::Stamp stamp, char* out, size_t capacity);

size_t formatAlert(const char* quantity, const char* fromLevel, const char* toLevel,
                   float value, timesource::Stamp stamp, char* out, size_t capacity);

}  // namespace telemetry
