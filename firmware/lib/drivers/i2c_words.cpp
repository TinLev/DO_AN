#include "i2c_words.h"

namespace i2cw {

uint8_t crc8(const uint8_t* data, size_t length) {
  uint8_t crc = 0xFF;
  for (size_t i = 0; i < length; ++i) {
    crc ^= data[i];
    for (uint8_t bit = 0; bit < 8; ++bit) {
      crc = (crc & 0x80) ? static_cast<uint8_t>((crc << 1) ^ 0x31)
                         : static_cast<uint8_t>(crc << 1);
    }
  }
  return crc;
}

bool probe(TwoWire& bus, uint8_t address) {
  bus.beginTransmission(address);
  return bus.endTransmission() == 0;
}

bool writeCommand(TwoWire& bus, uint8_t address, uint16_t command) {
  bus.beginTransmission(address);
  bus.write(static_cast<uint8_t>(command >> 8));
  bus.write(static_cast<uint8_t>(command & 0xFF));
  return bus.endTransmission() == 0;
}

bool writeCommand(TwoWire& bus, uint8_t address, uint16_t command, uint16_t argument) {
  const uint8_t payload[2] = {static_cast<uint8_t>(argument >> 8),
                              static_cast<uint8_t>(argument & 0xFF)};
  bus.beginTransmission(address);
  bus.write(static_cast<uint8_t>(command >> 8));
  bus.write(static_cast<uint8_t>(command & 0xFF));
  bus.write(payload, sizeof(payload));
  bus.write(crc8(payload, sizeof(payload)));
  return bus.endTransmission() == 0;
}

bool readWords(TwoWire& bus, uint8_t address, uint16_t* words, size_t count) {
  const int expected = static_cast<int>(count * 3);
  if (bus.requestFrom(static_cast<int>(address), expected) != expected) {
    while (bus.available() > 0) {
      bus.read();
    }
    return false;
  }

  bool ok = true;
  for (size_t i = 0; i < count; ++i) {
    uint8_t raw[2];
    raw[0] = static_cast<uint8_t>(bus.read());
    raw[1] = static_cast<uint8_t>(bus.read());
    const uint8_t received = static_cast<uint8_t>(bus.read());
    if (crc8(raw, sizeof(raw)) != received) {
      ok = false;
    }
    words[i] = static_cast<uint16_t>((raw[0] << 8) | raw[1]);
  }
  return ok;
}

}  // namespace i2cw
