#pragma once

#include "actuation.h"
#include "measurement.h"

// Single entry point for all measured quantities. The implementation is
// selected at build time: sensor_simulator.cpp when AQM_USE_SIMULATOR is
// defined, sensor_hub.cpp (real sensors, detected at start-up) otherwise.
// A quantity that could not be measured is reported as NaN.
namespace sensors {

bool begin();

// Fills every field except uptimeMs. Returns false if no sample is available.
bool read(Measurement& out);

const char* sourceName();

// Tells the source what the actuators are doing. Only the simulator uses
// it, to close the loop: its room responds to the fan and the relays. With
// real sensors the room itself provides that feedback and this does nothing.
void observeActuation(const Actuation& actuation);

// Asks for a forced recalibration of the CO2 sensor to `referencePpm`. It is
// carried out by the next read(), in the sampling task, because the sensor
// bus must not be used from two tasks. May be called from any task.
void requestCo2Recalibration(uint16_t referencePpm);

}  // namespace sensors
