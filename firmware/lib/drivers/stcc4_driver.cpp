#include "stcc4_driver.h"

#include <Arduino.h>

#include "i2c_words.h"

namespace {

constexpr uint16_t kCmdStartContinuous = 0x218B;
constexpr uint16_t kCmdReadMeasurement = 0xEC05;
constexpr uint16_t kCmdSetPressureCompensation = 0xE016;
constexpr uint16_t kCmdStopContinuous = 0x3F86;
constexpr uint16_t kCmdForcedRecalibration = 0x362F;
constexpr uint32_t kReadDelayMs = 1;
// One measurement interval plus clock tolerance, as required after "stop".
constexpr uint32_t kStopDelayMs = 1200;
constexpr uint32_t kRecalibrationDelayMs = 90;
constexpr uint16_t kRecalibrationFailed = 0xFFFF;

}  // namespace

bool Stcc4Driver::begin(TwoWire& bus, uint8_t address) {
  bus_ = &bus;
  address_ = address;
  if (!i2cw::probe(bus, address)) {
    return false;
  }
  // After an MCU-only reset the sensor is still measuring and may reject the
  // start command; that is not a fault, so the result is not checked.
  i2cw::writeCommand(bus, address, kCmdStartContinuous);
  return true;
}

bool Stcc4Driver::read(Reading& out) {
  if (!i2cw::writeCommand(*bus_, address_, kCmdReadMeasurement)) {
    return false;
  }
  delay(kReadDelayMs);

  uint16_t words[4];
  if (!i2cw::readWords(*bus_, address_, words, 4)) {
    return false;
  }
  out.co2Ppm = static_cast<float>(static_cast<int16_t>(words[0]));
  out.temperatureC = -45.0f + 175.0f * static_cast<float>(words[1]) / 65535.0f;
  out.humidityPct = -6.0f + 125.0f * static_cast<float>(words[2]) / 65535.0f;
  out.status = words[3];
  return true;
}

bool Stcc4Driver::forceRecalibration(uint16_t referencePpm, int16_t& correctionPpm) {
  // The command is only accepted in idle mode.
  if (!i2cw::writeCommand(*bus_, address_, kCmdStopContinuous)) {
    return false;
  }
  delay(kStopDelayMs);

  bool ok = i2cw::writeCommand(*bus_, address_, kCmdForcedRecalibration, referencePpm);
  if (ok) {
    delay(kRecalibrationDelayMs);
    uint16_t word = 0;
    ok = i2cw::readWords(*bus_, address_, &word, 1) && word != kRecalibrationFailed;
    correctionPpm = static_cast<int16_t>(word);
  }

  // Resume measuring whatever the outcome.
  i2cw::writeCommand(*bus_, address_, kCmdStartContinuous);
  return ok;
}

bool Stcc4Driver::setAmbientPressure(float pressureHpa) {
  // The register holds the pressure in units of 2 Pa.
  const uint16_t raw = static_cast<uint16_t>(pressureHpa * 100.0f / 2.0f);
  return i2cw::writeCommand(*bus_, address_, kCmdSetPressureCompensation, raw);
}
