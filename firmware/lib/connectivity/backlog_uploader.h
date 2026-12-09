#pragma once

#include <stddef.h>

#include "mqtt_publisher.h"
#include "record_store.h"

// Sends stored records, oldest first, once the link is back. A record is
// removed from the store only after the broker has acknowledged it (QoS 1).
// The caller must hold whatever lock protects the store while service() runs.
class BacklogUploader {
 public:
  BacklogUploader(RecordStore& store, MqttPublisher& mqtt, const char* topic);

  // Uploads at most one batch. Returns the number of records sent.
  size_t service();

 private:
  static constexpr size_t kBatchRecords = 8;
  static constexpr size_t kPayloadBytes = 384;

  RecordStore& store_;
  MqttPublisher& mqtt_;
  const char* topic_;
};
