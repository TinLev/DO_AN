#include "co2_controller.h"

#include <math.h>

#include "fan_curve.h"

const char* toString(Co2ControlMode mode) {
  switch (mode) {
    case Co2ControlMode::Off:
      return "off";
    case Co2ControlMode::OnOff:
      return "on-off";
    case Co2ControlMode::Pi:
      return "pi";
    case Co2ControlMode::Predictive:
      return "predictive";
    case Co2ControlMode::PiPredictive:
      return "pi-predictive";
  }
  return "unknown";
}

Co2Controller::Co2Controller(const Co2ControlSettings& settings)
    : settings_(settings),
      onOff_(settings.fanOnPpm, settings.fanOffPpm),
      pi_(settings.kp, settings.ki, 0.0f, 1.0f) {}

bool Co2Controller::heldState(bool wanted, float dtS) {
  if (sinceSwitchS_ < 1.0e8f) {
    sinceSwitchS_ += dtS;
  }
  if (wanted != fanOn_) {
    const float minimum = fanOn_ ? settings_.minOnS : settings_.minOffS;
    if (sinceSwitchS_ >= minimum) {
      fanOn_ = wanted;
      sinceSwitchS_ = 0.0f;
    }
  }
  return fanOn_;
}

float Co2Controller::heldCommand(float command, float dtS) {
  // Near the set-point the PI output hovers around the level at which the
  // fan starts, and measurement noise would start and stop it repeatedly.
  if (!heldState(command >= kFanOffThreshold, dtS)) {
    return 0.0f;
  }
  return command < kFanOffThreshold ? kFanOffThreshold : command;
}

float Co2Controller::update(float co2, float co2Forecast, float dtS) {
  switch (settings_.mode) {
    case Co2ControlMode::OnOff:
      return heldState(onOff_.update(co2), dtS) ? 1.0f : 0.0f;

    case Co2ControlMode::Pi:
      return heldCommand(pi_.update(co2 - settings_.setpointPpm, dtS), dtS);

    case Co2ControlMode::PiPredictive: {
      // While CO2 is rising the forecast is above the present value and the
      // controller works on that; once the room is steady the two coincide,
      // so the set-point is still met without a steady-state offset.
      const float worst = (!isnan(co2Forecast) && co2Forecast > co2) ? co2Forecast : co2;
      return heldCommand(pi_.update(worst - settings_.setpointPpm, dtS), dtS);
    }

    case Co2ControlMode::Predictive: {
      // Act on whichever is worse, now or the forecast: the fan starts
      // early when a rise is predicted and stays on until both are low.
      const float worst = (!isnan(co2Forecast) && co2Forecast > co2) ? co2Forecast : co2;
      return heldState(onOff_.update(worst), dtS) ? 1.0f : 0.0f;
    }

    case Co2ControlMode::Off:
      break;
  }
  return 0.0f;
}
