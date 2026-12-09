#include <Arduino.h>
#include <Wire.h>

#include "ags10_driver.h"
#include "app_config.h"
#include "app_tasks.h"
#include "board_pins.h"
#include "sensor_hub.h"

namespace {

// More responders than the bus can plausibly hold means SDA is stuck low.
constexpr int kMaxPlausibleI2cDevices = 16;

constexpr uint32_t kSensorRetryPeriodMs = 3000;
constexpr uint32_t kMinUptimeForRecalibrationMs = 180000;

bool applicationStarted = false;

// With the internal pull-downs on, a line only reads high if an external
// pull-up holds it there, i.e. a powered I2C module is actually connected.
void reportI2cLines() {
  pinMode(pins::kI2cSda, INPUT_PULLDOWN);
  pinMode(pins::kI2cScl, INPUT_PULLDOWN);
  delay(2);
  const bool sdaHigh = digitalRead(pins::kI2cSda) == HIGH;
  const bool sclHigh = digitalRead(pins::kI2cScl) == HIGH;
  Serial.printf("# i2c lines idle: sda=%s scl=%s\n", sdaHigh ? "high" : "low",
                sclHigh ? "high" : "low");
}

void reportI2cBus() {
  int found = 0;
  for (uint8_t address = 0x08; address < 0x78; ++address) {
    Wire.beginTransmission(address);
    if (Wire.endTransmission() == 0) {
      ++found;
      if (found <= kMaxPlausibleI2cDevices) {
        Serial.printf("# i2c device at 0x%02X\n", address);
      }
    }
  }

  if (found == 0) {
    Serial.println("# i2c no devices found");
  } else if (found > kMaxPlausibleI2cDevices) {
    Serial.printf("# i2c bus fault: %d addresses acknowledged, check SDA wiring\n", found);
  }
}

// Console commands, one per line, typed into the serial monitor:
//   frc        recalibrate the CO2 sensor to outdoor air
//   frc 450    recalibrate it to the given concentration in ppm
//   page       show the next display screen (same as button 1)
//   mute       silence the alert that is sounding (same as a key press)
//   selftest   run fan, relays, buzzer and display in turn
void handleCommand(const String& line) {
  if (line == "frc" || line.startsWith("frc ")) {
    long reference = config::kCo2OutdoorReferencePpm;
    if (line.length() > 4) {
      reference = line.substring(4).toInt();
    }
    if (reference < 350 || reference > 2000) {
      Serial.println("# frc: reference must be between 350 and 2000 ppm");
      return;
    }
    // Sensirion: the sensor must have measured for at least three minutes
    // in a stable environment before a forced recalibration.
    if (millis() < kMinUptimeForRecalibrationMs) {
      Serial.println("# frc: wait until the sensor has run for 3 minutes in the reference air");
      return;
    }
    Serial.printf("# frc requested, reference %ld ppm\n", reference);
    sensors::requestCo2Recalibration(static_cast<uint16_t>(reference));
    return;
  }
  if (line == "page") {
    app::showNextDisplayPage();
    return;
  }
  if (line == "mute") {
    app::muteBuzzer();
    return;
  }
  if (line == "selftest") {
    app::selfTest();
    return;
  }
  Serial.println("# unknown command; available: frc [ppm], page, mute, selftest");
}

void serviceConsole() {
  static String line;
  while (Serial.available() > 0) {
    const char c = static_cast<char>(Serial.read());
    if (c == '\n' || c == '\r') {
      line.trim();
      if (line.length() > 0) {
        handleCommand(line);
      }
      line = "";
    } else if (line.length() < 32) {
      line += c;
    }
  }
}

bool startApplication() {
  reportI2cLines();
  Wire.begin(pins::kI2cSda, pins::kI2cScl, config::kI2cClockHz);
  reportI2cBus();
  Wire1.begin(pins::kI2cSlowSda, pins::kI2cSlowScl, Ags10Driver::kBusClockHz);

  if (!sensors::begin()) {
    Serial.println("# no sensor found");
    return false;
  }
  Serial.printf("# sensor source: %s\n", sensors::sourceName());

  if (!app::start()) {
    Serial.println("# fatal: could not create application tasks");
  }
  return true;
}

}  // namespace

void setup() {
#if defined(RGB_BUILTIN)
  // The on-board RGB LED powers up in a random colour; keep it dark.
  rgbLedWrite(RGB_BUILTIN, 0, 0, 0);
#endif

  Serial.begin(config::kSerialBaud);
  delay(1500);
  Serial.println();
  Serial.println("# aqm-indoor firmware, build " __DATE__ " " __TIME__);

  applicationStarted = startApplication();
}

// Until at least one sensor answers, keep probing so that wiring can be
// corrected without resetting the board.
void loop() {
  if (applicationStarted) {
    serviceConsole();
    app::serviceBuzzer();
    vTaskDelay(pdMS_TO_TICKS(config::kBuzzerServicePeriodMs));
    return;
  }
  vTaskDelay(pdMS_TO_TICKS(kSensorRetryPeriodMs));
  Serial.println("# retrying sensor detection");
  Wire.end();
  Wire1.end();
  applicationStarted = startApplication();
}
