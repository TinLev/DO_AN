#include "ags10_driver.h"

#include <Arduino.h>

#include "i2c_words.h"

namespace {

constexpr uint8_t kRegTvoc = 0x00;
// Time the sensor needs between receiving the register and answering.
constexpr uint32_t kReadDelayMs = 30;
constexpr int kFrameBytes = 5;

// Status byte: bit 0 set = not ready (pre-heating); bits 1..3 = unit, 0 = ppb.
constexpr uint8_t kStatusNotReady = 0x01;
constexpr uint8_t kStatusUnitMask = 0x0E;

}  // namespace

bool Ags10Driver::begin(TwoWire& bus, uint8_t address) {
  bus_ = &bus;
  address_ = address;
  return i2cw::probe(bus, address);
}

bool Ags10Driver::read(float& tvocPpb) {
  bus_->beginTransmission(address_);
  bus_->write(kRegTvoc);
  if (bus_->endTransmission() != 0) {
    return false;
  }
  delay(kReadDelayMs);

  if (bus_->requestFrom(static_cast<int>(address_), kFrameBytes) != kFrameBytes) {
    while (bus_->available() > 0) {
      bus_->read();
    }
    return false;
  }
  uint8_t frame[kFrameBytes];
  for (int i = 0; i < kFrameBytes; ++i) {
    frame[i] = static_cast<uint8_t>(bus_->read());
  }

  // Frame: status, three data bytes (most significant first), CRC-8 of the
  // first four bytes (same polynomial as the Sensirion parts).
  if (i2cw::crc8(frame, 4) != frame[4]) {
    return false;
  }
  if ((frame[0] & kStatusNotReady) != 0 || (frame[0] & kStatusUnitMask) != 0) {
    return false;
  }
  const uint32_t ppb = (static_cast<uint32_t>(frame[1]) << 16) |
                       (static_cast<uint32_t>(frame[2]) << 8) | frame[3];
  tvocPpb = static_cast<float>(ppb);
  return true;
}
