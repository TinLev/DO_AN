#pragma once

#include <stdint.h>

#include "actuation.h"
#include "measurement.h"

// The three control loops and their actuators:
//   CO2 -> ventilation fan, PM2.5 -> purifier relay, humidity -> relay.
// Loop selection, set-points and gains are in app_config.h.
namespace climate {

void begin();

// Runs one control step and drives the outputs. A loop whose measurement is
// missing (NaN) keeps its previous output. `co2Forecast` is the CO2 expected
// kControlLeadMinutes ahead, or NaN while no forecast is available; only the
// predictive mode uses it.
Actuation update(const Measurement& m, float co2Filtered, float pm25Filtered,
                 float co2Forecast, float dtS);

uint32_t fanRpm();

// Runs the fan at three speeds and clicks each relay, printing what it does
// and the measured fan speed, then hands the outputs back to the control
// loops. Blocks for about 15 s; the loops are frozen meanwhile.
void selfTest();

}  // namespace climate
