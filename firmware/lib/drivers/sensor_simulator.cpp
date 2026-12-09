#include "sensor_hub.h"

#if defined(AQM_USE_SIMULATOR)

#include <atomic>

#include <Arduino.h>
#include <esp_random.h>
#include <math.h>

namespace {

// Simulated time runs faster than real time so that a full day of room
// dynamics is visible within one bench session (60 -> 24 min per day).
constexpr float kTimeScale = 60.0f;

// Single-zone mass balance for a closed bedroom:
//   dC/dt = n * G / V * 1e6 - (ACH + ACH_fan * u) * (C - C_outdoor)   [ppm per hour]
// where u is the ventilation fan speed, 0 to 1.
constexpr float kRoomVolumeM3 = 90.0f;
constexpr float kAirChangesPerHour = 0.3f;
constexpr float kFanAirChangesPerHour = 0.7f;
constexpr float kOutdoorCo2Ppm = 420.0f;
constexpr float kCo2PerPersonM3PerHour = 0.013f;
constexpr float kOccupants = 2.0f;
constexpr float kOccupiedHoursPerDay = 8.0f;

// PM2.5 and humidity relax towards a level that depends on the relays.
constexpr float kPmAmbientUgM3 = 40.0f;
constexpr float kPmPurifiedUgM3 = 8.0f;
constexpr float kPmRatePerHour = 1.0f;
constexpr float kHumidityAmbientPct = 75.0f;
constexpr float kHumidityDriedPct = 50.0f;
constexpr float kHumidityRatePerHour = 1.5f;

constexpr float kTvocEmptyPpb = 120.0f;
constexpr float kTvocOccupiedPpb = 450.0f;
constexpr float kTvocRatePerHour = 1.0f;
constexpr float kTvocNoisePpb = 20.0f;

constexpr float kCo2NoisePpm = 15.0f;
constexpr float kPmNoiseUgM3 = 2.5f;
constexpr float kPmImpulseUgM3 = 40.0f;
constexpr long kPmImpulseOneIn = 50;

float trueCo2Ppm = 600.0f;
float truePm25 = 12.0f;
float trueHumidityPct = 60.0f;
float trueTvocPpb = 150.0f;
float simHours = 0.0f;
uint32_t lastReadMs = 0;

// Written by the control step, read by the sampling task.
std::atomic<float> fanFraction{0.0f};
std::atomic<bool> purifierOn{false};
std::atomic<bool> humidityRelayOn{false};

float uniform(float amplitude) {
  return amplitude * (static_cast<float>(random(-10000, 10001)) / 10000.0f);
}

// Sum of three uniforms: bell-shaped, bounded at +/- 3 * sigma-ish.
float bellNoise(float amplitude) {
  return (uniform(amplitude) + uniform(amplitude) + uniform(amplitude)) / 3.0f * 1.7f;
}

}  // namespace

namespace sensors {

bool begin() {
  randomSeed(esp_random());
  lastReadMs = millis();
  return true;
}

bool read(Measurement& out) {
  const uint32_t now = millis();
  const float dtHours = static_cast<float>(now - lastReadMs) / 3.6e6f * kTimeScale;
  lastReadMs = now;
  simHours += dtHours;

  const bool occupied = fmodf(simHours, 24.0f) < kOccupiedHoursPerDay;
  const float sourcePpmPerHour =
      occupied ? kOccupants * kCo2PerPersonM3PerHour / kRoomVolumeM3 * 1.0e6f : 0.0f;
  const float airChanges = kAirChangesPerHour + kFanAirChangesPerHour * fanFraction;
  trueCo2Ppm += (sourcePpmPerHour - airChanges * (trueCo2Ppm - kOutdoorCo2Ppm)) * dtHours;

  const float pmTarget = purifierOn ? kPmPurifiedUgM3 : kPmAmbientUgM3;
  truePm25 += kPmRatePerHour * (pmTarget - truePm25) * dtHours + uniform(0.3f);
  truePm25 = constrain(truePm25, 3.0f, 80.0f);

  const float humidityTarget = humidityRelayOn ? kHumidityDriedPct : kHumidityAmbientPct;
  trueHumidityPct += kHumidityRatePerHour * (humidityTarget - trueHumidityPct) * dtHours;

  out.co2Ppm = trueCo2Ppm + bellNoise(kCo2NoisePpm);
  out.pm25UgM3 = truePm25 + bellNoise(kPmNoiseUgM3);
  if (random(kPmImpulseOneIn) == 0) {
    out.pm25UgM3 += kPmImpulseUgM3;
  }
  out.pm25UgM3 = max(out.pm25UgM3, 0.0f);
  out.pm1UgM3 = 0.6f * out.pm25UgM3;
  out.pm10UgM3 = 1.3f * out.pm25UgM3;

  // People are a VOC source too; the purifier is assumed not to remove VOC.
  const float tvocTarget = occupied ? kTvocOccupiedPpb : kTvocEmptyPpb;
  trueTvocPpb += kTvocRatePerHour * (tvocTarget - trueTvocPpb) * dtHours;
  out.tvocPpb = max(trueTvocPpb + bellNoise(kTvocNoisePpb), 0.0f);

  out.temperatureC = 26.0f + bellNoise(0.2f);
  out.humidityPct = trueHumidityPct + bellNoise(0.8f);
  out.pressureHpa = 1008.0f + bellNoise(0.3f);
  out.occupied = occupied;
  return true;
}

const char* sourceName() {
  return "simulator";
}

void observeActuation(const Actuation& actuation) {
  fanFraction = actuation.fanFraction;
  purifierOn = actuation.purifierOn;
  humidityRelayOn = actuation.humidityRelayOn;
}

void requestCo2Recalibration(uint16_t) {}

}  // namespace sensors

#endif  // AQM_USE_SIMULATOR
