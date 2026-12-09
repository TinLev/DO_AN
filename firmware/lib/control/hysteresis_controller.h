#pragma once

// Two-position (on-off) controller with a dead band: switches on when the
// value reaches `onAbove`, off when it falls to `offBelow`, and keeps its
// state in between so that noise around a single limit cannot make the
// output chatter.
class HysteresisController {
 public:
  HysteresisController(float onAbove, float offBelow)
      : onAbove_(onAbove), offBelow_(offBelow) {}

  bool update(float value) {
    if (value >= onAbove_) {
      on_ = true;
    } else if (value <= offBelow_) {
      on_ = false;
    }
    return on_;
  }

  bool isOn() const { return on_; }
  void reset() { on_ = false; }

 private:
  float onAbove_;
  float offBelow_;
  bool on_ = false;
};
