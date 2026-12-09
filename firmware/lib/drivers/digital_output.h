#pragma once

#include <Arduino.h>

// On/off output such as a relay channel. Many relay modules switch on with
// a low level: set `activeLow` for those. The output is off after begin().
class DigitalOutput {
 public:
  DigitalOutput(uint8_t pin, bool activeLow) : pin_(pin), activeLow_(activeLow) {}

  void begin() {
    // Set the level before enabling the driver so the relay does not click.
    digitalWrite(pin_, activeLow_ ? HIGH : LOW);
    pinMode(pin_, OUTPUT);
    digitalWrite(pin_, activeLow_ ? HIGH : LOW);
  }

  void set(bool on) {
    on_ = on;
    digitalWrite(pin_, (on != activeLow_) ? HIGH : LOW);
  }

  bool isOn() const { return on_; }

 private:
  uint8_t pin_;
  bool activeLow_;
  bool on_ = false;
};
