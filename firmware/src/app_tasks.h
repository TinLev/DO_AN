#pragma once

namespace app {

// Creates the queues and tasks. Returns false if any allocation failed.
bool start();

// Moves the display to its next screen, as button 1 does.
void showNextDisplayPage();

// Drives the buzzer from the current alert state. Call it every
// config::kBuzzerServicePeriodMs from one task only.
void serviceBuzzer();

// Silences the alert that is sounding, as a key press does.
void muteBuzzer();

// Exercises fan, relays, buzzer and display in turn and reports on the
// serial port. Blocks for about 25 s; call it from the task that services
// the buzzer.
void selfTest();

}  // namespace app
