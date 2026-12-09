#pragma once

#include <Wire.h>
#include <stddef.h>
#include <stdint.h>

// Word-oriented I2C framing shared by the Sensirion parts and the APM2000:
// 16-bit big-endian command, then 16-bit big-endian words each followed by a
// CRC-8 (polynomial 0x31, initial value 0xFF).
namespace i2cw {

uint8_t crc8(const uint8_t* data, size_t length);

bool probe(TwoWire& bus, uint8_t address);
bool writeCommand(TwoWire& bus, uint8_t address, uint16_t command);
bool writeCommand(TwoWire& bus, uint8_t address, uint16_t command, uint16_t argument);

// Reads `count` words and verifies the CRC of every one of them.
bool readWords(TwoWire& bus, uint8_t address, uint16_t* words, size_t count);

}  // namespace i2cw
