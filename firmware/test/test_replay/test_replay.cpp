// Replays a recorded day of raw CO2 through the firmware's own chain:
// slew-rate limiter -> Kalman filter -> threshold monitor -> forecaster
// (drift method, confirmed early warning, time to limit) -> buzzer.
//
// Set AQM_REPLAY_LOG to a CSV with the columns second,co2 (one row per
// sample, "nan" for a missing reading). Without it the tests are skipped.
// The file for the first measured day is written by the analysis tools:
// see docs/logbook. The numbers printed here go into the report; the
// assertions only check that the chain behaves sanely on real data.

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include <vector>

#include <unity.h>

#include "buzzer_sequencer.h"
#include "co2_forecaster.h"
#include "kalman_filter.h"
#include "slew_rate_limiter.h"
#include "threshold_monitor.h"

void setUp() {}
void tearDown() {}

namespace {

std::vector<float> loadSamples() {
  std::vector<float> samples;
  const char* path = getenv("AQM_REPLAY_LOG");
  if (path == nullptr) {
    return samples;
  }
  FILE* file = fopen(path, "r");
  if (file == nullptr) {
    return samples;
  }
  char line[64];
  while (fgets(line, sizeof(line), file) != nullptr) {
    const char* comma = strchr(line, ',');
    if (comma == nullptr || line[0] < '0' || line[0] > '9') {
      continue;   // header
    }
    const float value = static_cast<float>(atof(comma + 1));
    if (strncmp(comma + 1, "nan", 3) != 0 && value > 0.0f) {
      samples.push_back(value);
    }
  }
  fclose(file);
  return samples;
}

struct DayResult {
  int levelRises = 0;          // alert level going up
  int levelChanges = 0;
  float secondsAt[4] = {0, 0, 0, 0};
  float maxFiltered = 0.0f;
  int warnings = 0;            // early warnings raised
  int warningsCameTrue = 0;    // ... followed by that limit within 40 minutes
  int beeps = 0;
  int beepGroups = 0;
  int etaShownMinutes = 0;     // minutes during which a time to limit was shown
};

DayResult replay(const std::vector<float>& samples, bool useLimiter, ForecastMethod method,
                 uint8_t confirmSteps, float hysteresisPpm = 100.0f,
                 uint32_t warningRepeatMs = 1800000) {
  SlewRateLimiter limiter(1.0f, 2.0f);
  ScalarKalmanFilter filter(4.0f, 225.0f);
  ThresholdMonitor monitor(1000.0f, 1500.0f, 2000.0f, hysteresisPpm);
  static const float kNoLags[1] = {0.0f};
  static Co2Forecaster* forecaster = nullptr;
  delete forecaster;
  forecaster = new Co2Forecaster({60, 1, 15, 30, 15, method, 10, kNoLags, 1, 0.0f, 0.0f,
                                  {1000.0f, 1500.0f, 2000.0f}, 120, 5, 30, 0.7f, confirmSteps,
                                  180});
  BuzzerSequencer buzzer({150, 150, 600, warningRepeatMs, 60000});

  DayResult result;
  bool warningWasActive = false;
  bool buzzerWasOn = false;
  uint32_t lastBeepMs = 0;
  // Pending warnings: the limit and the second by which it must be reached.
  std::vector<std::pair<float, size_t>> pending;

  for (size_t second = 0; second < samples.size(); ++second) {
    const float filtered =
        filter.update(useLimiter ? limiter.update(samples[second], 1.0f) : samples[second]);
    if (filtered > result.maxFiltered) {
      result.maxFiltered = filtered;
    }

    const AlertLevel before = monitor.level();
    const AlertLevel level = monitor.update(filtered);
    if (level != before) {
      ++result.levelChanges;
      if (level > before) {
        ++result.levelRises;
      }
    }
    result.secondsAt[static_cast<int>(level)] += 1.0f;

    static const float kLimits[4] = {NAN, 1000.0f, 1500.0f, 2000.0f};
    forecaster->update(filtered, false, kLimits[static_cast<int>(level)]);
    const Co2Forecast& forecast = forecaster->latest();
    const bool warning = forecast.valid && forecast.warning.active;
    if (warning && !warningWasActive) {
      ++result.warnings;
      pending.push_back({forecast.warning.limit, second + 40 * 60});
    }
    warningWasActive = warning;
    for (size_t i = 0; i < pending.size();) {
      if (filtered >= pending[i].first) {
        ++result.warningsCameTrue;
        pending.erase(pending.begin() + static_cast<long>(i));
      } else if (second > pending[i].second) {
        pending.erase(pending.begin() + static_cast<long>(i));
      } else {
        ++i;
      }
    }
    if (second % 60 == 0 && forecast.valid && forecast.etaMinutes > 0) {
      ++result.etaShownMinutes;
    }

    // The buzzer is serviced every 50 ms; nobody presses a key.
    for (uint32_t ms = 0; ms < 1000; ms += 50) {
      const uint32_t nowMs = static_cast<uint32_t>(second) * 1000u + ms;
      if (ms == 0) {
        buzzer.onState(level, warning, nowMs);
      }
      const bool on = buzzer.tick(nowMs);
      if (on && !buzzerWasOn) {
        ++result.beeps;
        if (nowMs - lastBeepMs > 2000u || result.beeps == 1) {
          ++result.beepGroups;
        }
        lastBeepMs = nowMs;
      }
      buzzerWasOn = on;
    }
  }
  return result;
}

void print(const char* label, const DayResult& r) {
  printf("%-34s max=%6.0f ppm  level changes=%3d (rises %2d)  hours normal/notice/warning/critical="
         "%.1f/%.1f/%.1f/%.1f  early warnings=%2d (came true %2d)  beep groups=%4d (beeps %4d)  "
         "eta shown=%d min\n",
         label, r.maxFiltered, r.levelChanges, r.levelRises, r.secondsAt[0] / 3600.0f,
         r.secondsAt[1] / 3600.0f, r.secondsAt[2] / 3600.0f, r.secondsAt[3] / 3600.0f, r.warnings,
         r.warningsCameTrue, r.beepGroups, r.beeps, r.etaShownMinutes);
}

}  // namespace

void test_a_recorded_day_through_the_firmware_chain() {
  const std::vector<float> samples = loadSamples();
  if (samples.size() < 3600) {
    TEST_IGNORE_MESSAGE("AQM_REPLAY_LOG not set or too short");
  }
  printf("replaying %u samples (%.1f h)\n", static_cast<unsigned>(samples.size()),
         static_cast<double>(samples.size()) / 3600.0);

  const DayResult kalmanOnly = replay(samples, false, ForecastMethod::Trend, 1, 50.0f, 60000);
  const DayResult trend = replay(samples, true, ForecastMethod::Trend, 1);
  const DayResult trendConfirmed = replay(samples, true, ForecastMethod::Trend, 3);
  const DayResult drift = replay(samples, true, ForecastMethod::Drift, 1);
  const DayResult current = replay(samples, true, ForecastMethod::Drift, 3);

  print("first firmware (Kalman, trend)", kalmanOnly);
  print("limiter + trend", trend);
  print("limiter + trend, confirm 3", trendConfirmed);
  print("limiter + drift", drift);
  print("current (limiter, drift, confirm 3)", current);
  print("  with hysteresis 50, repeat 1 min", replay(samples, true, ForecastMethod::Drift, 3, 50.0f, 60000));

  // The limiter must remove the breath plumes that drove the first firmware
  // to thousands of ppm and through the alert levels again and again.
  TEST_ASSERT_TRUE(current.maxFiltered < kalmanOnly.maxFiltered);
  TEST_ASSERT_TRUE(current.levelChanges <= kalmanOnly.levelChanges);
  // Confirmation can only remove warnings.
  TEST_ASSERT_TRUE(current.warnings <= drift.warnings);
  TEST_ASSERT_TRUE(trendConfirmed.warnings <= trend.warnings);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_a_recorded_day_through_the_firmware_chain);
  return UNITY_END();
}
