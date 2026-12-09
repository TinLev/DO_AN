#pragma once

// Discrete PI controller with a bounded output.
//
//   u = clamp(kp * e + I),   I += ki * e * dt
//
// Anti-windup by conditional integration: the integral is frozen while the
// output is saturated, so it does not keep growing during the long periods
// when the actuator is already fully on or fully off.
class PiController {
 public:
  PiController(float kp, float ki, float outputMin, float outputMax);

  // `error` is positive when more actuation is needed. Returns the output.
  float update(float error, float dtS);

  float output() const { return output_; }
  void reset();

 private:
  float kp_;
  float ki_;
  float outputMin_;
  float outputMax_;
  float integral_ = 0.0f;
  float output_ = 0.0f;
};
