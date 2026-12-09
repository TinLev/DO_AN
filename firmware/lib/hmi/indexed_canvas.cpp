#include "indexed_canvas.h"

#include <math.h>
#include <string.h>

namespace {

constexpr float kDegToRad = 0.017453292f;

struct Vec {
  float x;
  float y;
};

// Unit vector of a clockwise angle measured from twelve o'clock, in screen
// coordinates (y grows downwards).
Vec direction(float deg) {
  const float rad = deg * kDegToRad;
  return {sinf(rad), -cosf(rad)};
}

// Positive when `b` lies clockwise of `a` (by less than half a turn).
float cross(Vec a, Vec b) {
  return a.x * b.y - a.y * b.x;
}

}  // namespace

const UiGlyph* findGlyph(const UiFont& font, uint16_t code) {
  int low = 0;
  int high = static_cast<int>(font.glyphCount) - 1;
  while (low <= high) {
    const int mid = (low + high) / 2;
    const uint16_t found = font.glyphs[mid].code;
    if (found == code) {
      return &font.glyphs[mid];
    }
    if (found < code) {
      low = mid + 1;
    } else {
      high = mid - 1;
    }
  }
  return nullptr;
}

uint16_t nextCodePoint(const char*& text) {
  const uint8_t first = static_cast<uint8_t>(*text);
  if (first == 0) {
    return 0;
  }
  ++text;
  if (first < 0x80) {
    return first;
  }
  int extra = 0;
  uint32_t code = 0;
  if ((first & 0xE0) == 0xC0) {
    extra = 1;
    code = first & 0x1F;
  } else if ((first & 0xF0) == 0xE0) {
    extra = 2;
    code = first & 0x0F;
  } else {
    return '?';
  }
  for (int i = 0; i < extra; ++i) {
    const uint8_t next = static_cast<uint8_t>(*text);
    if ((next & 0xC0) != 0x80) {
      return '?';
    }
    code = (code << 6) | (next & 0x3F);
    ++text;
  }
  return static_cast<uint16_t>(code);
}

void IndexedCanvas::clear(uint8_t color) {
  const uint8_t nibble = color & 0x0F;
  memset(pixels_, static_cast<int>(nibble | (nibble << 4)), sizeof(pixels_));
}

void IndexedCanvas::setPixel(int x, int y, uint8_t color) {
  if (x < 0 || y < 0 || x >= kSize || y >= kSize) {
    return;
  }
  uint8_t& cell = pixels_[(y * kSize + x) / 2];
  if ((x & 1) == 0) {
    cell = static_cast<uint8_t>((cell & 0x0F) | ((color & 0x0F) << 4));
  } else {
    cell = static_cast<uint8_t>((cell & 0xF0) | (color & 0x0F));
  }
}

uint8_t IndexedCanvas::pixel(int x, int y) const {
  if (x < 0 || y < 0 || x >= kSize || y >= kSize) {
    return 0;
  }
  const uint8_t cell = pixels_[(y * kSize + x) / 2];
  return (x & 1) == 0 ? static_cast<uint8_t>(cell >> 4) : static_cast<uint8_t>(cell & 0x0F);
}

void IndexedCanvas::fillRect(int x, int y, int width, int height, uint8_t color) {
  for (int row = y; row < y + height; ++row) {
    for (int column = x; column < x + width; ++column) {
      setPixel(column, row, color);
    }
  }
}

void IndexedCanvas::fillCircle(int cx, int cy, int radius, uint8_t color) {
  for (int dy = -radius; dy <= radius; ++dy) {
    for (int dx = -radius; dx <= radius; ++dx) {
      if (dx * dx + dy * dy <= radius * radius) {
        setPixel(cx + dx, cy + dy, color);
      }
    }
  }
}

void IndexedCanvas::fillRing(int cx, int cy, int innerRadius, int outerRadius, float startDeg,
                             float endDeg, uint8_t color) {
  const float span = endDeg - startDeg;
  if (span <= 0.0f) {
    return;
  }
  const bool full = span >= 360.0f;
  const bool wide = span > 180.0f;
  const Vec from = direction(startDeg);
  const Vec to = direction(endDeg);
  const int innerSq = innerRadius * innerRadius;
  const int outerSq = outerRadius * outerRadius;

  for (int dy = -outerRadius; dy <= outerRadius; ++dy) {
    for (int dx = -outerRadius; dx <= outerRadius; ++dx) {
      const int distanceSq = dx * dx + dy * dy;
      if (distanceSq < innerSq || distanceSq > outerSq) {
        continue;
      }
      bool inside = full;
      if (!full) {
        const Vec point = {static_cast<float>(dx), static_cast<float>(dy)};
        if (wide) {
          // Everything except the short way round from `to` back to `from`.
          inside = !(cross(to, point) > 0.0f && cross(point, from) > 0.0f);
        } else {
          inside = cross(from, point) >= 0.0f && cross(point, to) >= 0.0f;
        }
      }
      if (inside) {
        setPixel(cx + dx, cy + dy, color);
      }
    }
  }
}

int IndexedCanvas::textWidth(const UiFont& font, const char* text) {
  int width = 0;
  for (uint16_t code = nextCodePoint(text); code != 0; code = nextCodePoint(text)) {
    const UiGlyph* glyph = findGlyph(font, code);
    if (glyph != nullptr) {
      width += glyph->advance;
    }
  }
  return width;
}

int IndexedCanvas::drawText(int x, int baseline, const UiFont& font, const char* text,
                            uint8_t color) {
  for (uint16_t code = nextCodePoint(text); code != 0; code = nextCodePoint(text)) {
    const UiGlyph* glyph = findGlyph(font, code);
    if (glyph == nullptr) {
      continue;
    }
    const uint8_t* bits = font.bitmap + glyph->offset;
    uint32_t index = 0;
    for (int row = 0; row < glyph->height; ++row) {
      for (int column = 0; column < glyph->width; ++column, ++index) {
        if ((bits[index >> 3] & (0x80 >> (index & 7))) != 0) {
          setPixel(x + glyph->xOffset + column, baseline + glyph->yOffset + row, color);
        }
      }
    }
    x += glyph->advance;
  }
  return x;
}

int IndexedCanvas::drawTextCentered(int cx, int baseline, const UiFont& font, const char* text,
                                    uint8_t color) {
  return drawText(cx - textWidth(font, text) / 2, baseline, font, text, color);
}

void IndexedCanvas::rowToRgb565(int y, const uint16_t* palette, uint16_t* out) const {
  const uint8_t* row = pixels_ + (y * kSize) / 2;
  for (int x = 0; x < kSize; x += 2) {
    const uint8_t cell = row[x / 2];
    out[x] = palette[cell >> 4];
    out[x + 1] = palette[cell & 0x0F];
  }
}
