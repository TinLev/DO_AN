#include "bmp180_driver.h"

#include <Arduino.h>

namespace {

constexpr uint8_t kRegCalibration = 0xAA;
constexpr uint8_t kRegChipId = 0xD0;
constexpr uint8_t kRegControl = 0xF4;
constexpr uint8_t kRegData = 0xF6;

constexpr uint8_t kChipId = 0x55;
constexpr uint8_t kCmdTemperature = 0x2E;
constexpr uint8_t kCmdPressure = 0x34;

constexpr uint8_t kOversampling = 1;
constexpr uint32_t kTemperatureConversionMs = 5;
constexpr uint32_t kPressureConversionMs = 8;

}  // namespace

bool Bmp180Driver::readRegisters(uint8_t reg, uint8_t* data, int length) {
  bus_->beginTransmission(kAddress);
  bus_->write(reg);
  if (bus_->endTransmission() != 0) {
    return false;
  }
  if (bus_->requestFrom(static_cast<int>(kAddress), length) != length) {
    while (bus_->available() > 0) {
      bus_->read();
    }
    return false;
  }
  for (int i = 0; i < length; ++i) {
    data[i] = static_cast<uint8_t>(bus_->read());
  }
  return true;
}

bool Bmp180Driver::writeRegister(uint8_t reg, uint8_t value) {
  bus_->beginTransmission(kAddress);
  bus_->write(reg);
  bus_->write(value);
  return bus_->endTransmission() == 0;
}

bool Bmp180Driver::begin(TwoWire& bus) {
  bus_ = &bus;

  uint8_t id = 0;
  if (!readRegisters(kRegChipId, &id, 1) || id != kChipId) {
    return false;
  }

  uint8_t raw[22];
  if (!readRegisters(kRegCalibration, raw, sizeof(raw))) {
    return false;
  }
  // Not named `word`: Arduino.h defines that as a macro.
  const auto coefficient = [&raw](int index) {
    return static_cast<uint16_t>((raw[2 * index] << 8) | raw[2 * index + 1]);
  };
  ac1_ = static_cast<int16_t>(coefficient(0));
  ac2_ = static_cast<int16_t>(coefficient(1));
  ac3_ = static_cast<int16_t>(coefficient(2));
  ac4_ = coefficient(3);
  ac5_ = coefficient(4);
  ac6_ = coefficient(5);
  b1_ = static_cast<int16_t>(coefficient(6));
  b2_ = static_cast<int16_t>(coefficient(7));
  mb_ = static_cast<int16_t>(coefficient(8));
  mc_ = static_cast<int16_t>(coefficient(9));
  md_ = static_cast<int16_t>(coefficient(10));
  return true;
}

// Integer compensation exactly as given in the BMP180 datasheet (section 3.5).
bool Bmp180Driver::read(float& temperatureC, float& pressureHpa) {
  uint8_t raw[3];

  if (!writeRegister(kRegControl, kCmdTemperature)) {
    return false;
  }
  delay(kTemperatureConversionMs);
  if (!readRegisters(kRegData, raw, 2)) {
    return false;
  }
  const int32_t ut = (raw[0] << 8) | raw[1];

  if (!writeRegister(kRegControl, kCmdPressure + (kOversampling << 6))) {
    return false;
  }
  delay(kPressureConversionMs);
  if (!readRegisters(kRegData, raw, 3)) {
    return false;
  }
  const int32_t up =
      ((static_cast<int32_t>(raw[0]) << 16) | (raw[1] << 8) | raw[2]) >> (8 - kOversampling);

  int32_t x1 = ((ut - static_cast<int32_t>(ac6_)) * static_cast<int32_t>(ac5_)) >> 15;
  const int32_t denominator = x1 + md_;
  if (denominator == 0) {
    return false;
  }
  int32_t x2 = (static_cast<int32_t>(mc_) * 2048) / denominator;
  const int32_t b5 = x1 + x2;
  temperatureC = static_cast<float>((b5 + 8) >> 4) / 10.0f;

  const int32_t b6 = b5 - 4000;
  x1 = (b2_ * ((b6 * b6) >> 12)) >> 11;
  x2 = (ac2_ * b6) >> 11;
  int32_t x3 = x1 + x2;
  const int32_t b3 = (((static_cast<int32_t>(ac1_) * 4 + x3) << kOversampling) + 2) / 4;
  x1 = (ac3_ * b6) >> 13;
  x2 = (b1_ * ((b6 * b6) >> 12)) >> 16;
  x3 = (x1 + x2 + 2) >> 2;
  const uint32_t b4 = (ac4_ * static_cast<uint32_t>(x3 + 32768)) >> 15;
  if (b4 == 0) {
    return false;
  }
  const uint32_t b7 = (static_cast<uint32_t>(up) - b3) * (50000UL >> kOversampling);
  int32_t p = b7 < 0x80000000UL ? static_cast<int32_t>((b7 * 2) / b4)
                                : static_cast<int32_t>((b7 / b4) * 2);
  x1 = (p >> 8) * (p >> 8);
  x1 = (x1 * 3038) >> 16;
  x2 = (-7357 * p) >> 16;
  p += (x1 + x2 + 3791) >> 4;

  pressureHpa = static_cast<float>(p) / 100.0f;
  return true;
}
