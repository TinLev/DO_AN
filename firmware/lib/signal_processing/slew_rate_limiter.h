#pragma once

// Limits how fast the output may follow the input, separately for rising
// and falling.
//
// Used ahead of the CO2 filter to reject local plumes: someone breathing
// near the sensor raises the reading by thousands of ppm within seconds,
// which no linear low-pass can ignore, whereas the air of a whole room
// cannot change faster than a fraction of a ppm per second (occupants'
// CO2 output divided by the room volume). An input that moves faster than
// the limits is therefore not the room, and the output only follows it at
// the limit rate. Slow, genuine changes pass through unaltered.
class SlewRateLimiter {
 public:
  // Limits in units per second; both positive.
  SlewRateLimiter(float maxRisePerS, float maxFallPerS)
      : maxRisePerS_(maxRisePerS), maxFallPerS_(maxFallPerS) {}

  // The first sample is taken as it is.
  float update(float sample, float dtS) {
    if (!primed_) {
      value_ = sample;
      primed_ = true;
      return value_;
    }
    const float change = sample - value_;
    const float maxUp = maxRisePerS_ * dtS;
    const float maxDown = maxFallPerS_ * dtS;
    if (change > maxUp) {
      value_ += maxUp;
    } else if (change < -maxDown) {
      value_ -= maxDown;
    } else {
      value_ = sample;
    }
    return value_;
  }

  float value() const { return value_; }
  void reset() { primed_ = false; }

 private:
  float maxRisePerS_;
  float maxFallPerS_;
  float value_ = 0.0f;
  bool primed_ = false;
};
