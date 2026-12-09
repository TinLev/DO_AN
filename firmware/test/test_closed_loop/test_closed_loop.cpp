// One simulated night through the firmware's own processing chain:
// noisy measurement -> Kalman filter -> forecaster -> CO2 controller -> fan,
// with the fan feeding back into a single-zone model of the room. Each
// control mode is run on the same night and compared.
//
// Set the environment variable AQM_SIM_OUT to a folder to also get one CSV
// per mode (hour, co2, fan), for plotting with
//   python -m aqm_forecast.control_sim --from-firmware <folder>

#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#include <string>

#include <unity.h>

#include "co2_controller.h"
#include "co2_forecaster.h"
#include "fan_curve.h"
#include "kalman_filter.h"
#include "slew_rate_limiter.h"

void setUp() {}
void tearDown() {}

namespace {

// Room: same assumptions as analysis/python/src/aqm_forecast/control_sim.py.
// 30 m2 bedroom with a 3 m ceiling; the leakage is the order of
// magnitude seen in the first measured night, the fan flow is a guess.
constexpr float kRoomVolumeM3 = 90.0f;
constexpr float kBaseAirChangesPerHour = 0.3f;
constexpr float kFanAirChangesPerHour = 0.7f;
constexpr float kOutdoorPpm = 420.0f;
constexpr float kCo2PerPersonM3PerHour = 0.013f;
constexpr float kOccupants = 2.0f;
constexpr float kNoisePpm = 12.0f;
constexpr int kNightSeconds = 9 * 3600;

constexpr float kSetpointPpm = 1000.0f;
constexpr float kFanMinFraction = 0.2f;

struct NightResult {
  float peakPpm = 0.0f;
  float finalPpm = 0.0f;
  float hoursAboveSetpoint = 0.0f;   // more than 50 ppm above
  float fanEquivalentHours = 0.0f;
  int fanStarts = 0;
  int firstFanOnSecond = -1;
};

// Small deterministic generator, so that every run and every mode sees the
// same noise. Sum of uniforms: roughly bell-shaped with the given sigma.
class Noise {
 public:
  float next(float sigma) {
    float sum = 0.0f;
    for (int i = 0; i < 4; ++i) {
      state_ = state_ * 1664525u + 1013904223u;
      sum += static_cast<float>(state_ >> 8) / 16777216.0f - 0.5f;
    }
    return sum * sigma * 1.7320508f;   // variance of the sum is 4/12
  }

  // Slow wander like the one in the measured CO2: two first-order processes
  // (20 ppm with a 3-minute correlation time, 30 ppm with 30 minutes) on top
  // of 2 ppm of white noise. On the first measured day the reading moved by
  // about 31, 44 and 48 ppm (std) over 5, 15 and 30 minutes while the room
  // level was steady; this model gives 30, 39 and 44.
  float nextMeasured() {
    fast_ = kFastKeep * fast_ + next(20.0f * sqrtf(1.0f - kFastKeep * kFastKeep));
    slow_ = kSlowKeep * slow_ + next(30.0f * sqrtf(1.0f - kSlowKeep * kSlowKeep));
    return fast_ + slow_ + next(2.0f);
  }

 private:
  static constexpr float kFastKeep = 0.994460f;   // exp(-1 s / 180 s)
  static constexpr float kSlowKeep = 0.999445f;   // exp(-1 s / 1800 s)
  uint32_t state_ = 12345u;
  float fast_ = 0.0f;
  float slow_ = 0.0f;
};

// Scenario switches for runNight. The default is the idealised case the
// control laws were first tuned on: white noise and the short-trend forecast.
bool measuredNoise = false;
ForecastMethod forecastMethod = ForecastMethod::Trend;

Co2ForecastSettings forecastSettings() {
  static const float kNoLags[1] = {0.0f};
  return {60, 1, 15, 30, 15, forecastMethod, 10, kNoLags, 1, 0.0f, 0.0f,
          {1000.0f, 1500.0f, 2000.0f}, 120, 5, 30, 0.7f};
}

NightResult runNight(Co2ControlMode mode, float minOnS = 0.0f, float minOffS = 0.0f,
                     float fanOffPpm = 900.0f) {
  SlewRateLimiter limiter(1.0f, 2.0f);
  ScalarKalmanFilter filter(4.0f, 225.0f);
  // Static: too large for the stack of the test runner on some hosts.
  static Co2Forecaster* forecasterStorage = nullptr;
  delete forecasterStorage;
  forecasterStorage = new Co2Forecaster(forecastSettings());
  Co2Forecaster& forecaster = *forecasterStorage;
  Co2Controller controller(
      {mode, kSetpointPpm, 1000.0f, fanOffPpm, 0.005f, 4.0e-6f, minOnS, minOffS});
  Noise noise;

  FILE* csv = nullptr;
  if (const char* folder = getenv("AQM_SIM_OUT")) {
    const bool variant = minOnS > 0.0f || minOffS > 0.0f || fanOffPpm != 900.0f;
    const std::string suffix =
        measuredNoise ? (forecastMethod == ForecastMethod::Drift ? "-measured" : "-measured-trend")
                      : (variant ? "-variant" : "");
    const std::string path =
        std::string(folder) + "/firmware_sim_" + toString(mode) + suffix + ".csv";
    csv = fopen(path.c_str(), "w");
    if (csv != nullptr) {
      fprintf(csv, "hour,co2,fan\n");
    }
  }

  const float source = kOccupants * kCo2PerPersonM3PerHour / kRoomVolumeM3 * 1.0e6f;
  NightResult result;
  float co2 = 600.0f;
  float fan = 0.0f;

  for (int second = 0; second < kNightSeconds; ++second) {
    const float airChanges = kBaseAirChangesPerHour + kFanAirChangesPerHour * fan;
    co2 += (source - airChanges * (co2 - kOutdoorPpm)) / 3600.0f;

    const float measured =
        roundf(co2 + (measuredNoise ? noise.nextMeasured() : noise.next(kNoisePpm)));
    // The idealised scenario keeps its original chain (Kalman only).
    const float filtered =
        filter.update(measuredNoise ? limiter.update(measured, 1.0f) : measured);
    forecaster.update(filtered, true);
    const Co2Forecast& forecast = forecaster.latest();
    const float lead = forecast.valid ? forecast.atControlLead : NAN;

    const float previousFan = fan;
    fan = fanSpeedForCommand(controller.update(filtered, lead, 1.0f), kFanMinFraction);

    if (fan > 0.0f && previousFan == 0.0f) {
      ++result.fanStarts;
      if (result.firstFanOnSecond < 0) {
        result.firstFanOnSecond = second;
      }
    }
    if (co2 > result.peakPpm) {
      result.peakPpm = co2;
    }
    if (co2 > kSetpointPpm + 50.0f) {
      result.hoursAboveSetpoint += 1.0f / 3600.0f;
    }
    result.fanEquivalentHours += fan / 3600.0f;

    if (csv != nullptr && second % 60 == 0) {
      fprintf(csv, "%.4f,%.1f,%.3f\n", static_cast<float>(second) / 3600.0f, co2, fan);
    }
  }
  result.finalPpm = co2;

  if (csv != nullptr) {
    fclose(csv);
  }
  if (measuredNoise) {
    printf("[measured noise, %s] ", forecastMethod == ForecastMethod::Drift ? "drift" : "trend");
  }
  printf("%-11s hold=%4.0f/%4.0f s off<=%4.0f  peak=%6.0f ppm  final=%6.0f  above=%.2f h  "
         "fan=%.2f h  starts=%d  first_on=%.1f min\n",
         toString(mode), minOnS, minOffS, fanOffPpm, result.peakPpm, result.finalPpm, result.hoursAboveSetpoint,
         result.fanEquivalentHours, result.fanStarts,
         result.firstFanOnSecond < 0 ? -1.0f : result.firstFanOnSecond / 60.0f);
  return result;
}

}  // namespace

void test_without_control_the_room_stays_above_the_limit_most_of_the_night() {
  const NightResult night = runNight(Co2ControlMode::Off);
  TEST_ASSERT_TRUE(night.peakPpm > 1300.0f);
  TEST_ASSERT_EQUAL(0, night.fanStarts);
  TEST_ASSERT_TRUE(night.hoursAboveSetpoint > 5.0f);
}

void test_on_off_keeps_co2_at_the_limit_by_cycling_the_fan() {
  const NightResult night = runNight(Co2ControlMode::OnOff);
  // The filter lags the rising signal slightly, so a small overshoot is expected.
  TEST_ASSERT_TRUE(night.peakPpm < 1030.0f);
  TEST_ASSERT_TRUE(night.hoursAboveSetpoint < 0.05f);
  TEST_ASSERT_TRUE(night.fanStarts >= 5);
}

void test_pi_settles_at_the_setpoint_without_cycling() {
  const NightResult night = runNight(Co2ControlMode::Pi);
  TEST_ASSERT_FLOAT_WITHIN(25.0f, kSetpointPpm, night.finalPpm);
  TEST_ASSERT_TRUE(night.peakPpm < 1100.0f);
  // Uses less fan than switching it fully on and off.
  const NightResult onOff = runNight(Co2ControlMode::OnOff);
  TEST_ASSERT_TRUE(night.fanEquivalentHours < onOff.fanEquivalentHours);
}

void test_predictive_starts_earlier_and_stays_below_the_limit() {
  const NightResult onOff = runNight(Co2ControlMode::OnOff);
  const NightResult predictive = runNight(Co2ControlMode::Predictive);

  TEST_ASSERT_TRUE(predictive.firstFanOnSecond >= 0);
  // At least five minutes ahead of the reactive controller.
  TEST_ASSERT_TRUE(predictive.firstFanOnSecond + 300 <= onOff.firstFanOnSecond);
  TEST_ASSERT_TRUE(predictive.peakPpm < onOff.peakPpm);
  TEST_ASSERT_TRUE(predictive.peakPpm < kSetpointPpm);
}

void test_pi_on_the_forecast_removes_most_of_the_overshoot() {
  // With the fan's minimum run times, as on the device: without them the PI
  // output chatters around the fan's starting level (see the next test).
  const NightResult pi = runNight(Co2ControlMode::Pi, 600.0f, 300.0f);
  const NightResult ahead = runNight(Co2ControlMode::PiPredictive, 600.0f, 300.0f);

  // Starts ramping the fan earlier ...
  TEST_ASSERT_TRUE(ahead.firstFanOnSecond + 300 <= pi.firstFanOnSecond);
  // ... so the peak is lower, and the set-point is still held. In a room of
  // this size CO2 rises slowly and plain PI overshoots little, so the gain
  // is a few ppm, not tens.
  TEST_ASSERT_TRUE(ahead.peakPpm < pi.peakPpm - 5.0f);
  TEST_ASSERT_TRUE(ahead.hoursAboveSetpoint <= pi.hoursAboveSetpoint);
  TEST_ASSERT_FLOAT_WITHIN(25.0f, kSetpointPpm, ahead.finalPpm);
  // Without paying for it with much more fan time or with cycling.
  TEST_ASSERT_TRUE(ahead.fanEquivalentHours < pi.fanEquivalentHours + 0.5f);
  TEST_ASSERT_TRUE(ahead.fanStarts <= 3);
}

// CO2 approaches the set-point so slowly that the PI output lingers around
// the level at which the fan starts, and measurement noise switches it on
// and off many times. The minimum run times remove that without changing
// what the controller achieves.
void test_minimum_run_times_stop_the_pi_fan_from_chattering_at_start() {
  const NightResult free = runNight(Co2ControlMode::Pi);
  const NightResult held = runNight(Co2ControlMode::Pi, 600.0f, 300.0f);

  TEST_ASSERT_TRUE(free.fanStarts > 10);
  TEST_ASSERT_TRUE(held.fanStarts <= 3);
  TEST_ASSERT_FLOAT_WITHIN(25.0f, kSetpointPpm, held.finalPpm);
  TEST_ASSERT_TRUE(held.peakPpm < free.peakPpm + 10.0f);

  const NightResult ahead = runNight(Co2ControlMode::PiPredictive, 600.0f, 300.0f);
  TEST_ASSERT_TRUE(ahead.fanStarts <= 3);
  TEST_ASSERT_FLOAT_WITHIN(25.0f, kSetpointPpm, ahead.finalPpm);
}

// In this room a fan cycle lasts tens of minutes, so minimum run times of a
// few minutes are a protection against chatter, not a way to cycle less:
// they must leave the result essentially unchanged.
void test_minimum_run_times_do_not_disturb_a_slow_room() {
  const NightResult free = runNight(Co2ControlMode::Predictive);
  const NightResult held = runNight(Co2ControlMode::Predictive, 600.0f, 300.0f);

  TEST_ASSERT_TRUE(held.peakPpm < kSetpointPpm);
  TEST_ASSERT_TRUE(held.hoursAboveSetpoint < 0.01f);
  TEST_ASSERT_INT_WITHIN(2, free.fanStarts, held.fanStarts);
}

// What does set the number of fan starts is the width of the dead band.
void test_a_wider_dead_band_trades_fan_starts_for_fan_time() {
  const NightResult narrow = runNight(Co2ControlMode::Predictive, 0.0f, 0.0f, 900.0f);
  const NightResult medium = runNight(Co2ControlMode::Predictive, 0.0f, 0.0f, 850.0f);
  const NightResult wide = runNight(Co2ControlMode::Predictive, 0.0f, 0.0f, 800.0f);

  TEST_ASSERT_TRUE(medium.fanStarts < narrow.fanStarts);
  TEST_ASSERT_TRUE(wide.fanStarts < medium.fanStarts);
  TEST_ASSERT_TRUE(wide.peakPpm < kSetpointPpm);
}

// The same night with a reading that wanders the way the real sensor does.
// The numbers are printed for the report; the assertions only pin down what
// must hold for the control to be usable at all.
void test_with_measured_like_noise_the_laws_still_hold_the_room() {
  measuredNoise = true;

  forecastMethod = ForecastMethod::Drift;
  const NightResult off = runNight(Co2ControlMode::Off);
  const NightResult onOff = runNight(Co2ControlMode::OnOff, 600.0f, 300.0f);
  const NightResult pi = runNight(Co2ControlMode::Pi, 600.0f, 300.0f);
  const NightResult predictive = runNight(Co2ControlMode::Predictive, 600.0f, 300.0f);
  const NightResult piAhead = runNight(Co2ControlMode::PiPredictive, 600.0f, 300.0f);

  forecastMethod = ForecastMethod::Trend;
  const NightResult predictiveTrend = runNight(Co2ControlMode::Predictive, 600.0f, 300.0f);
  const NightResult piAheadTrend = runNight(Co2ControlMode::PiPredictive, 600.0f, 300.0f);

  measuredNoise = false;
  forecastMethod = ForecastMethod::Trend;

  TEST_ASSERT_TRUE(off.peakPpm > 1300.0f);
  for (const NightResult* night : {&onOff, &pi, &predictive, &piAhead}) {
    // The true room level, not the wandering reading, stays near the limit.
    TEST_ASSERT_TRUE(night->peakPpm < 1100.0f);
    TEST_ASSERT_TRUE(night->hoursAboveSetpoint < 1.0f);
    TEST_ASSERT_TRUE(night->fanStarts <= 30);
  }
  // The short trend amplifies the wander; the drift forecast must not start
  // the fan more often than it does.
  TEST_ASSERT_TRUE(predictive.fanStarts <= predictiveTrend.fanStarts);
  (void)piAheadTrend;
}

void test_minimum_times_are_honoured_exactly() {
  Co2Controller controller({Co2ControlMode::OnOff, 1000, 1000, 900, 0, 0, 60.0f, 30.0f});
  // First switch-on is immediate.
  TEST_ASSERT_EQUAL_FLOAT(1.0f, controller.update(1100.0f, NAN, 1.0f));
  // The level drops at once, but the fan must run for 60 s.
  for (int second = 1; second < 60; ++second) {
    TEST_ASSERT_EQUAL_FLOAT(1.0f, controller.update(800.0f, NAN, 1.0f));
  }
  TEST_ASSERT_EQUAL_FLOAT(0.0f, controller.update(800.0f, NAN, 1.0f));
  // Now it must stay off for 30 s even though the level is high again.
  for (int second = 1; second < 30; ++second) {
    TEST_ASSERT_EQUAL_FLOAT(0.0f, controller.update(1100.0f, NAN, 1.0f));
  }
  TEST_ASSERT_EQUAL_FLOAT(1.0f, controller.update(1100.0f, NAN, 1.0f));
}

// Emulates climate::update's CO2 loop: a NaN reading (as the processing task
// feeds during warm-up) holds the previous fan command instead of acting.
static float stepFanLikeClimate(Co2Controller& controller, float co2, float prevFan) {
  if (isnan(co2)) {
    return prevFan;
  }
  return fanSpeedForCommand(controller.update(co2, NAN, 1.0f), kFanMinFraction);
}

// After a reboot into an already-stuffy room the CO2 sensor reads high from its
// first sample (the 2592 ppm artefact seen on the night of 20-21/11). The
// warm-up mask feeds NaN to the control loop for config::kSensorWarmupMs, so the
// fan must stay off on that untrusted reading, then run once the reading is live.
void test_warmup_holds_the_fan_off_until_the_sensor_is_trusted() {
  Co2Controller controller({Co2ControlMode::OnOff, 1000, 1000, 900, 0, 0, 0, 0});
  const uint32_t warmupMs = 120000;   // config::kSensorWarmupMs
  float fan = 0.0f;
  for (uint32_t ms = 0; ms < warmupMs; ms += 1000) {
    fan = stepFanLikeClimate(controller, NAN, fan);   // masked: high reading ignored
    TEST_ASSERT_EQUAL_FLOAT(0.0f, fan);
  }
  // Warm-up over: the still-high reading now drives the fan on.
  fan = stepFanLikeClimate(controller, 1600.0f, fan);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, fan);
}

void test_predictive_without_a_forecast_behaves_like_on_off() {
  Co2Controller predictive({Co2ControlMode::Predictive, 1000, 1000, 900, 0, 0, 0, 0});
  Co2Controller onOff({Co2ControlMode::OnOff, 1000, 1000, 900, 0, 0, 0, 0});
  const float levels[] = {800, 950, 1001, 950, 899, 950};
  for (float level : levels) {
    TEST_ASSERT_EQUAL_FLOAT(onOff.update(level, NAN, 1.0f), predictive.update(level, NAN, 1.0f));
  }
}

void test_fan_curve() {
  TEST_ASSERT_EQUAL_FLOAT(0.0f, fanSpeedForCommand(0.0f, 0.2f));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, fanSpeedForCommand(0.01f, 0.2f));
  TEST_ASSERT_EQUAL_FLOAT(0.2f, fanSpeedForCommand(0.05f, 0.2f));
  TEST_ASSERT_EQUAL_FLOAT(0.6f, fanSpeedForCommand(0.6f, 0.2f));
  TEST_ASSERT_EQUAL_FLOAT(1.0f, fanSpeedForCommand(1.7f, 0.2f));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, fanSpeedForCommand(NAN, 0.2f));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_without_control_the_room_stays_above_the_limit_most_of_the_night);
  RUN_TEST(test_minimum_run_times_stop_the_pi_fan_from_chattering_at_start);
  RUN_TEST(test_on_off_keeps_co2_at_the_limit_by_cycling_the_fan);
  RUN_TEST(test_pi_settles_at_the_setpoint_without_cycling);
  RUN_TEST(test_predictive_starts_earlier_and_stays_below_the_limit);
  RUN_TEST(test_pi_on_the_forecast_removes_most_of_the_overshoot);
  RUN_TEST(test_minimum_run_times_do_not_disturb_a_slow_room);
  RUN_TEST(test_a_wider_dead_band_trades_fan_starts_for_fan_time);
  RUN_TEST(test_with_measured_like_noise_the_laws_still_hold_the_room);
  RUN_TEST(test_minimum_times_are_honoured_exactly);
  RUN_TEST(test_warmup_holds_the_fan_off_until_the_sensor_is_trusted);
  RUN_TEST(test_predictive_without_a_forecast_behaves_like_on_off);
  RUN_TEST(test_fan_curve);
  return UNITY_END();
}
