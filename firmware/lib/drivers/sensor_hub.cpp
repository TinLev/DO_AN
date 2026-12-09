#include "sensor_hub.h"

#if !defined(AQM_USE_SIMULATOR)

#include <atomic>

#include <Arduino.h>
#include <Wire.h>
#include <math.h>

#include "ags10_driver.h"
#include "apm2000_driver.h"
#include "bmp180_driver.h"
#include "sht30_driver.h"
#include "stcc4_driver.h"

namespace {

// The STCC4 produces one sample per second on its own clock, so a read can
// land just before a new sample is ready. The last value is reused for a
// short time instead of reporting a gap.
constexpr uint32_t kCo2HoldMs = 3000;
constexpr uint32_t kPressureCompensationPeriodMs = 60000;
// The AGS10 is read every other cycle; its value stays valid in between.
constexpr uint32_t kTvocHoldMs = 3 * Ags10Driver::kMinReadIntervalMs;

Stcc4Driver stcc4;
Apm2000Driver apm2000;
Sht30Driver sht30;
Bmp180Driver bmp180;
Ags10Driver ags10;

bool haveStcc4 = false;
bool haveApm2000 = false;
bool haveSht30 = false;
bool haveBmp180 = false;
bool haveAgs10 = false;

Stcc4Driver::Reading lastCo2 = {};
uint32_t lastCo2Ms = 0;
bool haveCo2Sample = false;
uint32_t lastCompensationMs = 0;

float lastTvocPpb = NAN;
uint32_t lastTvocMs = 0;
uint32_t lastTvocAttemptMs = 0;
bool haveTvocSample = false;

// 0 = nothing requested.
std::atomic<uint16_t> recalibrationRequestPpm{0};

void report(const char* name, bool found) {
  Serial.printf("# sensor %s %s\n", name, found ? "ok" : "missing");
}

void runPendingRecalibration() {
  const uint16_t reference = recalibrationRequestPpm.exchange(0);
  if (reference == 0) {
    return;
  }
  if (!haveStcc4) {
    Serial.println("# co2 recalibration failed: sensor not present");
    return;
  }
  int16_t correction = 0;
  if (stcc4.forceRecalibration(reference, correction)) {
    Serial.printf("# co2 recalibrated to %u ppm, correction %d ppm\n", reference, correction);
  } else {
    Serial.println("# co2 recalibration failed");
  }
  // Readings taken before the recalibration no longer apply.
  haveCo2Sample = false;
}

}  // namespace

namespace sensors {

// `Wire` is the main bus; `Wire1` is the slow bus reserved for the AGS10.
// Both are started by the application before this is called.
bool begin() {
  haveStcc4 = stcc4.begin(Wire);
  haveApm2000 = apm2000.begin(Wire);
  haveSht30 = sht30.begin(Wire);
  haveBmp180 = bmp180.begin(Wire);
  haveAgs10 = ags10.begin(Wire1);

  report("stcc4", haveStcc4);
  report("apm2000", haveApm2000);
  report("sht30", haveSht30);
  report("bmp180", haveBmp180);
  report("ags10", haveAgs10);
  return haveStcc4 || haveApm2000 || haveSht30 || haveBmp180 || haveAgs10;
}

// A quantity whose sensor is absent or failed this cycle is reported as NaN.
bool read(Measurement& out) {
  runPendingRecalibration();

  const uint32_t now = millis();

  out.co2Ppm = NAN;
  out.pm1UgM3 = NAN;
  out.pm25UgM3 = NAN;
  out.pm10UgM3 = NAN;
  out.tvocPpb = NAN;
  out.temperatureC = NAN;
  out.humidityPct = NAN;
  out.pressureHpa = NAN;
  out.occupied = false;

  float bmpTemperatureC = NAN;
  if (haveBmp180) {
    float pressureHpa = NAN;
    if (bmp180.read(bmpTemperatureC, pressureHpa)) {
      out.pressureHpa = pressureHpa;
    }
  }

  if (haveStcc4) {
    Stcc4Driver::Reading reading;
    if (stcc4.read(reading)) {
      lastCo2 = reading;
      lastCo2Ms = now;
      haveCo2Sample = true;
    }
    if (haveCo2Sample && now - lastCo2Ms <= kCo2HoldMs) {
      out.co2Ppm = lastCo2.co2Ppm;
      out.temperatureC = lastCo2.temperatureC;
      out.humidityPct = lastCo2.humidityPct;
    }
    if (!isnan(out.pressureHpa) && now - lastCompensationMs >= kPressureCompensationPeriodMs) {
      stcc4.setAmbientPressure(out.pressureHpa);
      lastCompensationMs = now;
    }
  }

  // The SHT30 probe sits away from the board, so it takes priority over the
  // temperature and humidity measured next to the CO2 sensor.
  if (haveSht30) {
    float temperatureC = NAN;
    float humidityPct = NAN;
    if (sht30.read(temperatureC, humidityPct)) {
      out.temperatureC = temperatureC;
      out.humidityPct = humidityPct;
    }
  }
  if (isnan(out.temperatureC)) {
    out.temperatureC = bmpTemperatureC;
  }

  if (haveApm2000) {
    Apm2000Driver::Reading reading;
    if (apm2000.read(reading)) {
      out.pm1UgM3 = reading.pm1UgM3;
      out.pm25UgM3 = reading.pm25UgM3;
      out.pm10UgM3 = reading.pm10UgM3;
    }
  }

  if (haveAgs10) {
    if (now - lastTvocAttemptMs >= Ags10Driver::kMinReadIntervalMs) {
      lastTvocAttemptMs = now;
      float tvocPpb = NAN;
      if (ags10.read(tvocPpb)) {
        lastTvocPpb = tvocPpb;
        lastTvocMs = now;
        haveTvocSample = true;
      }
    }
    if (haveTvocSample && now - lastTvocMs <= kTvocHoldMs) {
      out.tvocPpb = lastTvocPpb;
    }
  }

  return true;
}

const char* sourceName() {
  return "hardware";
}

void observeActuation(const Actuation&) {}

void requestCo2Recalibration(uint16_t referencePpm) {
  recalibrationRequestPpm = referencePpm;
}

}  // namespace sensors

#endif  // !AQM_USE_SIMULATOR
