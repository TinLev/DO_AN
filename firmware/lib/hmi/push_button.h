#pragma once

#include <stdint.h>

// Debounces one push button from periodic readings of its pin. Pure logic:
// the caller reads the pin and supplies the time.
class PushButton {
 public:
  explicit PushButton(uint32_t debounceMs = 30) : debounceMs_(debounceMs) {}

  // `pressedNow` is the raw reading. Returns true once per press, at the
  // moment the button has been held down for the debounce time.
  bool update(bool pressedNow, uint32_t nowMs);

  bool isPressed() const { return stable_; }

 private:
  uint32_t debounceMs_;
  uint32_t changedAtMs_ = 0;
  bool lastRaw_ = false;
  bool stable_ = false;
};
