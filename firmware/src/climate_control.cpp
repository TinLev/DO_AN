#include "climate_control.h"

#include <atomic>

#include <Arduino.h>
#include <math.h>

#include "app_config.h"
#include "board_pins.h"
#include "co2_controller.h"
#include "digital_output.h"
#include "fan_pwm.h"
#include "hysteresis_controller.h"

namespace {

FanPwm fan(pins::kFanPwm, pins::kFanTach, config::kFanInvertedDrive, config::kFanMinFraction);
DigitalOutput purifierRelay(pins::kRelayPurifier, config::kRelaysActiveLow);
DigitalOutput humidityRelay(pins::kRelayHumidity, config::kRelaysActiveLow);

Co2Controller co2Loop({config::kCo2ControlMode, config::kCo2SetpointPpm, config::kCo2FanOnPpm,
                       config::kCo2FanOffPpm, config::kCo2Kp, config::kCo2Ki,
                       config::kCo2FanMinOnS, config::kCo2FanMinOffS});
HysteresisController purifierLoop(config::kPm25OnUgM3, config::kPm25OffUgM3);
HysteresisController humidityLoop(config::kHumidityOnPct, config::kHumidityOffPct);

Actuation current = {0.0f, false, false};

// Set while the self-test owns the outputs. The control step and the
// tachometer reading of the processing task then leave them alone.
std::atomic<bool> selfTestRunning{false};
std::atomic<uint32_t> lastRpm{0};

}  // namespace

namespace climate {

void begin() {
  purifierRelay.begin();
  humidityRelay.begin();
  if (!fan.begin()) {
    Serial.println("# control: fan PWM unavailable");
  }
  Serial.printf("# control co2=%s purifier=%s humidity=%s\n",
                toString(config::kCo2ControlMode),
                config::kPurifierControlEnabled ? "on" : "off",
                config::kHumidityControlEnabled ? "on" : "off");
}

Actuation update(const Measurement& m, float co2Filtered, float pm25Filtered,
                 float co2Forecast, float dtS) {
  if (selfTestRunning) {
    return current;
  }
  if (!isnan(co2Filtered)) {
    current.fanFraction = fan.setSpeed(co2Loop.update(co2Filtered, co2Forecast, dtS));
  }

  if (config::kPurifierControlEnabled && !isnan(pm25Filtered)) {
    current.purifierOn = purifierLoop.update(pm25Filtered);
    purifierRelay.set(current.purifierOn);
  }

  if (config::kHumidityControlEnabled && !isnan(m.humidityPct)) {
    current.humidityRelayOn = humidityLoop.update(m.humidityPct);
    humidityRelay.set(current.humidityRelayOn);
  }

  return current;
}

uint32_t fanRpm() {
  if (!selfTestRunning) {
    lastRpm = fan.readRpm();
  }
  return lastRpm;
}

void selfTest() {
  selfTestRunning = true;
  // Let a control step that is already running finish.
  delay(50);

  const float speeds[] = {0.3f, 0.6f, 1.0f};
  fan.readRpm();
  for (float speed : speeds) {
    const float applied = fan.setSpeed(speed);
    delay(3000);
    Serial.printf("# selftest fan %.0f %% -> %lu rpm\n", 100.0f * applied,
                  static_cast<unsigned long>(fan.readRpm()));
  }
  fan.setSpeed(0.0f);

  Serial.println("# selftest relay purifier on for 1 s");
  purifierRelay.set(true);
  delay(1000);
  purifierRelay.set(false);
  delay(500);
  Serial.println("# selftest relay humidity on for 1 s");
  humidityRelay.set(true);
  delay(1000);
  humidityRelay.set(false);
  delay(500);

  // Back to what the control loops had commanded.
  fan.setSpeed(current.fanFraction);
  purifierRelay.set(current.purifierOn);
  humidityRelay.set(current.humidityRelayOn);
  fan.readRpm();
  selfTestRunning = false;
}

}  // namespace climate
