#pragma once

#include <stddef.h>
#include <stdint.h>

#include "ui_font.h"

// Off-screen image of the 240 x 240 display with 16 colours (4 bits per
// pixel, 28.8 kB). Every screen is drawn here first and then sent to the
// panel in one pass, so the panel never shows a half-drawn screen. Pure
// logic: the same code draws the previews on the computer.
//
// Angles are in degrees, clockwise, 0 = twelve o'clock.
class IndexedCanvas {
 public:
  static constexpr int kSize = 240;

  void clear(uint8_t color);

  void setPixel(int x, int y, uint8_t color);
  uint8_t pixel(int x, int y) const;

  void fillRect(int x, int y, int width, int height, uint8_t color);
  void fillCircle(int cx, int cy, int radius, uint8_t color);

  // The part of the ring between the two radii that lies between the two
  // angles, going clockwise from `startDeg` to `endDeg`.
  void fillRing(int cx, int cy, int innerRadius, int outerRadius, float startDeg, float endDeg,
                uint8_t color);

  // UTF-8 text with the pen starting at (x, baseline). Characters the font
  // lacks are skipped. Returns the pen position after the last character.
  int drawText(int x, int baseline, const UiFont& font, const char* text, uint8_t color);
  int drawTextCentered(int cx, int baseline, const UiFont& font, const char* text, uint8_t color);
  static int textWidth(const UiFont& font, const char* text);

  // One display row as 16-bit colours, for the panel driver.
  void rowToRgb565(int y, const uint16_t* palette, uint16_t* out) const;

 private:
  uint8_t pixels_[kSize * kSize / 2] = {};
};
