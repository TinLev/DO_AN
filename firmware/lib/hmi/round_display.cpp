#include "round_display.h"

#if defined(ARDUINO)

#include <Adafruit_GC9A01A.h>
#include <Arduino.h>
#include <SPI.h>

namespace {

SPIClass panelBus(FSPI);
Adafruit_GC9A01A* panel = nullptr;

}  // namespace

namespace rounddisplay {

void begin(const RoundDisplayPins& pins, uint32_t spiHz) {
  panelBus.begin(pins.sck, -1, pins.mosi, pins.cs);
  static Adafruit_GC9A01A instance(&panelBus, pins.dc, pins.cs, pins.reset);
  panel = &instance;
  panel->begin(spiHz);
  panel->setRotation(0);
  panel->fillScreen(0);
  if (pins.backlight >= 0) {
    pinMode(pins.backlight, OUTPUT);
    digitalWrite(pins.backlight, HIGH);
  }
}

void show(const IndexedCanvas& canvas, const uint16_t* palette) {
  if (panel == nullptr) {
    return;
  }
  uint16_t row[IndexedCanvas::kSize];
  panel->startWrite();
  panel->setAddrWindow(0, 0, IndexedCanvas::kSize, IndexedCanvas::kSize);
  for (int y = 0; y < IndexedCanvas::kSize; ++y) {
    canvas.rowToRgb565(y, palette, row);
    panel->writePixels(row, IndexedCanvas::kSize);
  }
  panel->endWrite();
}

}  // namespace rounddisplay

#endif  // ARDUINO
