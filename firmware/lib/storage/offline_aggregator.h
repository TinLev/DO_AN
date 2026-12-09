#pragma once

#include <stdint.h>

#include "measurement.h"
#include "record.h"

// Reduces a fixed number of consecutive samples to one record (mean, and
// min/max for CO2 and PM2.5). Used while the network is down, to save flash.
// Missing values (NaN) are skipped; a quantity with no valid sample in the
// window is NaN in the record.
class OfflineAggregator {
 public:
  explicit OfflineAggregator(uint8_t windowSamples);

  // Returns true when the window is complete; `out` then holds the aggregate
  // with flags and sampleCount set. Timestamp and bootId are left to the
  // caller.
  //
  // The CO2 mean is taken from the filtered signal, so that a breath plume
  // near the sensor does not distort the minute; the minimum and maximum
  // are those of the raw measurement, which keeps such events visible.
  // The TVOC mean is likewise taken from its filtered signal.
  bool add(const Measurement& m, float co2Filtered, float tvocFiltered, Record& out);

  void reset();

 private:
  struct Stat {
    float sum;
    float min;
    float max;
    uint16_t count;

    void clear();
    void add(float value);
    float mean() const;
    float minimum() const;
    float maximum() const;
  };

  uint8_t windowSamples_;
  uint8_t samples_ = 0;
  uint8_t occupiedSamples_ = 0;
  Stat co2_;
  Stat co2Filtered_;
  Stat tvocFiltered_;
  Stat pm25_;
  Stat temperature_;
  Stat humidity_;
  Stat pressure_;
};
