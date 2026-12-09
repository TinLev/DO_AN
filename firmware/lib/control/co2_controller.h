#pragma once

#include <stdint.h>

#include "hysteresis_controller.h"
#include "pi_controller.h"

// Off:        no ventilation control (the room evolves freely).
// OnOff:      two-position control with a dead band.
// Pi:         continuous fan speed from a PI controller.
// Predictive: two-position control acting on the forecast, so that the fan
//             starts before the limit is reached.
// PiPredictive: PI control whose error is taken from the forecast while CO2
//             is rising, so that the fan speeds up ahead of the set-point
//             instead of overshooting it.
enum class Co2ControlMode : uint8_t { Off, OnOff, Pi, Predictive, PiPredictive };

const char* toString(Co2ControlMode mode);

struct Co2ControlSettings {
  Co2ControlMode mode;
  float setpointPpm;   // PI target
  float fanOnPpm;      // two-position: switch on at or above
  float fanOffPpm;     // two-position: switch off at or below
  float kp;            // fan fraction per ppm
  float ki;            // fan fraction per ppm per second
  // Once the fan has started or stopped it keeps that state for at least
  // this long, so that it is not cycled every few minutes. In the PI modes
  // this applies to running versus stopped, not to the speed. 0 disables.
  float minOnS;
  float minOffS;
};

// Ventilation control law for CO2. Pure logic: it returns the fan command
// (0..1) and leaves driving the fan to the caller.
class Co2Controller {
 public:
  explicit Co2Controller(const Co2ControlSettings& settings);

  // `co2Forecast` is the CO2 expected one control lead time ahead, or NaN if
  // no forecast is available; only the predictive mode uses it, and without
  // a forecast it behaves like OnOff.
  float update(float co2, float co2Forecast, float dtS);

  Co2ControlMode mode() const { return settings_.mode; }

 private:
  // Applies the minimum on/off times to the state the control law asks for.
  bool heldState(bool wanted, float dtS);
  // The same for a continuous command: a fan that must keep running gets
  // the smallest command that still runs it.
  float heldCommand(float command, float dtS);

  Co2ControlSettings settings_;
  HysteresisController onOff_;
  PiController pi_;
  bool fanOn_ = false;
  // Starts "long ago" so that the first switch-on is never delayed.
  float sinceSwitchS_ = 1.0e9f;
};
