#include "ui_controller.h"

void UiController::nextPage(uint32_t nowMs) {
  page_ = static_cast<UiPage>((static_cast<uint8_t>(page_) + 1) % kUiPageCount);
  lastKeyMs_ = nowMs;
  dirty_ = true;
}

void UiController::home() {
  if (page_ != UiPage::Co2) {
    page_ = UiPage::Co2;
    dirty_ = true;
  }
}

void UiController::onSnapshot(const UiSnapshot& snapshot) {
  if (snapshot.co2Level > lastLevel_ && snapshot.co2Level >= AlertLevel::Warning) {
    home();
  }
  lastLevel_ = snapshot.co2Level;
  dirty_ = true;
}

bool UiController::tick(uint32_t nowMs) {
  if (page_ != UiPage::Co2 && nowMs - lastKeyMs_ >= autoHomeMs_) {
    home();
  }
  if (nowMs - lastBlinkMs_ >= blinkPeriodMs_) {
    lastBlinkMs_ = nowMs;
    blinkOn_ = !blinkOn_;
    // Only the CO2 screen has blinking parts.
    if (page_ == UiPage::Co2) {
      dirty_ = true;
    }
  }
  const bool redraw = dirty_;
  dirty_ = false;
  return redraw;
}
