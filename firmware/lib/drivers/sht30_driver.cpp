#include "sht30_driver.h"

#include <Arduino.h>

#include "i2c_words.h"

namespace {

constexpr uint16_t kCmdSingleShotHighRepeatability = 0x2400;
constexpr uint32_t kConversionMs = 16;

}  // namespace

bool Sht30Driver::begin(TwoWire& bus, uint8_t address) {
  bus_ = &bus;
  address_ = address;
  return i2cw::probe(bus, address);
}

bool Sht30Driver::read(float& temperatureC, float& humidityPct) {
  if (!i2cw::writeCommand(*bus_, address_, kCmdSingleShotHighRepeatability)) {
    return false;
  }
  delay(kConversionMs);

  uint16_t words[2];
  if (!i2cw::readWords(*bus_, address_, words, 2)) {
    return false;
  }
  temperatureC = -45.0f + 175.0f * static_cast<float>(words[0]) / 65535.0f;
  humidityPct = 100.0f * static_cast<float>(words[1]) / 65535.0f;
  return true;
}
