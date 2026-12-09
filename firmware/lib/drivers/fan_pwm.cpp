#include "fan_pwm.h"

#include <Arduino.h>

#include "fan_curve.h"

namespace {

constexpr uint32_t kPwmFrequencyHz = 25000;
constexpr uint8_t kPwmResolutionBits = 8;
constexpr uint32_t kPwmMaxDuty = (1u << kPwmResolutionBits) - 1;
constexpr uint32_t kPulsesPerRevolution = 2;

// One fan per device, so a single counter is enough.
volatile uint32_t tachPulses = 0;

void IRAM_ATTR onTachPulse() {
  tachPulses = tachPulses + 1;
}

}  // namespace

FanPwm::FanPwm(uint8_t pwmPin, uint8_t tachPin, bool invertedDrive, float minFraction)
    : pwmPin_(pwmPin),
      tachPin_(tachPin),
      invertedDrive_(invertedDrive),
      minFraction_(minFraction) {}

bool FanPwm::begin() {
  if (!ledcAttach(pwmPin_, kPwmFrequencyHz, kPwmResolutionBits)) {
    return false;
  }
  setSpeed(0.0f);

  pinMode(tachPin_, INPUT_PULLUP);
  attachInterrupt(digitalPinToInterrupt(tachPin_), onTachPulse, FALLING);
  lastRpmReadMs_ = millis();
  return true;
}

float FanPwm::setSpeed(float fraction) {
  speed_ = fanSpeedForCommand(fraction, minFraction_);

  const float drive = invertedDrive_ ? 1.0f - speed_ : speed_;
  ledcWrite(pwmPin_, static_cast<uint32_t>(drive * static_cast<float>(kPwmMaxDuty) + 0.5f));
  return speed_;
}

uint32_t FanPwm::readRpm() {
  const uint32_t now = millis();
  const uint32_t elapsedMs = now - lastRpmReadMs_;
  if (elapsedMs == 0) {
    return 0;
  }

  noInterrupts();
  const uint32_t pulses = tachPulses;
  tachPulses = 0;
  interrupts();
  lastRpmReadMs_ = now;

  return pulses * 60000u / (kPulsesPerRevolution * elapsedMs);
}
