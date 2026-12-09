#pragma once

#include <stdint.h>

// 4-wire PC fan: 25 kHz PWM speed input and open-collector tachometer
// (two pulses per revolution).
//
// The fan pulls its PWM input up to 5 V internally, so the ESP32 drives it
// through an NPN transistor, which inverts the signal: set `invertedDrive`.
class FanPwm {
 public:
  FanPwm(uint8_t pwmPin, uint8_t tachPin, bool invertedDrive, float minFraction);

  bool begin();

  // 0 stops the fan. Any other request is raised to the minimum speed at
  // which the fan runs reliably. Returns the speed actually applied.
  float setSpeed(float fraction);

  float speed() const { return speed_; }

  // Average speed since the previous call; 0 if the fan is not turning.
  uint32_t readRpm();

 private:
  uint8_t pwmPin_;
  uint8_t tachPin_;
  bool invertedDrive_;
  float minFraction_;
  float speed_ = 0.0f;
  uint32_t lastRpmReadMs_ = 0;
};
