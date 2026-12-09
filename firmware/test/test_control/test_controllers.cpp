#include <math.h>

#include <unity.h>

#include "hysteresis_controller.h"
#include "pi_controller.h"
#include "threshold_monitor.h"

void setUp() {}
void tearDown() {}

void test_hysteresis_holds_its_state_inside_the_band() {
  HysteresisController controller(1000.0f, 900.0f);
  TEST_ASSERT_FALSE(controller.update(950.0f));
  TEST_ASSERT_TRUE(controller.update(1000.0f));
  TEST_ASSERT_TRUE(controller.update(950.0f));     // inside the band: stays on
  TEST_ASSERT_TRUE(controller.update(901.0f));
  TEST_ASSERT_FALSE(controller.update(900.0f));
  TEST_ASSERT_FALSE(controller.update(999.0f));    // inside the band: stays off
}

void test_hysteresis_does_not_chatter_on_noise_around_a_limit() {
  HysteresisController controller(1000.0f, 900.0f);
  int switches = 0;
  bool previous = false;
  for (int i = 0; i < 200; ++i) {
    const bool on = controller.update(1000.0f + ((i % 2 == 0) ? 20.0f : -20.0f));
    if (on != previous) {
      ++switches;
    }
    previous = on;
  }
  TEST_ASSERT_EQUAL(1, switches);
}

void test_pi_output_is_clamped() {
  PiController controller(0.005f, 4.0e-6f, 0.0f, 1.0f);
  TEST_ASSERT_EQUAL_FLOAT(1.0f, controller.update(5000.0f, 1.0f));
  TEST_ASSERT_EQUAL_FLOAT(0.0f, controller.update(-5000.0f, 1.0f));
}

void test_pi_proportional_and_integral_action() {
  PiController controller(0.01f, 0.001f, 0.0f, 1.0f);
  // First step: kp*e + ki*e*dt = 0.01*10 + 0.001*10*1 = 0.11
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.11f, controller.update(10.0f, 1.0f));
  // The integral keeps growing under a constant error.
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.12f, controller.update(10.0f, 1.0f));
  TEST_ASSERT_FLOAT_WITHIN(1e-6f, 0.13f, controller.update(10.0f, 1.0f));
}

void test_pi_does_not_wind_up_while_saturated() {
  PiController controller(0.001f, 0.001f, 0.0f, 1.0f);
  // A long period far above the set-point: the output saturates.
  for (int i = 0; i < 5000; ++i) {
    controller.update(2000.0f, 1.0f);
  }
  TEST_ASSERT_EQUAL_FLOAT(1.0f, controller.output());
  // Once the error reverses, the output must come off the limit at once
  // instead of first unwinding a huge integral.
  int steps = 0;
  while (controller.update(-200.0f, 1.0f) >= 1.0f && steps < 100) {
    ++steps;
  }
  TEST_ASSERT_TRUE(steps <= 1);
}

// Closed loop on the room model used for tuning (see control_sim.py):
// the PI controller must settle the CO2 at the set-point.
void test_pi_settles_the_simulated_room() {
  const float setpoint = 1000.0f;
  const float source = 2.0f * 0.013f / 90.0f * 1.0e6f;   // ppm per hour, two sleepers
  PiController controller(0.005f, 4.0e-6f, 0.0f, 1.0f);

  float co2 = 600.0f;
  float fan = 0.0f;
  float peak = 0.0f;
  for (int second = 0; second < 8 * 3600; ++second) {
    const float speed = (fan < 0.02f) ? 0.0f : (fan < 0.2f ? 0.2f : fan);
    const float airChanges = 0.3f + 0.7f * speed;
    co2 += (source - airChanges * (co2 - 420.0f)) / 3600.0f;
    fan = controller.update(co2 - setpoint, 1.0f);
    if (co2 > peak) {
      peak = co2;
    }
  }
  TEST_ASSERT_FLOAT_WITHIN(10.0f, setpoint, co2);
  TEST_ASSERT_TRUE(peak < 1100.0f);
  TEST_ASSERT_TRUE(fan > 0.25f && fan < 0.45f);
}

void test_alert_levels_rise_at_the_limit_and_fall_below_the_hysteresis() {
  ThresholdMonitor monitor(1000.0f, 1500.0f, 2000.0f, 50.0f);
  TEST_ASSERT_TRUE(monitor.update(999.0f) == AlertLevel::Normal);
  TEST_ASSERT_TRUE(monitor.update(1000.0f) == AlertLevel::Notice);
  TEST_ASSERT_TRUE(monitor.update(960.0f) == AlertLevel::Notice);    // within the hysteresis
  TEST_ASSERT_TRUE(monitor.update(949.0f) == AlertLevel::Normal);
  // A jump across several limits lands on the right level directly.
  TEST_ASSERT_TRUE(monitor.update(2100.0f) == AlertLevel::Critical);
  TEST_ASSERT_TRUE(monitor.update(1960.0f) == AlertLevel::Critical);
  TEST_ASSERT_TRUE(monitor.update(1400.0f) == AlertLevel::Notice);
  TEST_ASSERT_EQUAL_STRING("notice", toString(monitor.level()));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_hysteresis_holds_its_state_inside_the_band);
  RUN_TEST(test_hysteresis_does_not_chatter_on_noise_around_a_limit);
  RUN_TEST(test_pi_output_is_clamped);
  RUN_TEST(test_pi_proportional_and_integral_action);
  RUN_TEST(test_pi_does_not_wind_up_while_saturated);
  RUN_TEST(test_pi_settles_the_simulated_room);
  RUN_TEST(test_alert_levels_rise_at_the_limit_and_fall_below_the_hysteresis);
  return UNITY_END();
}
