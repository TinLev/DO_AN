#pragma once

#include <stdint.h>

#include "indexed_canvas.h"

// GC9A01 round 240 x 240 panel on a hardware SPI bus (write only, no MISO).
// Device code: everything that decides what is shown lives in ui_pages and
// ui_controller.
struct RoundDisplayPins {
  int8_t cs;
  int8_t mosi;
  int8_t sck;
  int8_t dc;
  int8_t reset;
  int8_t backlight;   // high = on
};

namespace rounddisplay {

// The panel cannot be detected (nothing is read back), so this always
// succeeds once the bus is set up.
void begin(const RoundDisplayPins& pins, uint32_t spiHz);

// Sends the whole canvas to the panel.
void show(const IndexedCanvas& canvas, const uint16_t* palette);

}  // namespace rounddisplay
