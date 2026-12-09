#include "buzzer_sequencer.h"

uint8_t BuzzerSequencer::beepsFor(AlertLevel level) {
  return static_cast<uint8_t>(level);   // Notice 1, Warning 2, Critical 3
}

void BuzzerSequencer::startGroup(uint8_t beeps, uint32_t beepMs, uint32_t nowMs) {
  groupBeeps_ = beeps;
  groupBeepMs_ = beepMs;
  groupStartMs_ = nowMs;
}

void BuzzerSequencer::onState(AlertLevel level, bool earlyWarning, uint32_t nowMs) {
  const bool rose = level > level_;
  const bool warningBegan = earlyWarning && !earlyWarning_;
  level_ = level;
  earlyWarning_ = earlyWarning;

  // A mute lasts for one episode: it ends when the level rises further or
  // when everything is back to normal.
  if (muted_ && (level > mutedAt_ || level == AlertLevel::Normal)) {
    muted_ = false;
  }
  if (muted_) {
    return;
  }
  if (rose) {
    startGroup(beepsFor(level), settings_.beepMs, nowMs);
    lastAlertGroupMs_ = nowMs;
  } else if (warningBegan && level == AlertLevel::Normal) {
    startGroup(1, settings_.earlyWarningBeepMs, nowMs);
  }
}

void BuzzerSequencer::mute() {
  groupBeeps_ = 0;
  // With nothing to silence there is no episode to mute; a later early
  // warning or alert must still be heard.
  if (level_ > AlertLevel::Normal) {
    muted_ = true;
    mutedAt_ = level_;
  }
}

void BuzzerSequencer::chirp(uint32_t nowMs) {
  startGroup(1, settings_.beepMs, nowMs);
}

bool BuzzerSequencer::tick(uint32_t nowMs) {
  if (groupBeeps_ == 0 && !muted_ && level_ >= AlertLevel::Warning) {
    const uint32_t repeat = level_ == AlertLevel::Critical ? settings_.criticalRepeatMs
                                                           : settings_.warningRepeatMs;
    if (nowMs - lastAlertGroupMs_ >= repeat) {
      startGroup(beepsFor(level_), settings_.beepMs, nowMs);
      lastAlertGroupMs_ = nowMs;
    }
  }
  if (groupBeeps_ == 0) {
    return false;
  }

  const uint32_t elapsed = nowMs - groupStartMs_;
  const uint32_t slot = groupBeepMs_ + settings_.gapMs;
  if (elapsed / slot >= groupBeeps_) {
    groupBeeps_ = 0;
    return false;
  }
  return elapsed % slot < groupBeepMs_;
}
