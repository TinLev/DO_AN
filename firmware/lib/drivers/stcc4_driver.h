#pragma once

#include <Wire.h>
#include <stdint.h>

// Sensirion STCC4 thermal-conductivity CO2 sensor (DFRobot SEN0678).
// Runs in continuous mode, one new sample per second. The on-board SHT4x is
// read by the STCC4 itself and used for its humidity compensation.
class Stcc4Driver {
 public:
  static constexpr uint8_t kDefaultAddress = 0x64;

  struct Reading {
    float co2Ppm;
    float temperatureC;
    float humidityPct;
    uint16_t status;
  };

  bool begin(TwoWire& bus, uint8_t address = kDefaultAddress);
  bool read(Reading& out);
  bool setAmbientPressure(float pressureHpa);

  // Forced recalibration: tells the sensor that the air it is in right now
  // has `referencePpm` of CO2 (outdoor air: about 420). The sensor must have
  // been measuring in that air for at least 3 minutes. Blocks for about
  // 1.3 s and interrupts the measurement for that long. `correctionPpm` is
  // the offset the sensor applied.
  bool forceRecalibration(uint16_t referencePpm, int16_t& correctionPpm);

 private:
  TwoWire* bus_ = nullptr;
  uint8_t address_ = kDefaultAddress;
};
