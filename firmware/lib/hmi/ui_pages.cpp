#include "ui_pages.h"

#include <math.h>
#include <stdio.h>

namespace {

constexpr int kCentre = IndexedCanvas::kSize / 2;
constexpr int kRingOuter = 118;
constexpr int kRingInner = 105;
constexpr float kGaugeStartDeg = -135.0f;
constexpr float kGaugeSweepDeg = 270.0f;

constexpr uint16_t rgb(uint8_t r, uint8_t g, uint8_t b) {
  return static_cast<uint16_t>(((r & 0xF8) << 8) | ((g & 0xFC) << 3) | (b >> 3));
}

void formatValue(char* out, size_t capacity, float value, int decimals) {
  if (isnan(value)) {
    snprintf(out, capacity, "--");
  } else {
    snprintf(out, capacity, "%.*f", decimals, static_cast<double>(value));
  }
}

// Thin ring around the secondary screens, and the row of page marks.
void drawFrame(IndexedCanvas& canvas, UiPage page) {
  canvas.fillRing(kCentre, kCentre, kRingOuter - 3, kRingOuter, 0.0f, 360.0f, uicolor::kTrack);
  const int spacing = 14;
  const int first = kCentre - spacing * (kUiPageCount - 1) / 2;
  for (uint8_t i = 0; i < kUiPageCount; ++i) {
    const bool current = i == static_cast<uint8_t>(page);
    canvas.fillCircle(first + spacing * i, 218, current ? 4 : 2,
                      current ? uicolor::kText : uicolor::kLabel);
  }
}

// A label with a large value and its unit underneath, centred on the screen.
void drawReading(IndexedCanvas& canvas, int labelBaseline, const char* label, const char* value,
                 const char* unit, uint8_t valueColor) {
  canvas.drawTextCentered(kCentre, labelBaseline, kUiFontSmall, label, uicolor::kLabel);
  const int valueWidth = IndexedCanvas::textWidth(kUiFontLarge, value);
  const int unitWidth = IndexedCanvas::textWidth(kUiFontSmall, unit);
  const int gap = 6;
  const int left = kCentre - (valueWidth + gap + unitWidth) / 2;
  const int baseline = labelBaseline + 30;
  canvas.drawText(left, baseline, kUiFontLarge, value, valueColor);
  canvas.drawText(left + valueWidth + gap, baseline, kUiFontSmall, unit, uicolor::kLabel);
}

void drawCo2Page(IndexedCanvas& canvas, const UiSnapshot& s, bool blinkOn) {
  const uint8_t color = levelColor(s.co2Level);
  const bool alarm = s.co2Level >= AlertLevel::Warning;

  canvas.fillRing(kCentre, kCentre, kRingInner, kRingOuter, kGaugeStartDeg,
                  kGaugeStartDeg + kGaugeSweepDeg, uicolor::kTrack);
  // At warning level and above the ring flashes.
  if (!alarm || blinkOn) {
    canvas.fillRing(kCentre, kCentre, kRingInner, kRingOuter, kGaugeStartDeg,
                    kGaugeStartDeg + kGaugeSweepDeg * co2GaugeFraction(s.co2Ppm), color);
  }

  // Link to the server: filled dot = connected.
  canvas.fillCircle(kCentre, 34, 4, s.linkUp ? uicolor::kAccent : uicolor::kTrack);

  canvas.drawTextCentered(kCentre, 66, kUiFontSmall, "CO2", uicolor::kLabel);

  char text[32];
  if (isnan(s.co2Ppm)) {
    snprintf(text, sizeof(text), "---");
  } else {
    snprintf(text, sizeof(text), "%.0f", static_cast<double>(s.co2Ppm));
  }
  canvas.drawTextCentered(kCentre, 126, kUiFontHuge, text, color);
  canvas.drawTextCentered(kCentre, 148, kUiFontSmall, "ppm", uicolor::kLabel);

  if (!isnan(s.co2ForecastPpm)) {
    snprintf(text, sizeof(text), "+%u phút: %.0f", static_cast<unsigned>(s.forecastMinutes),
             static_cast<double>(s.co2ForecastPpm));
    canvas.drawTextCentered(kCentre, 176, kUiFontSmall, text, uicolor::kText);
  } else {
    canvas.drawTextCentered(kCentre, 176, kUiFontSmall, "chờ dự báo", uicolor::kLabel);
  }

  if (s.warningActive && blinkOn) {
    snprintf(text, sizeof(text), "%.0f sau %u phút", static_cast<double>(s.warningLimitPpm),
             static_cast<unsigned>(s.minutesToLimit));
    canvas.drawTextCentered(kCentre, 200, kUiFontSmall, text, uicolor::kWarning);
  } else if (!s.warningActive && s.etaMinutes > 0) {
    // Further ahead than the warning: steady and in the label colour,
    // because it is an estimate, not an alarm.
    if (s.etaMinutes >= 60) {
      snprintf(text, sizeof(text), "%.0f sau %u h %02u", static_cast<double>(s.etaLimitPpm),
               static_cast<unsigned>(s.etaMinutes / 60), static_cast<unsigned>(s.etaMinutes % 60));
    } else {
      snprintf(text, sizeof(text), "%.0f sau %u phút", static_cast<double>(s.etaLimitPpm),
               static_cast<unsigned>(s.etaMinutes));
    }
    canvas.drawTextCentered(kCentre, 200, kUiFontSmall, text, uicolor::kLabel);
  }
}

void drawClimatePage(IndexedCanvas& canvas, const UiSnapshot& s) {
  drawFrame(canvas, UiPage::Climate);
  char value[16];
  formatValue(value, sizeof(value), s.temperatureC, 1);
  drawReading(canvas, 72, "Nhiệt độ", value, "°C", uicolor::kText);
  formatValue(value, sizeof(value), s.humidityPct, 0);
  drawReading(canvas, 142, "Độ ẩm", value, "%", uicolor::kText);
}

void drawAirPage(IndexedCanvas& canvas, const UiSnapshot& s) {
  drawFrame(canvas, UiPage::Air);
  char value[16];
  formatValue(value, sizeof(value), s.pm25UgM3, 0);
  drawReading(canvas, 72, "Bụi mịn PM2.5", value, "µg/m³", uicolor::kText);
  formatValue(value, sizeof(value), s.tvocPpb, 0);
  drawReading(canvas, 142, "Hơi hữu cơ TVOC", value, "ppb",
              isnan(s.tvocPpb) ? uicolor::kText : levelColor(s.vocLevel));
}

void drawSystemPage(IndexedCanvas& canvas, const UiSnapshot& s) {
  drawFrame(canvas, UiPage::System);
  char line[40];
  int baseline = 56;
  const int step = 25;

  snprintf(line, sizeof(line), "WiFi: %s", s.wifiUp ? "có" : "mất");
  canvas.drawTextCentered(kCentre, baseline, kUiFontSmall, line,
                          s.wifiUp ? uicolor::kText : uicolor::kWarning);
  baseline += step;

  snprintf(line, sizeof(line), "Máy chủ: %s", s.linkUp ? "đã nối" : "mất");
  canvas.drawTextCentered(kCentre, baseline, kUiFontSmall, line,
                          s.linkUp ? uicolor::kText : uicolor::kWarning);
  baseline += step;

  snprintf(line, sizeof(line), "Chờ gửi: %lu", static_cast<unsigned long>(s.pendingRecords));
  canvas.drawTextCentered(kCentre, baseline, kUiFontSmall, line, uicolor::kText);
  baseline += step;

  snprintf(line, sizeof(line), "Quạt: %.0f %%  %lu v/p", static_cast<double>(100.0f * s.fanFraction),
           static_cast<unsigned long>(s.fanRpm));
  canvas.drawTextCentered(kCentre, baseline, kUiFontSmall, line, uicolor::kText);
  baseline += step;

  snprintf(line, sizeof(line), "Lọc: %s  Hút ẩm: %s", s.purifierOn ? "bật" : "tắt",
           s.humidityRelayOn ? "bật" : "tắt");
  canvas.drawTextCentered(kCentre, baseline, kUiFontSmall, line, uicolor::kText);
  baseline += step;

  snprintf(line, sizeof(line), "Chạy: %lu h %02lu", static_cast<unsigned long>(s.uptimeS / 3600),
           static_cast<unsigned long>((s.uptimeS / 60) % 60));
  canvas.drawTextCentered(kCentre, baseline, kUiFontSmall, line, uicolor::kLabel);
}

}  // namespace

const uint16_t kUiPalette[16] = {
    rgb(0, 0, 0),        // background
    rgb(255, 255, 255),  // text
    rgb(150, 156, 165),  // label
    rgb(48, 52, 60),     // track
    rgb(46, 204, 113),   // normal
    rgb(241, 196, 15),   // notice
    rgb(243, 126, 34),   // warning
    rgb(231, 60, 50),    // critical
    rgb(64, 156, 255),   // accent
    0, 0, 0, 0, 0, 0, 0,
};

uint8_t levelColor(AlertLevel level) {
  switch (level) {
    case AlertLevel::Notice:
      return uicolor::kNotice;
    case AlertLevel::Warning:
      return uicolor::kWarning;
    case AlertLevel::Critical:
      return uicolor::kCritical;
    case AlertLevel::Normal:
    default:
      return uicolor::kNormal;
  }
}

float co2GaugeFraction(float co2Ppm) {
  if (isnan(co2Ppm)) {
    return 0.0f;
  }
  const float fraction = (co2Ppm - kCo2GaugeMinPpm) / (kCo2GaugeMaxPpm - kCo2GaugeMinPpm);
  if (fraction < 0.0f) {
    return 0.0f;
  }
  return fraction > 1.0f ? 1.0f : fraction;
}

void renderPage(IndexedCanvas& canvas, UiPage page, const UiSnapshot& state, bool blinkOn) {
  canvas.clear(uicolor::kBackground);
  switch (page) {
    case UiPage::Climate:
      drawClimatePage(canvas, state);
      break;
    case UiPage::Air:
      drawAirPage(canvas, state);
      break;
    case UiPage::System:
      drawSystemPage(canvas, state);
      break;
    case UiPage::Co2:
    default:
      drawCo2Page(canvas, state, blinkOn);
      break;
  }
}
