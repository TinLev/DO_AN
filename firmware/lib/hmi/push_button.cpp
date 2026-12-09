#include "push_button.h"

bool PushButton::update(bool pressedNow, uint32_t nowMs) {
  if (pressedNow != lastRaw_) {
    lastRaw_ = pressedNow;
    changedAtMs_ = nowMs;
    return false;
  }
  if (pressedNow == stable_ || nowMs - changedAtMs_ < debounceMs_) {
    return false;
  }
  stable_ = pressedNow;
  return stable_;
}
