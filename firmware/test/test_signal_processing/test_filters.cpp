#include <math.h>

#include <unity.h>

#include "fir_filter.h"
#include "iir_filter.h"
#include "kalman_filter.h"
#include "median_filter.h"
#include "ring_buffer.h"
#include "slew_rate_limiter.h"

void setUp() {}
void tearDown() {}

void test_ring_buffer_overwrites_oldest() {
  RingBuffer<int, 3> buffer;
  TEST_ASSERT_EQUAL(0, buffer.size());
  for (int i = 1; i <= 5; ++i) {
    buffer.push(i);
  }
  TEST_ASSERT_TRUE(buffer.full());
  TEST_ASSERT_EQUAL(3, buffer[0]);
  TEST_ASSERT_EQUAL(5, buffer[2]);
  buffer.clear();
  TEST_ASSERT_EQUAL(0, buffer.size());
}

void test_median_removes_an_isolated_impulse() {
  MedianFilter<5> filter;
  const float input[] = {10, 10, 10, 10, 10, 500, 10, 10, 10, 10};
  for (float sample : input) {
    TEST_ASSERT_EQUAL_FLOAT(10.0f, filter.update(sample));
  }
}

void test_median_follows_a_step_after_half_a_window() {
  MedianFilter<5> filter;
  for (int i = 0; i < 5; ++i) {
    filter.update(0.0f);
  }
  TEST_ASSERT_EQUAL_FLOAT(0.0f, filter.update(100.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, filter.update(100.0f));
  TEST_ASSERT_EQUAL_FLOAT(100.0f, filter.update(100.0f));
}

void test_median_of_a_partly_filled_window() {
  MedianFilter<5> filter;
  TEST_ASSERT_EQUAL_FLOAT(4.0f, filter.update(4.0f));
  TEST_ASSERT_EQUAL_FLOAT(5.0f, filter.update(6.0f));   // mean of the two middle values
  TEST_ASSERT_EQUAL_FLOAT(6.0f, filter.update(9.0f));
}

void test_low_pass_starts_at_first_sample_and_follows_the_step_law() {
  const float alpha = 0.2f;
  FirstOrderLowPass filter(alpha);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, filter.update(0.0f));
  float expected = 0.0f;
  for (int n = 1; n <= 30; ++n) {
    expected = 1.0f - powf(1.0f - alpha, static_cast<float>(n));
    TEST_ASSERT_FLOAT_WITHIN(1e-5f, expected, filter.update(1.0f));
  }
  TEST_ASSERT_TRUE(expected > 0.99f);
}

void test_low_pass_alpha_for_cutoff() {
  // 1 - exp(-2*pi*fc/fs); for fc/fs = 0.02 this is 0.118.
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 0.118f, FirstOrderLowPass::alphaForCutoff(0.02f, 1.0f));
}

void test_fir_moving_average() {
  const float taps[4] = {0.25f, 0.25f, 0.25f, 0.25f};
  FirFilter<4> filter(taps);
  // While filling, the gain is renormalised: a constant comes out unchanged.
  TEST_ASSERT_EQUAL_FLOAT(8.0f, filter.update(8.0f));
  TEST_ASSERT_EQUAL_FLOAT(8.0f, filter.update(8.0f));
  filter.update(8.0f);
  filter.update(8.0f);
  // Full window 8, 8, 8, 12 -> mean 9.
  TEST_ASSERT_EQUAL_FLOAT(9.0f, filter.update(12.0f));
}

void test_fir_impulse_response_is_the_taps() {
  const float taps[3] = {0.5f, 0.3f, 0.2f};
  FirFilter<3> filter(taps);
  for (int i = 0; i < 3; ++i) {
    filter.update(0.0f);
  }
  TEST_ASSERT_EQUAL_FLOAT(0.5f, filter.update(1.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.3f, filter.update(0.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.2f, filter.update(0.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, filter.update(0.0f));
}

void test_kalman_gain_converges_to_the_steady_state_value() {
  const float q = 4.0f;
  const float r = 225.0f;
  ScalarKalmanFilter filter(q, r);
  for (int i = 0; i < 200; ++i) {
    filter.update(600.0f);
  }
  // P- = (q + sqrt(q^2 + 4qr)) / 2,  K = P- / (P- + r)
  const float prior = (q + sqrtf(q * q + 4.0f * q * r)) / 2.0f;
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, prior / (prior + r), filter.gain());
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 600.0f, filter.estimate());
}

void test_kalman_first_sample_initialises_the_estimate() {
  ScalarKalmanFilter filter(4.0f, 225.0f);
  TEST_ASSERT_EQUAL_FLOAT(873.0f, filter.update(873.0f));
}

void test_kalman_reduces_noise_and_tracks_the_level() {
  ScalarKalmanFilter filter(4.0f, 225.0f);
  // Deterministic +/-15 ppm alternating noise around 1000 ppm.
  float worst = 0.0f;
  for (int i = 0; i < 400; ++i) {
    const float estimate = filter.update(1000.0f + ((i % 2 == 0) ? 15.0f : -15.0f));
    if (i > 100) {
      const float error = fabsf(estimate - 1000.0f);
      if (error > worst) {
        worst = error;
      }
    }
  }
  TEST_ASSERT_TRUE(worst < 3.0f);
}

void test_slew_limiter_passes_slow_changes_unaltered() {
  SlewRateLimiter limiter(1.0f, 2.0f);
  // A room filling up: 0.25 ppm per second, well inside the limits.
  for (int second = 0; second < 600; ++second) {
    const float level = 500.0f + 0.25f * static_cast<float>(second);
    TEST_ASSERT_EQUAL_FLOAT(level, limiter.update(level, 1.0f));
  }
}

void test_slew_limiter_rejects_a_breath_plume() {
  SlewRateLimiter limiter(1.0f, 2.0f);
  for (int second = 0; second < 60; ++second) {
    limiter.update(450.0f, 1.0f);
  }
  // Shape taken from the first recorded night: up to 2500 ppm for 40 s.
  float peak = 0.0f;
  for (int second = 0; second < 40; ++second) {
    const float output = limiter.update(2500.0f, 1.0f);
    if (output > peak) {
      peak = output;
    }
  }
  TEST_ASSERT_EQUAL_FLOAT(490.0f, peak);          // 40 s at 1 ppm/s
  // Back to the room level within 20 s at 2 ppm/s.
  float output = 0.0f;
  for (int second = 0; second < 20; ++second) {
    output = limiter.update(450.0f, 1.0f);
  }
  TEST_ASSERT_EQUAL_FLOAT(450.0f, output);
}

void test_slew_limiter_is_asymmetric_and_scales_with_the_time_step() {
  SlewRateLimiter limiter(1.0f, 2.0f);
  limiter.update(1000.0f, 1.0f);
  TEST_ASSERT_EQUAL_FLOAT(1005.0f, limiter.update(2000.0f, 5.0f));   // +1 ppm/s for 5 s
  TEST_ASSERT_EQUAL_FLOAT(995.0f, limiter.update(0.0f, 5.0f));       // -2 ppm/s for 5 s
  limiter.reset();
  TEST_ASSERT_EQUAL_FLOAT(300.0f, limiter.update(300.0f, 1.0f));     // re-primed
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_slew_limiter_passes_slow_changes_unaltered);
  RUN_TEST(test_slew_limiter_rejects_a_breath_plume);
  RUN_TEST(test_slew_limiter_is_asymmetric_and_scales_with_the_time_step);
  RUN_TEST(test_ring_buffer_overwrites_oldest);
  RUN_TEST(test_median_removes_an_isolated_impulse);
  RUN_TEST(test_median_follows_a_step_after_half_a_window);
  RUN_TEST(test_median_of_a_partly_filled_window);
  RUN_TEST(test_low_pass_starts_at_first_sample_and_follows_the_step_law);
  RUN_TEST(test_low_pass_alpha_for_cutoff);
  RUN_TEST(test_fir_moving_average);
  RUN_TEST(test_fir_impulse_response_is_the_taps);
  RUN_TEST(test_kalman_gain_converges_to_the_steady_state_value);
  RUN_TEST(test_kalman_first_sample_initialises_the_estimate);
  RUN_TEST(test_kalman_reduces_noise_and_tracks_the_level);
  return UNITY_END();
}
