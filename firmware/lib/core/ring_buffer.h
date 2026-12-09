#pragma once

#include <stddef.h>

// Fixed-capacity FIFO that overwrites the oldest element when full.
template <typename T, size_t N>
class RingBuffer {
 public:
  void push(const T& value) {
    data_[head_] = value;
    head_ = (head_ + 1) % N;
    if (count_ < N) {
      ++count_;
    }
  }

  // Index 0 is the oldest element, size() - 1 the newest.
  const T& operator[](size_t index) const {
    return data_[(head_ + N - count_ + index) % N];
  }

  size_t size() const { return count_; }
  size_t capacity() const { return N; }
  bool full() const { return count_ == N; }

  void clear() {
    head_ = 0;
    count_ = 0;
  }

 private:
  T data_[N] = {};
  size_t head_ = 0;
  size_t count_ = 0;
};
