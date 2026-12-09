#pragma once

#include <stddef.h>

// Extrapolates the least-squares straight line through the last `window`
// points. Needs no training, so it is available from the first minutes of
// operation and serves as the reference for the trained model.
class TrendPredictor {
 public:
  explicit TrendPredictor(size_t window) : window_(window < 2 ? 2 : window) {}

  size_t minHistory() const { return window_; }

  // `history` is ordered oldest to newest. Writes the forecast for 1..steps
  // points ahead into `path`. Returns false if the history is too short.
  bool predict(const float* history, size_t length, float* path, size_t steps) const;

 private:
  size_t window_;
};
