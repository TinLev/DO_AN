#pragma once

#include <stdint.h>

#include "indexed_canvas.h"
#include "threshold_monitor.h"

// Everything the display shows, copied out of the processing task once per
// sample. A value that is not available is NaN.
struct UiSnapshot {
  float co2Ppm;               // filtered
  AlertLevel co2Level;
  float co2ForecastPpm;       // `forecastMinutes` ahead
  uint8_t forecastMinutes;
  bool warningActive;         // a limit is forecast to be reached
  uint16_t minutesToLimit;
  float warningLimitPpm;

  float temperatureC;
  float humidityPct;
  float pm25UgM3;             // filtered
  float tvocPpb;              // filtered
  AlertLevel vocLevel;

  float fanFraction;          // 0 to 1
  uint32_t fanRpm;
  bool purifierOn;
  bool humidityRelayOn;

  bool wifiUp;
  bool linkUp;                // session with the server
  uint32_t pendingRecords;    // stored, waiting to be uploaded
  uint32_t uptimeS;

  // Rough time until `etaLimitPpm` at the present drift; 0 = nothing to show.
  uint16_t etaMinutes;
  float etaLimitPpm;
};

enum class UiPage : uint8_t { Co2 = 0, Climate, Air, System };
constexpr uint8_t kUiPageCount = 4;

// Colour numbers used on the canvas, and their 16-bit panel colours.
namespace uicolor {
constexpr uint8_t kBackground = 0;
constexpr uint8_t kText = 1;
constexpr uint8_t kLabel = 2;
constexpr uint8_t kTrack = 3;
constexpr uint8_t kNormal = 4;
constexpr uint8_t kNotice = 5;
constexpr uint8_t kWarning = 6;
constexpr uint8_t kCritical = 7;
constexpr uint8_t kAccent = 8;
}  // namespace uicolor

extern const uint16_t kUiPalette[16];

uint8_t levelColor(AlertLevel level);

// Scale of the CO2 ring, in ppm.
constexpr float kCo2GaugeMinPpm = 400.0f;
constexpr float kCo2GaugeMaxPpm = 2000.0f;

// Position on the CO2 ring, 0 (empty) to 1 (full). NaN gives 0.
float co2GaugeFraction(float co2Ppm);

// Draws one complete screen. `blinkOn` alternates about twice a second; a
// warning is drawn only while it is true.
void renderPage(IndexedCanvas& canvas, UiPage page, const UiSnapshot& state, bool blinkOn);
