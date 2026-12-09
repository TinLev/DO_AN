#pragma once

#include <stdint.h>

// One sample of every measured quantity. A quantity that could not be
// measured is NaN.
struct Measurement {
  uint32_t uptimeMs;
  float co2Ppm;
  float pm1UgM3;
  float pm25UgM3;
  float pm10UgM3;
  float tvocPpb;        // total VOC, ethanol-equivalent
  float temperatureC;
  float humidityPct;
  float pressureHpa;
  bool occupied;
};
