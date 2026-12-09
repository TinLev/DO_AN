// Buzzer patterns: what sounds when an alert level changes, how it repeats
// and how it is silenced.

#include <unity.h>

#include "buzzer_sequencer.h"

void setUp() {}
void tearDown() {}

namespace {

const BuzzerSettings kSettings = {150, 150, 600, 60000, 15000};
constexpr uint32_t kStepMs = 10;

struct Heard {
  int beeps = 0;
  uint32_t soundingMs = 0;
};

// Runs the sequencer from `fromMs` to `toMs` and counts what was heard.
Heard listen(BuzzerSequencer& buzzer, uint32_t fromMs, uint32_t toMs) {
  Heard heard;
  bool previous = false;
  for (uint32_t now = fromMs; now < toMs; now += kStepMs) {
    const bool on = buzzer.tick(now);
    if (on && !previous) {
      ++heard.beeps;
    }
    if (on) {
      heard.soundingMs += kStepMs;
    }
    previous = on;
  }
  return heard;
}

}  // namespace

void test_silent_while_everything_is_normal() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Normal, false, 0);
  TEST_ASSERT_EQUAL(0, listen(buzzer, 0, 120000).beeps);
}

void test_one_beep_on_reaching_notice_and_no_repeat() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Notice, false, 1000);
  const Heard heard = listen(buzzer, 1000, 200000);
  TEST_ASSERT_EQUAL(1, heard.beeps);
  TEST_ASSERT_EQUAL_UINT32(150, heard.soundingMs);
}

void test_two_beeps_at_warning_repeated_every_minute() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Warning, false, 0);
  TEST_ASSERT_EQUAL(2, listen(buzzer, 0, 5000).beeps);
  TEST_ASSERT_EQUAL(0, listen(buzzer, 5000, 59000).beeps);
  TEST_ASSERT_EQUAL(2, listen(buzzer, 59000, 65000).beeps);
  TEST_ASSERT_EQUAL(2, listen(buzzer, 65000, 125000).beeps);
}

void test_three_beeps_at_critical_repeated_faster() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Critical, false, 0);
  TEST_ASSERT_EQUAL(3, listen(buzzer, 0, 5000).beeps);
  // Again at 15, 30 and 45 s.
  TEST_ASSERT_EQUAL(9, listen(buzzer, 5000, 50000).beeps);
}

void test_falling_level_is_silent_and_stops_the_repeat() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Warning, false, 0);
  listen(buzzer, 0, 5000);
  buzzer.onState(AlertLevel::Notice, false, 5000);
  TEST_ASSERT_EQUAL(0, listen(buzzer, 5000, 200000).beeps);
}

void test_early_warning_gives_one_long_beep_once() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Normal, true, 0);
  const Heard heard = listen(buzzer, 0, 5000);
  TEST_ASSERT_EQUAL(1, heard.beeps);
  TEST_ASSERT_EQUAL_UINT32(600, heard.soundingMs);
  // Still active a minute later: not announced again.
  buzzer.onState(AlertLevel::Normal, true, 60000);
  TEST_ASSERT_EQUAL(0, listen(buzzer, 60000, 120000).beeps);
}

void test_early_warning_is_not_announced_above_normal() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Notice, false, 0);
  listen(buzzer, 0, 5000);
  buzzer.onState(AlertLevel::Notice, true, 5000);
  TEST_ASSERT_EQUAL(0, listen(buzzer, 5000, 20000).beeps);
}

void test_mute_silences_until_the_level_rises_further() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Warning, false, 0);
  listen(buzzer, 0, 100);
  buzzer.mute();
  TEST_ASSERT_TRUE(buzzer.muted());
  // Cut off at once and no repeats.
  TEST_ASSERT_EQUAL(0, listen(buzzer, 100, 300000).beeps);

  // Dropping and coming back to the same level stays silent.
  buzzer.onState(AlertLevel::Notice, false, 300000);
  buzzer.onState(AlertLevel::Warning, false, 310000);
  TEST_ASSERT_EQUAL(0, listen(buzzer, 310000, 400000).beeps);

  // A worse level is announced again.
  buzzer.onState(AlertLevel::Critical, false, 400000);
  TEST_ASSERT_FALSE(buzzer.muted());
  TEST_ASSERT_EQUAL(3, listen(buzzer, 400000, 405000).beeps);
}

void test_chirp_sounds_once_even_when_muted() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Warning, false, 0);
  buzzer.mute();
  buzzer.chirp(1000);
  TEST_ASSERT_EQUAL(1, listen(buzzer, 1000, 5000).beeps);
}

// Keys also mute, and they are pressed all the time to change screens.
void test_a_key_press_while_normal_does_not_hide_a_later_warning() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Normal, false, 0);
  buzzer.mute();
  TEST_ASSERT_FALSE(buzzer.muted());
  buzzer.onState(AlertLevel::Normal, true, 1000);
  TEST_ASSERT_EQUAL(1, listen(buzzer, 1000, 5000).beeps);
  buzzer.onState(AlertLevel::Notice, true, 5000);
  TEST_ASSERT_EQUAL(1, listen(buzzer, 5000, 9000).beeps);
}

void test_a_mute_ends_when_the_air_is_back_to_normal() {
  BuzzerSequencer buzzer(kSettings);
  buzzer.onState(AlertLevel::Warning, false, 0);
  buzzer.mute();
  buzzer.onState(AlertLevel::Normal, false, 10000);
  TEST_ASSERT_FALSE(buzzer.muted());
  buzzer.onState(AlertLevel::Notice, false, 20000);
  TEST_ASSERT_EQUAL(1, listen(buzzer, 20000, 25000).beeps);
}

void test_time_wraparound_does_not_break_the_repeat() {
  BuzzerSequencer buzzer(kSettings);
  const uint32_t start = 0xFFFFFFFFu - 20000u;
  buzzer.onState(AlertLevel::Warning, false, start);
  int beeps = 0;
  bool previous = false;
  // 90 s across the 32-bit roll-over: groups at 0 s and 60 s.
  for (uint32_t offset = 0; offset < 90000; offset += kStepMs) {
    const bool on = buzzer.tick(start + offset);
    if (on && !previous) {
      ++beeps;
    }
    previous = on;
  }
  TEST_ASSERT_EQUAL(4, beeps);
}

// Defined in test_threshold_monitor.cpp (same alerting suite).
extern void run_threshold_monitor_tests();

int main(int, char**) {
  UNITY_BEGIN();
  run_threshold_monitor_tests();
  RUN_TEST(test_silent_while_everything_is_normal);
  RUN_TEST(test_one_beep_on_reaching_notice_and_no_repeat);
  RUN_TEST(test_two_beeps_at_warning_repeated_every_minute);
  RUN_TEST(test_three_beeps_at_critical_repeated_faster);
  RUN_TEST(test_falling_level_is_silent_and_stops_the_repeat);
  RUN_TEST(test_early_warning_gives_one_long_beep_once);
  RUN_TEST(test_early_warning_is_not_announced_above_normal);
  RUN_TEST(test_mute_silences_until_the_level_rises_further);
  RUN_TEST(test_chirp_sounds_once_even_when_muted);
  RUN_TEST(test_a_key_press_while_normal_does_not_hide_a_later_warning);
  RUN_TEST(test_a_mute_ends_when_the_air_is_back_to_normal);
  RUN_TEST(test_time_wraparound_does_not_break_the_repeat);
  return UNITY_END();
}
