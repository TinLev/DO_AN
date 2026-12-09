// Device only: depends on the Arduino network stack.
#if defined(ARDUINO)

#include "backlog_uploader.h"

#include "telemetry_json.h"
#include "time_source.h"

BacklogUploader::BacklogUploader(RecordStore& store, MqttPublisher& mqtt, const char* topic)
    : store_(store), mqtt_(mqtt), topic_(topic) {}

size_t BacklogUploader::service() {
  if (store_.pending() == 0) {
    return 0;
  }

  Record batch[kBatchRecords];
  const size_t count = store_.peek(batch, kBatchRecords);

  size_t sent = 0;
  for (; sent < count; ++sent) {
    const Record& record = batch[sent];
    timesource::Stamp stamp = {record.timestampS,
                               (record.flags & recordflags::kEpochTime) != 0};

    if (!stamp.isEpoch && record.bootId == store_.bootId()) {
      // Measured during this boot before the clock was known: convert now,
      // or wait until the clock has been set.
      if (!timesource::hasEpoch()) {
        break;
      }
      stamp = {timesource::toEpoch(record.timestampS), true};
    }
    // A record from an earlier boot without wall-clock time cannot be placed
    // exactly; it is sent with its uptime and boot number instead.

    char payload[kPayloadBytes];
    if (telemetry::formatRecord(record, stamp, payload, sizeof(payload)) == 0) {
      continue;
    }
    if (!mqtt_.publish(topic_, payload, 1)) {
      break;
    }
  }

  store_.drop(sent);
  return sent;
}

#endif  // ARDUINO
