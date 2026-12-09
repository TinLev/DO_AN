#pragma once

// Commands sent to the actuators in one control step.
struct Actuation {
  float fanFraction;      // ventilation fan speed, 0 (stopped) to 1 (full)
  bool purifierOn;        // relay 1: air purifier
  bool humidityRelayOn;   // relay 2: dehumidifier
};
