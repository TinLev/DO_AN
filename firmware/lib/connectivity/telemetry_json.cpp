#include "telemetry_json.h"

#include <ArduinoJson.h>
#include <math.h>

namespace {

// Rounds to a fixed number of decimals so that payloads stay short.
// NaN passes through and is serialised as null.
double rounded(float value, int decimals) {
  if (isnan(value)) {
    return NAN;
  }
  const double scale = pow(10.0, decimals);
  return round(static_cast<double>(value) * scale) / scale;
}

void setTime(JsonDocument& doc, timesource::Stamp stamp) {
  // "ts" is Unix time (UTC). Before the clock is set only "up", seconds
  // since boot, is available.
  if (stamp.isEpoch) {
    doc["ts"] = stamp.seconds;
  } else {
    doc["up"] = stamp.seconds;
  }
}

size_t finish(const JsonDocument& doc, char* out, size_t capacity) {
  if (measureJson(doc) >= capacity) {
    return 0;
  }
  return serializeJson(doc, out, capacity);
}

}  // namespace

namespace telemetry {

size_t formatLive(const LiveSample& sample, timesource::Stamp stamp, char* out,
                  size_t capacity) {
  const Measurement& m = sample.raw;
  JsonDocument doc;
  setTime(doc, stamp);
  doc["co2"] = rounded(m.co2Ppm, 0);
  doc["co2_f"] = rounded(sample.co2Filtered, 1);
  doc["co2_p15"] = rounded(sample.co2ForecastShort, 0);
  doc["co2_p30"] = rounded(sample.co2ForecastLong, 0);
  doc["pm1"] = rounded(m.pm1UgM3, 1);
  doc["pm25"] = rounded(m.pm25UgM3, 1);
  doc["pm25_f"] = rounded(sample.pm25Filtered, 1);
  doc["pm10"] = rounded(m.pm10UgM3, 1);
  doc["tvoc"] = rounded(m.tvocPpb, 0);
  doc["tvoc_f"] = rounded(sample.tvocFiltered, 0);
  doc["temp"] = rounded(m.temperatureC, 2);
  doc["rh"] = rounded(m.humidityPct, 1);
  doc["press"] = rounded(m.pressureHpa, 1);
  doc["occ"] = m.occupied ? 1 : 0;
  doc["level"] = sample.co2Level;
  doc["voc_level"] = sample.vocLevel;
  return finish(doc, out, capacity);
}

size_t formatRecord(const Record& record, timesource::Stamp stamp, char* out, size_t capacity) {
  JsonDocument doc;
  setTime(doc, stamp);
  if (!stamp.isEpoch) {
    doc["boot"] = record.bootId;
  }
  doc["agg"] = (record.flags & recordflags::kAggregated) != 0 ? 1 : 0;
  doc["n"] = record.sampleCount;
  // The mean is of the filtered signal, hence the same key as in live messages.
  doc["co2_f"] = rounded(record.co2MeanPpm, 1);
  doc["co2_min"] = rounded(record.co2MinPpm, 0);
  doc["co2_max"] = rounded(record.co2MaxPpm, 0);
  doc["pm25"] = rounded(record.pm25MeanUgM3, 1);
  doc["pm25_min"] = rounded(record.pm25MinUgM3, 1);
  doc["pm25_max"] = rounded(record.pm25MaxUgM3, 1);
  doc["tvoc_f"] = rounded(record.tvocMeanPpb, 0);
  doc["temp"] = rounded(record.temperatureC, 2);
  doc["rh"] = rounded(record.humidityPct, 1);
  doc["press"] = rounded(record.pressureHpa, 1);
  doc["occ"] = rounded(record.occupiedFraction, 2);
  return finish(doc, out, capacity);
}

size_t formatAlert(const char* quantity, const char* fromLevel, const char* toLevel,
                   float value, timesource::Stamp stamp, char* out, size_t capacity) {
  JsonDocument doc;
  setTime(doc, stamp);
  doc["quantity"] = quantity;
  doc["from"] = fromLevel;
  doc["to"] = toLevel;
  doc["value"] = rounded(value, 1);
  return finish(doc, out, capacity);
}

}  // namespace telemetry
