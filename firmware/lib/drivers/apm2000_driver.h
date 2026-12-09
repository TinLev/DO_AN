#pragma once

#include <Wire.h>
#include <stdint.h>

// Aosong APM2000 laser particulate sensor in I2C mode (SET pin tied to GND).
// Needs a 5 V supply and about 60 s after power-on before readings settle.
class Apm2000Driver {
 public:
  static constexpr uint8_t kDefaultAddress = 0x08;

  struct Reading {
    float pm1UgM3;
    float pm25UgM3;
    float pm10UgM3;
  };

  bool begin(TwoWire& bus, uint8_t address = kDefaultAddress);
  bool read(Reading& out);

 private:
  TwoWire* bus_ = nullptr;
  uint8_t address_ = kDefaultAddress;
};
