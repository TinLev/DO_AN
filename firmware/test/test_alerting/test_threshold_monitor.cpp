// Threshold monitor: the warm-up hold that keeps a (re)booting sensor from
// firing a false alert from its first, untrustworthy readings.
//
// setUp/tearDown and main() live in test_buzzer.cpp; this file only adds test
// functions and a runner the alerting suite's main() calls.

#include <unity.h>

#include "threshold_monitor.h"

namespace {

// Same limits as the firmware: notice 1000, warning 1500, critical 2000,
// hysteresis 100 ppm.
ThresholdMonitor makeCo2Monitor() {
  return ThresholdMonitor(1000.0f, 1500.0f, 2000.0f, 100.0f);
}

}  // namespace

void test_warmup_holds_level_normal_even_at_a_critical_value() {
  ThresholdMonitor monitor = makeCo2Monitor();
  // The spike that the 2026-11-21 reboot produced on the first sample.
  TEST_ASSERT_EQUAL(static_cast<int>(AlertLevel::Normal),
                    static_cast<int>(monitor.update(2592.0f, /*hold=*/true)));
  TEST_ASSERT_EQUAL(static_cast<int>(AlertLevel::Normal),
                    static_cast<int>(monitor.level()));
}

void test_warmup_hold_overrides_an_already_raised_level() {
  ThresholdMonitor monitor = makeCo2Monitor();
  monitor.update(1600.0f);  // reaches Warning before the hold
  TEST_ASSERT_EQUAL(static_cast<int>(AlertLevel::Warning),
                    static_cast<int>(monitor.level()));
  TEST_ASSERT_EQUAL(static_cast<int>(AlertLevel::Normal),
                    static_cast<int>(monitor.update(2592.0f, /*hold=*/true)));
}

void test_level_tracks_again_once_warmup_ends() {
  ThresholdMonitor monitor = makeCo2Monitor();
  monitor.update(2592.0f, /*hold=*/true);  // held at Normal during warm-up
  // Warm-up over: a genuinely high reading must now raise the alert.
  TEST_ASSERT_EQUAL(static_cast<int>(AlertLevel::Critical),
                    static_cast<int>(monitor.update(2100.0f, /*hold=*/false)));
  // And it falls back as the air clears (hysteresis keeps it at Notice at 950).
  TEST_ASSERT_EQUAL(static_cast<int>(AlertLevel::Notice),
                    static_cast<int>(monitor.update(950.0f)));
}

void run_threshold_monitor_tests() {
  RUN_TEST(test_warmup_holds_level_normal_even_at_a_critical_value);
  RUN_TEST(test_warmup_hold_overrides_an_already_raised_level);
  RUN_TEST(test_level_tracks_again_once_warmup_ends);
}
