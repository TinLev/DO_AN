#pragma once

#include <stddef.h>
#include <stdint.h>

// Bitmap fonts of the display, one bit per pixel. The tables are generated
// by scripts/make_ui_font.py into ui_font_data.cpp.
struct UiGlyph {
  uint16_t code;     // Unicode code point
  uint16_t offset;   // first byte in the font's bitmap
  uint8_t width;
  uint8_t height;
  int8_t xOffset;    // from the pen position to the left column
  int8_t yOffset;    // from the baseline to the top row (negative = above)
  uint8_t advance;
};

struct UiFont {
  const uint8_t* bitmap;
  const UiGlyph* glyphs;   // ascending by code
  uint16_t glyphCount;
  uint8_t lineHeight;
  uint8_t digitHeight;     // height of "0"
};

extern const UiFont kUiFontHuge;    // digits and '-' only
extern const UiFont kUiFontLarge;   // ASCII and ° µ ³
extern const UiFont kUiFontSmall;   // ASCII, ° µ ³ and the Vietnamese letters

// The glyph of `code`, or nullptr if the font does not have it.
const UiGlyph* findGlyph(const UiFont& font, uint16_t code);

// Reads one UTF-8 character and advances `text` past it. Returns 0 at the
// end of the string; malformed input is skipped byte by byte as '?'.
uint16_t nextCodePoint(const char*& text);
