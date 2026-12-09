#pragma once

#include <Wire.h>
#include <stdint.h>

// ASAIR AGS10 metal-oxide TVOC sensor (MakerEdu MKE-S17 module).
//
// The sensor only tolerates an I2C clock of 15 kHz or less, so it is put on
// its own bus instead of slowing the main one down. It needs about 120 s
// after power-on before it delivers values, and must not be read more often
// than every 2 s. The result is total VOC in ppb, calibrated by the
// manufacturer against ethanol.
class Ags10Driver {
 public:
  static constexpr uint8_t kDefaultAddress = 0x1A;
  static constexpr uint32_t kMinReadIntervalMs = 2000;
  static constexpr uint32_t kBusClockHz = 15000;

  bool begin(TwoWire& bus, uint8_t address = kDefaultAddress);

  // Returns false while the sensor is pre-heating, or on a bus or CRC error.
  bool read(float& tvocPpb);

 private:
  TwoWire* bus_ = nullptr;
  uint8_t address_ = kDefaultAddress;
};
