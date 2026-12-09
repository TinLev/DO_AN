#include <math.h>

#include <unity.h>

#include "ar_predictor.h"
#include "co2_forecaster.h"
#include "decimated_series.h"
#include "drift_predictor.h"
#include "early_warning.h"
#include "trend_predictor.h"

void setUp() {}
void tearDown() {}

void test_trend_continues_a_straight_line() {
  float history[12];
  for (int i = 0; i < 12; ++i) {
    history[i] = 500.0f + 10.0f * static_cast<float>(i);
  }
  TrendPredictor trend(10);
  float path[3];
  TEST_ASSERT_TRUE(trend.predict(history, 12, path, 3));
  TEST_ASSERT_FLOAT_WITHIN(1e-2f, 620.0f, path[0]);
  TEST_ASSERT_FLOAT_WITHIN(1e-2f, 640.0f, path[2]);
}

void test_trend_matches_the_python_reference() {
  // Same input and expected output as cloud/forecast_service inference.trend_forecast.
  const float history[10] = {500, 512, 521, 533, 541, 552, 560, 571, 583, 590};
  TrendPredictor trend(10);
  float path[3];
  TEST_ASSERT_TRUE(trend.predict(history, 10, path, 3));
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 601.2667f, path[0]);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 611.2606f, path[1]);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 621.2545f, path[2]);
}

void test_trend_needs_a_full_window() {
  const float history[4] = {1, 2, 3, 4};
  TrendPredictor trend(10);
  float path[2];
  TEST_ASSERT_FALSE(trend.predict(history, 4, path, 2));
}

void test_drift_matches_the_python_reference() {
  // DriftPersistence(window=6, level_window=2, gain=0.5) in models.py.
  const float history[12] = {500, 512, 521, 533, 541, 552, 560, 571, 583, 590, 598, 610};
  DriftPredictor drift(6, 2, 6, 0.5f);
  float path[3];
  TEST_ASSERT_TRUE(drift.predict(history, 12, path, 3));
  // level 604, level six steps earlier 546.5, slope 0.5 * 57.5 / 6.
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 608.7917f, path[0]);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 613.5833f, path[1]);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 618.3750f, path[2]);
}

void test_drift_holds_a_flat_level() {
  float history[40];
  for (float& value : history) {
    value = 800.0f;
  }
  DriftPredictor drift(30, 5, 30, 0.7f);
  float path[30];
  TEST_ASSERT_TRUE(drift.predict(history, 40, path, 30));
  TEST_ASSERT_EQUAL_FLOAT(800.0f, path[0]);
  TEST_ASSERT_EQUAL_FLOAT(800.0f, path[29]);
}

void test_drift_uses_the_available_span_until_the_window_is_full() {
  // Window 10 not yet available: with six points and a level of two, the
  // slope is taken over the four steps that exist.
  const float history[6] = {100, 110, 120, 130, 140, 150};
  DriftPredictor drift(10, 2, 3, 1.0f);
  float path[2];
  TEST_ASSERT_TRUE(drift.predict(history, 6, path, 2));
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 155.0f, path[0]);   // level 145, slope 10 per step
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 165.0f, path[1]);
}

void test_drift_needs_its_minimum_history() {
  const float history[4] = {1, 2, 3, 4};
  DriftPredictor drift(10, 2, 3, 1.0f);
  float path[1];
  TEST_ASSERT_FALSE(drift.predict(history, 4, path, 1));
  TEST_ASSERT_EQUAL_UINT32(5, drift.minHistory());
}

void test_forecaster_with_the_drift_method() {
  static const float kNoLags[1] = {0.0f};
  // One sample per step so that the test needs no minutes of samples.
  Co2Forecaster forecaster({1, 1, 15, 30, 15, ForecastMethod::Drift, 10, kNoLags, 1, 0.0f, 0.0f,
                            {1000.0f, 1500.0f, 2000.0f}, 60, 5, 30, 1.0f});
  for (int minute = 0; minute < 34; ++minute) {
    forecaster.update(700.0f + 4.0f * static_cast<float>(minute), false);
    TEST_ASSERT_FALSE(forecaster.latest().valid);
  }
  // 35 points = minimum window 30 + level 5.
  forecaster.update(700.0f + 4.0f * 34.0f, false);
  const Co2Forecast& forecast = forecaster.latest();
  TEST_ASSERT_TRUE(forecast.valid);
  // Level = mean of the last five points = 828; rising 4 ppm per minute.
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 828.0f + 60.0f, forecast.shortTerm);
  TEST_ASSERT_FLOAT_WITHIN(0.01f, 828.0f + 120.0f, forecast.longTerm);
  TEST_ASSERT_FALSE(forecast.warning.active);

  // Twenty minutes later the 1000 ppm limit is inside the 30-minute horizon.
  for (int minute = 35; minute < 55; ++minute) {
    forecaster.update(700.0f + 4.0f * static_cast<float>(minute), false);
  }
  TEST_ASSERT_TRUE(forecaster.latest().warning.active);
  TEST_ASSERT_EQUAL_FLOAT(1000.0f, forecaster.latest().warning.limit);
}

void test_time_to_the_next_limit_beyond_the_forecast_path() {
  static const float kNoLags[1] = {0.0f};
  // Drift over 60 one-sample steps, gain 1, time to limit up to 180 minutes.
  Co2Forecaster forecaster({1, 1, 15, 30, 15, ForecastMethod::Drift, 10, kNoLags, 1, 0.0f, 0.0f,
                            {1000.0f, 1500.0f, 2000.0f}, 60, 5, 30, 1.0f, 0, 180});
  // Rising 2 ppm per minute from 600: the level (mean of five) is 4 ppm
  // behind the last point.
  for (int minute = 0; minute < 70; ++minute) {
    forecaster.update(600.0f + 2.0f * static_cast<float>(minute), false);
  }
  const Co2Forecast& rising = forecaster.latest();
  TEST_ASSERT_TRUE(rising.valid);
  // Last point 738, level 734: (1000 - 734) / 2 = 133 minutes, far beyond
  // the 30-minute path, so there is no early warning yet.
  TEST_ASSERT_FALSE(rising.warning.active);
  TEST_ASSERT_EQUAL_FLOAT(1000.0f, rising.etaLimit);
  TEST_ASSERT_UINT16_WITHIN(1, 133, rising.etaMinutes);

  // Level, then falling: nothing to show.
  for (int minute = 0; minute < 80; ++minute) {
    forecaster.update(738.0f - 1.0f * static_cast<float>(minute), false);
  }
  TEST_ASSERT_EQUAL_UINT16(0, forecaster.latest().etaMinutes);
}

void test_time_to_limit_is_not_given_beyond_its_horizon() {
  static const float kNoLags[1] = {0.0f};
  Co2Forecaster forecaster({1, 1, 15, 30, 15, ForecastMethod::Drift, 10, kNoLags, 1, 0.0f, 0.0f,
                            {1000.0f, 1500.0f, 2000.0f}, 60, 5, 30, 1.0f, 0, 60});
  for (int minute = 0; minute < 70; ++minute) {
    forecaster.update(600.0f + 2.0f * static_cast<float>(minute), false);
  }
  TEST_ASSERT_EQUAL_UINT16(0, forecaster.latest().etaMinutes);   // 133 minutes > 60
}

// With an alert hysteresis the value can sit below a limit whose alert is
// still active. The forecast must then look at the next limit.
void test_no_early_warning_for_a_limit_that_is_already_signalled() {
  static const float kNoLags[1] = {0.0f};
  Co2Forecaster forecaster({1, 1, 15, 30, 15, ForecastMethod::Trend, 3, kNoLags, 1, 0.0f, 0.0f,
                            {1000.0f, 1500.0f, 2000.0f}, 0, 0, 0, 0.0f, 0, 180});
  // Rising 5 ppm per step just below 1000 ppm.
  const float rising[4] = {940.0f, 945.0f, 950.0f, 955.0f};

  for (float value : rising) {
    forecaster.update(value, false);   // normal level
  }
  TEST_ASSERT_TRUE(forecaster.latest().warning.active);
  TEST_ASSERT_EQUAL_FLOAT(1000.0f, forecaster.latest().warning.limit);

  // The same values while the 1000 ppm alert is still held by its hysteresis.
  Co2Forecaster latched({1, 1, 15, 30, 15, ForecastMethod::Trend, 3, kNoLags, 1, 0.0f, 0.0f,
                         {1000.0f, 1500.0f, 2000.0f}, 0, 0, 0, 0.0f, 0, 180});
  for (float value : rising) {
    latched.update(value, false, 1000.0f);
  }
  TEST_ASSERT_FALSE(latched.latest().warning.active);
  TEST_ASSERT_EQUAL_FLOAT(1500.0f, latched.latest().warning.limit);
  // 1500 ppm at 5 ppm per minute is 110 minutes away: shown as a time to limit only.
  TEST_ASSERT_EQUAL_FLOAT(1500.0f, latched.latest().etaLimit);
  TEST_ASSERT_UINT16_WITHIN(3, 110, latched.latest().etaMinutes);
}

void test_early_warning_waits_for_consecutive_confirmations() {
  static const float kNoLags[1] = {0.0f};
  // Trend over 3 one-sample steps, warning confirmed by 3 forecasts in a row.
  Co2Forecaster forecaster({1, 1, 15, 30, 15, ForecastMethod::Trend, 3, kNoLags, 1, 0.0f, 0.0f,
                            {1000.0f, 1500.0f, 2000.0f}, 0, 0, 0, 0.0f, 3});
  // Flat, then rising 5 ppm per step: the 30-step forecast reaches 1000.
  const float flat[3] = {900.0f, 900.0f, 900.0f};
  for (float value : flat) {
    forecaster.update(value, false);
  }
  TEST_ASSERT_TRUE(forecaster.latest().valid);
  TEST_ASSERT_FALSE(forecaster.latest().warning.active);

  forecaster.update(905.0f, false);   // slope 2.5: 30 steps ahead ~ 980, no call
  forecaster.update(910.0f, false);   // slope 5: call 1
  TEST_ASSERT_FALSE(forecaster.latest().warning.active);
  forecaster.update(915.0f, false);   // call 2
  TEST_ASSERT_FALSE(forecaster.latest().warning.active);
  forecaster.update(920.0f, false);   // call 3: confirmed
  TEST_ASSERT_TRUE(forecaster.latest().warning.active);
  TEST_ASSERT_EQUAL_FLOAT(1000.0f, forecaster.latest().warning.limit);
  TEST_ASSERT_TRUE(forecaster.latest().warning.minutesToLimit > 0);

  // One forecast without a call starts the count again.
  forecaster.update(900.0f, false);
  forecaster.update(880.0f, false);
  TEST_ASSERT_FALSE(forecaster.latest().warning.active);
  forecaster.update(900.0f, false);
  forecaster.update(920.0f, false);
  TEST_ASSERT_FALSE(forecaster.latest().warning.active);
}

void test_ar_with_unit_lag_repeats_the_last_step() {
  const float lags[1] = {1.0f};
  ArPredictor ar(lags, 1, 0.0f, 0.0f);
  const float history[2] = {100.0f, 104.0f};
  float path[3];
  TEST_ASSERT_TRUE(ar.predict(history, 2, 0.0f, path, 3));
  TEST_ASSERT_EQUAL_FLOAT(108.0f, path[0]);
  TEST_ASSERT_EQUAL_FLOAT(112.0f, path[1]);
  TEST_ASSERT_EQUAL_FLOAT(116.0f, path[2]);
}

void test_ar_with_zero_coefficients_is_persistence() {
  const float lags[2] = {0.0f, 0.0f};
  ArPredictor ar(lags, 2, 0.0f, 0.0f);
  const float history[3] = {5.0f, 6.0f, 9.0f};
  float path[2];
  TEST_ASSERT_TRUE(ar.predict(history, 3, 0.0f, path, 2));
  TEST_ASSERT_EQUAL_FLOAT(9.0f, path[0]);
  TEST_ASSERT_EQUAL_FLOAT(9.0f, path[1]);
}

void test_ar_matches_the_python_reference() {
  // Coefficients and expected values computed with the Python implementation
  // (inference.ar_forecast); guards against the two drifting apart.
  const float lags[5] = {-0.12230819f, 0.23357538f, 0.33726902f, 0.31999552f, 0.19328884f};
  ArPredictor ar(lags, 5, -0.00043611867f, 0.0f);
  const float history[7] = {600, 610, 621, 633, 646, 660, 675};
  const float expected[5] = {686.7856f, 700.0485f, 713.2305f, 726.1966f, 738.8331f};
  float path[5];
  TEST_ASSERT_TRUE(ar.predict(history, 7, 0.0f, path, 5));
  for (int i = 0; i < 5; ++i) {
    TEST_ASSERT_FLOAT_WITHIN(0.01f, expected[i], path[i]);
  }
}

void test_ar_exogenous_input_adds_a_constant_drive() {
  const float lags[1] = {0.0f};
  ArPredictor ar(lags, 1, 0.0f, 2.5f);
  const float history[2] = {700.0f, 700.0f};
  float path[2];
  TEST_ASSERT_TRUE(ar.predict(history, 2, 1.0f, path, 2));
  TEST_ASSERT_EQUAL_FLOAT(702.5f, path[0]);
  TEST_ASSERT_EQUAL_FLOAT(705.0f, path[1]);
}

void test_ar_needs_order_plus_one_points() {
  const float lags[3] = {0.1f, 0.1f, 0.1f};
  ArPredictor ar(lags, 3, 0.0f, 0.0f);
  const float history[3] = {1, 2, 3};
  float path[1];
  TEST_ASSERT_FALSE(ar.predict(history, 3, 0.0f, path, 1));
}

void test_series_averages_each_block_of_samples() {
  DecimatedSeries<4> series(3);
  TEST_ASSERT_FALSE(series.add(10.0f));
  TEST_ASSERT_FALSE(series.add(20.0f));
  TEST_ASSERT_TRUE(series.add(30.0f));
  series.add(40.0f);
  series.add(NAN);          // one missing sample out of three is tolerated
  TEST_ASSERT_TRUE(series.add(60.0f));

  float points[4];
  TEST_ASSERT_EQUAL(2, series.copyTo(points));
  TEST_ASSERT_EQUAL_FLOAT(20.0f, points[0]);
  TEST_ASSERT_EQUAL_FLOAT(50.0f, points[1]);
}

void test_series_restarts_after_a_gap() {
  DecimatedSeries<4> series(4);
  for (int i = 0; i < 8; ++i) {
    series.add(100.0f);
  }
  TEST_ASSERT_EQUAL(2, series.size());
  // Three of four samples missing: the point is unusable and history is dropped.
  series.add(100.0f);
  series.add(NAN);
  series.add(NAN);
  TEST_ASSERT_FALSE(series.add(NAN));
  TEST_ASSERT_EQUAL(0, series.size());
}

void test_early_warning_reports_the_first_crossing() {
  const float path[5] = {960, 980, 1000, 1020, 1040};
  const EarlyWarning warning = evaluateEarlyWarning(940.0f, path, 5, 1000.0f, 1);
  TEST_ASSERT_TRUE(warning.active);
  TEST_ASSERT_EQUAL(3, warning.minutesToLimit);
}

void test_early_warning_is_silent_when_not_needed() {
  const float flat[3] = {950, 955, 960};
  TEST_ASSERT_FALSE(evaluateEarlyWarning(940.0f, flat, 3, 1000.0f, 1).active);

  const float rising[3] = {1100, 1200, 1300};
  // Already above the limit: the ordinary threshold alert is in charge.
  TEST_ASSERT_FALSE(evaluateEarlyWarning(1050.0f, rising, 3, 1000.0f, 1).active);
  // No limit left above the current value.
  TEST_ASSERT_FALSE(evaluateEarlyWarning(2500.0f, rising, 3, NAN, 1).active);
}

void test_next_limit_above() {
  const float limits[3] = {1000, 1500, 2000};
  TEST_ASSERT_EQUAL_FLOAT(1000.0f, nextLimitAbove(700.0f, limits, 3));
  TEST_ASSERT_EQUAL_FLOAT(1500.0f, nextLimitAbove(1000.0f, limits, 3));
  TEST_ASSERT_TRUE(isnan(nextLimitAbove(2000.0f, limits, 3)));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_trend_continues_a_straight_line);
  RUN_TEST(test_trend_matches_the_python_reference);
  RUN_TEST(test_trend_needs_a_full_window);
  RUN_TEST(test_drift_matches_the_python_reference);
  RUN_TEST(test_drift_holds_a_flat_level);
  RUN_TEST(test_drift_uses_the_available_span_until_the_window_is_full);
  RUN_TEST(test_drift_needs_its_minimum_history);
  RUN_TEST(test_forecaster_with_the_drift_method);
  RUN_TEST(test_time_to_the_next_limit_beyond_the_forecast_path);
  RUN_TEST(test_time_to_limit_is_not_given_beyond_its_horizon);
  RUN_TEST(test_no_early_warning_for_a_limit_that_is_already_signalled);
  RUN_TEST(test_early_warning_waits_for_consecutive_confirmations);
  RUN_TEST(test_ar_with_unit_lag_repeats_the_last_step);
  RUN_TEST(test_ar_with_zero_coefficients_is_persistence);
  RUN_TEST(test_ar_matches_the_python_reference);
  RUN_TEST(test_ar_exogenous_input_adds_a_constant_drive);
  RUN_TEST(test_ar_needs_order_plus_one_points);
  RUN_TEST(test_series_averages_each_block_of_samples);
  RUN_TEST(test_series_restarts_after_a_gap);
  RUN_TEST(test_early_warning_reports_the_first_crossing);
  RUN_TEST(test_early_warning_is_silent_when_not_needed);
  RUN_TEST(test_next_limit_above);
  return UNITY_END();
}
