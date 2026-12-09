#pragma once

#include <Wire.h>
#include <stdint.h>

// Sensirion SHT30, single-shot, high repeatability, no clock stretching.
class Sht30Driver {
 public:
  static constexpr uint8_t kDefaultAddress = 0x44;

  bool begin(TwoWire& bus, uint8_t address = kDefaultAddress);

  // Blocks for the conversion time (about 16 ms).
  bool read(float& temperatureC, float& humidityPct);

 private:
  TwoWire* bus_ = nullptr;
  uint8_t address_ = kDefaultAddress;
};
