#include "record_store.h"

// Needs a file system: the device's flash, or the in-memory stand-in used by
// the host unit tests (test/fakes).
#if defined(ARDUINO) || defined(AQM_HOST_FAKES)

#include <LittleFS.h>
#include <Preferences.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

namespace {

// The directory name carries the record format version: files written with
// another Record layout must never be read with this one. "/q" held the
// 48-byte records without TVOC.
constexpr char kDirectory[] = "/q2";
constexpr char kNvsNamespace[] = "aqm";
constexpr char kNvsBootKey[] = "boot";
constexpr size_t kPathLength = 24;

void segmentPath(uint32_t seq, char* out) {
  snprintf(out, kPathLength, "%s/%08lu.bin", kDirectory, static_cast<unsigned long>(seq));
}

size_t recordsIn(uint32_t seq) {
  char path[kPathLength];
  segmentPath(seq, path);
  File file = LittleFS.open(path, "r");
  if (!file) {
    return 0;
  }
  const size_t count = file.size() / sizeof(Record);
  file.close();
  return count;
}

void removeSegment(uint32_t seq) {
  char path[kPathLength];
  segmentPath(seq, path);
  LittleFS.remove(path);
}

}  // namespace

bool RecordStore::begin() {
  if (!LittleFS.begin(true)) {
    return false;
  }
  LittleFS.mkdir(kDirectory);

  Preferences prefs;
  if (prefs.begin(kNvsNamespace, false)) {
    bootId_ = static_cast<uint16_t>(prefs.getUShort(kNvsBootKey, 0) + 1);
    prefs.putUShort(kNvsBootKey, bootId_);
    prefs.end();
  }

  empty_ = true;
  pending_ = 0;
  readOffset_ = 0;
  lastCount_ = 0;

  File directory = LittleFS.open(kDirectory);
  if (!directory) {
    return false;
  }
  for (File file = directory.openNextFile(); file; file = directory.openNextFile()) {
    // name() is a bare file name or a full path depending on the core version.
    const char* name = file.name();
    const char* slash = strrchr(name, '/');
    const uint32_t seq = strtoul(slash != nullptr ? slash + 1 : name, nullptr, 10);
    pending_ += file.size() / sizeof(Record);
    if (empty_ || seq < firstSeq_) {
      firstSeq_ = seq;
    }
    if (empty_ || seq > lastSeq_) {
      lastSeq_ = seq;
    }
    empty_ = false;
    file.close();
  }
  directory.close();

  if (!empty_) {
    lastCount_ = recordsIn(lastSeq_);
    skipEmptySegments();
  }
  return true;
}

bool RecordStore::append(const Record& record) {
  if (empty_ || lastCount_ >= kRecordsPerSegment) {
    if (!empty_ && lastSeq_ - firstSeq_ + 1 >= kMaxSegments) {
      dropOldestSegment();
    }
    lastSeq_ += 1;
    lastCount_ = 0;
    if (empty_) {
      firstSeq_ = lastSeq_;
      readOffset_ = 0;
      empty_ = false;
    }
  }

  char path[kPathLength];
  segmentPath(lastSeq_, path);
  File file = LittleFS.open(path, "a");
  if (!file) {
    return false;
  }
  const size_t written =
      file.write(reinterpret_cast<const uint8_t*>(&record), sizeof(Record));
  file.close();
  if (written != sizeof(Record)) {
    return false;
  }
  ++lastCount_;
  ++pending_;
  return true;
}

size_t RecordStore::peek(Record* out, size_t maxCount) {
  if (empty_ || maxCount == 0) {
    return 0;
  }
  char path[kPathLength];
  segmentPath(firstSeq_, path);
  File file = LittleFS.open(path, "r");
  if (!file) {
    return 0;
  }
  const size_t available = file.size() / sizeof(Record);
  size_t count = available > readOffset_ ? available - readOffset_ : 0;
  if (count > maxCount) {
    count = maxCount;
  }
  if (count > 0) {
    file.seek(readOffset_ * sizeof(Record));
    const size_t bytes = file.read(reinterpret_cast<uint8_t*>(out), count * sizeof(Record));
    count = bytes / sizeof(Record);
  }
  file.close();
  return count;
}

void RecordStore::drop(size_t n) {
  if (empty_) {
    return;
  }
  const size_t inSegment = recordsIn(firstSeq_);
  const size_t remaining = inSegment > readOffset_ ? inSegment - readOffset_ : 0;
  if (n > remaining) {
    n = remaining;
  }
  readOffset_ += n;
  pending_ -= n;
  skipEmptySegments();
}

void RecordStore::dropOldestSegment() {
  const size_t inSegment = recordsIn(firstSeq_);
  const size_t unsent = inSegment > readOffset_ ? inSegment - readOffset_ : 0;
  pending_ -= unsent;
  overwritten_ += unsent;
  removeSegment(firstSeq_);
  readOffset_ = 0;
  if (firstSeq_ == lastSeq_) {
    empty_ = true;
    lastCount_ = 0;
  } else {
    ++firstSeq_;
  }
}

// Deletes leading segments that have nothing left to read, so that the
// oldest segment always holds at least one pending record.
void RecordStore::skipEmptySegments() {
  while (!empty_ && recordsIn(firstSeq_) <= readOffset_) {
    removeSegment(firstSeq_);
    readOffset_ = 0;
    if (firstSeq_ == lastSeq_) {
      empty_ = true;
      lastCount_ = 0;
    } else {
      ++firstSeq_;
    }
  }
}

#endif  // ARDUINO || AQM_HOST_FAKES
