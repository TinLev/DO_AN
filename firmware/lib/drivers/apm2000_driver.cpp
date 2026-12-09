#include "apm2000_driver.h"

#include "i2c_words.h"

namespace {

constexpr uint16_t kCmdStartMeasurement = 0x0010;
constexpr uint16_t kStartArgument = 0x0500;
constexpr uint16_t kCmdReadValues = 0x0300;

// Frame layout: word 0 = PM1.0, word 1 = PM2.5, word 2 = reserved,
// word 3 = PM10, each followed by its CRC. The rest of the 30-byte frame is
// reserved and not requested.
constexpr int kFrameBytes = 12;

bool wordAt(const uint8_t* frame, int index, float& value) {
  const uint8_t* word = frame + index * 3;
  if (i2cw::crc8(word, 2) != word[2]) {
    return false;
  }
  value = static_cast<float>((word[0] << 8) | word[1]);
  return true;
}

}  // namespace

bool Apm2000Driver::begin(TwoWire& bus, uint8_t address) {
  bus_ = &bus;
  address_ = address;
  if (!i2cw::probe(bus, address)) {
    return false;
  }
  return i2cw::writeCommand(bus, address, kCmdStartMeasurement, kStartArgument);
}

bool Apm2000Driver::read(Reading& out) {
  if (!i2cw::writeCommand(*bus_, address_, kCmdReadValues)) {
    return false;
  }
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
  return wordAt(frame, 0, out.pm1UgM3) && wordAt(frame, 1, out.pm25UgM3) &&
         wordAt(frame, 3, out.pm10UgM3);
}
