#pragma once

#include <stdint.h>

#include "ui_pages.h"

// Decides which screen is shown and when it has to be redrawn. Pure logic.
//
//   button 1: next screen          button 2: back to the CO2 screen
// A secondary screen returns to the CO2 screen after `autoHomeMs` without a
// key press, and at once when the CO2 level rises to warning or above.
class UiController {
 public:
  explicit UiController(uint32_t autoHomeMs = 30000, uint32_t blinkPeriodMs = 500)
      : autoHomeMs_(autoHomeMs), blinkPeriodMs_(blinkPeriodMs) {}

  void nextPage(uint32_t nowMs);
  void home();

  // Call for every new snapshot.
  void onSnapshot(const UiSnapshot& snapshot);

  // Call regularly. Returns true when the screen has to be drawn again.
  bool tick(uint32_t nowMs);

  UiPage page() const { return page_; }
  bool blinkOn() const { return blinkOn_; }

 private:
  uint32_t autoHomeMs_;
  uint32_t blinkPeriodMs_;
  UiPage page_ = UiPage::Co2;
  uint32_t lastKeyMs_ = 0;
  uint32_t lastBlinkMs_ = 0;
  bool blinkOn_ = true;
  bool dirty_ = true;
  AlertLevel lastLevel_ = AlertLevel::Normal;
};
