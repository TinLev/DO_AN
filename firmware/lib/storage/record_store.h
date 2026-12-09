#pragma once

#include <stddef.h>
#include <stdint.h>

#include "record.h"

// Persistent FIFO of records on the internal flash (LittleFS), holding the
// data measured while the network is down until it has been uploaded.
//
// Records are appended to numbered segment files. A segment is deleted once
// all of its records have been dropped, or when the store is full and the
// oldest data has to make room. The read position inside the oldest segment
// is kept in RAM only: after a power loss up to one segment is uploaded
// again, so the receiver must treat (device, timestamp) as a unique key.
//
// Not thread-safe: all calls must come from one task.
class RecordStore {
 public:
  static constexpr size_t kRecordsPerSegment = 60;
  static constexpr uint32_t kMaxSegments = 240;

  bool begin();

  bool append(const Record& record);

  size_t pending() const { return pending_; }

  // Copies up to maxCount of the oldest records without removing them.
  // May return fewer than pending(); call again after drop().
  size_t peek(Record* out, size_t maxCount);

  // Removes the n oldest records, normally those just returned by peek().
  void drop(size_t n);

  // Incremented at every boot; identifies which boot an uptime-based
  // timestamp belongs to.
  uint16_t bootId() const { return bootId_; }

  // Records discarded unsent because the store was full, since boot.
  uint32_t overwritten() const { return overwritten_; }

 private:
  void dropOldestSegment();
  void skipEmptySegments();

  bool empty_ = true;
  uint32_t firstSeq_ = 0;
  uint32_t lastSeq_ = 0;
  size_t lastCount_ = 0;
  size_t readOffset_ = 0;
  size_t pending_ = 0;
  uint16_t bootId_ = 0;
  uint32_t overwritten_ = 0;
};
