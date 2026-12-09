#pragma once

#include <Wire.h>
#include <stdint.h>

// Bosch BMP180 barometric pressure sensor, oversampling setting 1.
class Bmp180Driver {
 public:
  static constexpr uint8_t kAddress = 0x77;

  bool begin(TwoWire& bus);

  // Blocks for both conversions (about 13 ms).
  bool read(float& temperatureC, float& pressureHpa);

 private:
  bool readRegisters(uint8_t reg, uint8_t* data, int length);
  bool writeRegister(uint8_t reg, uint8_t value);

  TwoWire* bus_ = nullptr;

  // Factory calibration, names as in the datasheet.
  int16_t ac1_ = 0, ac2_ = 0, ac3_ = 0;
  uint16_t ac4_ = 0, ac5_ = 0, ac6_ = 0;
  int16_t b1_ = 0, b2_ = 0, mb_ = 0, mc_ = 0, md_ = 0;
};
