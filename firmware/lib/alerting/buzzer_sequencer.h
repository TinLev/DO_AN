#pragma once

#include <stdint.h>

#include "threshold_monitor.h"

struct BuzzerSettings {
  uint32_t beepMs;             // length of one beep
  uint32_t gapMs;              // silence between the beeps of one group
  uint32_t earlyWarningBeepMs; // the single long beep of an early warning
  uint32_t warningRepeatMs;    // the group is repeated this often at Warning
  uint32_t criticalRepeatMs;   // ... and this often at Critical
};

// Decides when the buzzer sounds. Pure logic: the caller passes the time and
// drives the pin with what tick() returns.
//
//   level rises to Notice     one beep
//   level rises to Warning    two beeps, repeated while the level lasts
//   level rises to Critical   three beeps, repeated faster
//   early warning begins      one long beep (only while the level is Normal)
//
// A falling level is silent. mute() silences the current episode: until the
// level rises above the one it was muted at, or returns to Normal.
class BuzzerSequencer {
 public:
  explicit BuzzerSequencer(const BuzzerSettings& settings) : settings_(settings) {}

  // `level` is the worst level of all monitored quantities.
  void onState(AlertLevel level, bool earlyWarning, uint32_t nowMs);
  void mute();
  // One short beep regardless of state, for the self-test and key clicks.
  void chirp(uint32_t nowMs);

  // True while the buzzer should sound. Call it every few tens of ms.
  bool tick(uint32_t nowMs);

  bool muted() const { return muted_; }

 private:
  void startGroup(uint8_t beeps, uint32_t beepMs, uint32_t nowMs);
  static uint8_t beepsFor(AlertLevel level);

  BuzzerSettings settings_;
  AlertLevel level_ = AlertLevel::Normal;
  AlertLevel mutedAt_ = AlertLevel::Normal;
  bool earlyWarning_ = false;
  bool muted_ = false;

  uint8_t groupBeeps_ = 0;     // 0 = no group in progress
  uint32_t groupBeepMs_ = 0;
  uint32_t groupStartMs_ = 0;
  uint32_t lastAlertGroupMs_ = 0;
};
