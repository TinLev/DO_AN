#pragma once

#include <stdint.h>

// ESP32-S3-DevKitC-1 (N16R8). Full table and the reasons for each choice:
// docs/interfaces/pin_assignment.md. Not usable: 0, 3, 45, 46 (strapping),
// 19, 20 (USB), 35-37 (octal PSRAM), 43, 44 (UART0 to the USB bridge).
namespace pins {

constexpr uint8_t kI2cSda = 8;
constexpr uint8_t kI2cScl = 9;

// Second I2C bus, 15 kHz, for the AGS10 TVOC sensor only.
constexpr uint8_t kI2cSlowSda = 41;
constexpr uint8_t kI2cSlowScl = 42;

constexpr uint8_t kFanPwm = 4;
constexpr uint8_t kFanTach = 5;
constexpr uint8_t kRelayPurifier = 6;
constexpr uint8_t kRelayHumidity = 7;

// Round GC9A01 display, write-only SPI.
constexpr int8_t kLcdCs = 10;
constexpr int8_t kLcdMosi = 11;
constexpr int8_t kLcdSck = 12;
constexpr int8_t kLcdDc = 14;
constexpr int8_t kLcdReset = 21;
constexpr int8_t kLcdBacklight = 47;

constexpr uint8_t kBuzzer = 15;

// Push buttons to GND, internal pull-ups.
constexpr uint8_t kButtonNext = 1;
constexpr uint8_t kButtonHome = 2;

}  // namespace pins
