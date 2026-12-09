#include "pi_controller.h"

PiController::PiController(float kp, float ki, float outputMin, float outputMax)
    : kp_(kp), ki_(ki), outputMin_(outputMin), outputMax_(outputMax), output_(outputMin) {}

float PiController::update(float error, float dtS) {
  const float integralStep = ki_ * error * dtS;
  const float unclamped = kp_ * error + integral_ + integralStep;

  if (unclamped > outputMax_) {
    output_ = outputMax_;
  } else if (unclamped < outputMin_) {
    output_ = outputMin_;
  } else {
    output_ = unclamped;
    integral_ += integralStep;
  }
  return output_;
}

void PiController::reset() {
  integral_ = 0.0f;
  output_ = outputMin_;
}
