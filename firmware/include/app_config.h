#pragma once

#include <stdint.h>

#include "co2_controller.h"
#include "co2_forecaster.h"

namespace config {

constexpr uint32_t kSerialBaud = 115200;
constexpr uint32_t kI2cClockHz = 100000;

constexpr uint32_t kSamplePeriodMs = 1000;
constexpr uint32_t kHealthReportPeriodSamples = 60;

// One live message every N samples while the link is up.
constexpr uint32_t kUploadPeriodSamples = 5;
// While the link is down, N samples are reduced to one stored record.
constexpr uint8_t kOfflineWindowSamples = 60;

constexpr uint16_t kMqttKeepAliveS = 15;
constexpr uint32_t kMqttTimeoutMs = 3000;

// CO2: slew-rate limit ahead of the filter, to reject breath plumes near the
// sensor. Two sleepers raise a 30 m3 room by about 0.25 ppm/s at most, so
// 1 ppm/s leaves a factor of four for smaller rooms or more people; a room
// being aired can fall faster than it can rise. Chosen on the first
// recorded night (2026-11-18): the largest excursion left after limiting
// was 94 ppm, against 10700 ppm with the Kalman filter alone.
constexpr float kCo2MaxRisePpmPerS = 1.0f;
constexpr float kCo2MaxFallPpmPerS = 2.0f;

// CO2: scalar Kalman filter, random-walk model. Variances in ppm^2.
constexpr float kCo2ProcessVariance = 4.0f;
constexpr float kCo2MeasurementVariance = 225.0f;

// After a (re)start the sensors need to condition, and the filter has no prior
// state to limit the first sample against. On 2026-11-21 a reboot made the CO2
// sensor read 2592 ppm from its very first sample (uptime 2.5 s) and fire a
// false Critical alert; the reading only settled minutes later. For this window
// after boot the alert levels are held at Normal and the buzzer, the early
// warning and the forecast are suppressed, while the data is still logged.
// Provisional: this covers the acute first-seconds spike; a cold start was seen
// to stay high for longer, which is left to sensor conditioning / forced
// recalibration on the bench rather than an ever-longer alert mask.
constexpr uint32_t kSensorWarmupMs = 120000;  // 2 minutes

// PM2.5: median to reject impulses, then first-order low-pass.
constexpr float kPm25LowPassAlpha = 0.15f;

// Provisional CO2 alert limits; to be confirmed against a cited guideline.
constexpr float kCo2NoticePpm = 1000.0f;
constexpr float kCo2WarningPpm = 1500.0f;
constexpr float kCo2CriticalPpm = 2000.0f;
// 100 ppm from replaying the first measured day through this code: with
// 50 ppm the level changed 30 times in the day, with 100 ppm 14 times.
constexpr float kCo2HysteresisPpm = 100.0f;

// TVOC: same chain as PM2.5 (a metal-oxide sensor also produces spikes).
constexpr float kTvocLowPassAlpha = 0.15f;

// Provisional TVOC alert limits in ppb (ethanol-equivalent); to be confirmed
// against a cited guideline.
constexpr float kTvocNoticePpb = 500.0f;
constexpr float kTvocWarningPpb = 1500.0f;
constexpr float kTvocCriticalPpb = 3000.0f;
constexpr float kTvocHysteresisPpb = 50.0f;

// Reference used by the "frc" console command when no value is given:
// outdoor air.
constexpr uint16_t kCo2OutdoorReferencePpm = 420;

// --- CO2 forecast --------------------------------------------------------

// The forecast runs on one-minute means of the filtered CO2.
constexpr uint16_t kForecastStepSamples = 60;
constexpr uint16_t kForecastStepMinutes = 1;
constexpr uint8_t kForecastShortMinutes = 15;
constexpr uint8_t kForecastLongMinutes = 30;

// Drift and Trend need no training. Ar uses the coefficients generated into
// lib/forecasting/forecast_coefficients.h; select it once that file has been
// produced from measured nights.
//
// Drift was chosen from the first measured day (18-19/11): against holding
// the last value, the 10-minute trend was 40-175 % worse at 5-60 minutes,
// the drift over 120 minutes 1-7 % better at 15-60 minutes.
constexpr ForecastMethod kForecastMethod = ForecastMethod::Drift;
constexpr uint8_t kTrendWindowMinutes = 10;
constexpr uint8_t kDriftWindowMinutes = 120;
constexpr uint8_t kDriftLevelMinutes = 5;
// Shortest history a forecast is made from, in the first hours after start.
constexpr uint8_t kDriftMinWindowMinutes = 30;
constexpr float kDriftGain = 0.7f;

// The early warning needs this many consecutive one-minute forecasts that
// call for it. On the first measured day, 3 to 5 minutes removed half or
// more of the warnings that did not come true.
constexpr uint8_t kEarlyWarningConfirmMinutes = 3;

// The display also shows roughly when the next limit would be reached at
// the present drift, up to this far ahead. In a room that rises about
// 2 ppm per minute this says more than the 30-minute warning.
constexpr uint16_t kEtaHorizonMinutes = 180;

constexpr uint8_t kControlLeadMinutes = 15;

// --- Control loops -------------------------------------------------------

// Off during the nights recorded for forecast training: the room must
// evolve freely for that data set.
// The modes are described in lib/control/co2_controller.h.
constexpr Co2ControlMode kCo2ControlMode = Co2ControlMode::Off;

// Loop 1, CO2 -> ventilation fan.
constexpr float kCo2SetpointPpm = 1000.0f;
constexpr float kCo2FanOnPpm = 1000.0f;
constexpr float kCo2FanOffPpm = 900.0f;
// Two-position modes: minimum time the fan stays on, and stays off.
constexpr float kCo2FanMinOnS = 600.0f;
constexpr float kCo2FanMinOffS = 300.0f;
// Starting gains from the closed-loop simulation
// (analysis/python/src/aqm_forecast/control_sim.py); to be tuned on the room.
constexpr float kCo2Kp = 0.005f;      // fan fraction per ppm
constexpr float kCo2Ki = 4.0e-6f;     // fan fraction per ppm per second
constexpr float kFanMinFraction = 0.2f;
constexpr bool kFanInvertedDrive = true;

// Loop 2, PM2.5 -> air purifier relay.
constexpr bool kPurifierControlEnabled = false;
constexpr float kPm25OnUgM3 = 35.0f;
constexpr float kPm25OffUgM3 = 20.0f;

// Loop 3, relative humidity -> dehumidifier relay.
constexpr bool kHumidityControlEnabled = false;
constexpr float kHumidityOnPct = 70.0f;
constexpr float kHumidityOffPct = 60.0f;

constexpr bool kRelaysActiveLow = true;

// --- Display ---------------------------------------------------------------

// The panel is write-only, so the firmware runs the same with or without it.
constexpr bool kDisplayEnabled = true;
constexpr uint32_t kDisplaySpiHz = 40000000;
// A secondary screen returns to the CO2 screen after this long without a key.
constexpr uint32_t kDisplayAutoHomeMs = 30000;
constexpr uint32_t kDisplayBlinkPeriodMs = 500;
constexpr uint32_t kButtonPollMs = 10;
constexpr uint32_t kButtonDebounceMs = 30;

// --- Buzzer ----------------------------------------------------------------

// Notice: one beep. Warning: two beeps, repeated. Critical: three, repeated
// faster. Early warning: one long beep. Any key press or the console command
// `mute` silences it until the level rises further.
constexpr bool kBuzzerEnabled = true;
// Level that makes the buzzer module sound; check on the real module.
constexpr bool kBuzzerActiveLow = false;
constexpr uint32_t kBuzzerBeepMs = 150;
constexpr uint32_t kBuzzerGapMs = 150;
constexpr uint32_t kBuzzerEarlyWarningBeepMs = 600;
// Half an hour: the first measured day spent 5 hours at Warning, which at
// one reminder per minute would have been more than 300 groups of beeps.
constexpr uint32_t kBuzzerWarningRepeatMs = 1800000;
constexpr uint32_t kBuzzerCriticalRepeatMs = 60000;
constexpr uint32_t kBuzzerServicePeriodMs = 20;

}  // namespace config
