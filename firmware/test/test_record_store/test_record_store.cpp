// The persistent record queue, exercised against an in-memory file system
// (test/fakes). A "reboot" is a new RecordStore over the same files.

#include <unity.h>

#include "LittleFS.h"
#include "Preferences.h"
#include "record_store.h"

void setUp() {
  fakefs::reset();
  fakenvs::reset();
}

void tearDown() {}

namespace {

constexpr size_t kPerSegment = RecordStore::kRecordsPerSegment;

Record numbered(uint32_t number) {
  Record record = {};
  record.timestampS = number;
  record.co2MeanPpm = static_cast<float>(number);
  return record;
}

void appendRange(RecordStore& store, uint32_t first, uint32_t count) {
  for (uint32_t i = 0; i < count; ++i) {
    TEST_ASSERT_TRUE(store.append(numbered(first + i)));
  }
}

// Reads and drops everything in batches, as the uploader does. Returns the
// number of records and checks that they come out in order starting at `first`.
size_t drainInOrder(RecordStore& store, uint32_t first, size_t batchSize) {
  Record batch[16];
  size_t total = 0;
  for (;;) {
    const size_t count = store.peek(batch, batchSize);
    if (count == 0) {
      break;
    }
    for (size_t i = 0; i < count; ++i) {
      TEST_ASSERT_EQUAL_UINT32(first + total + i, batch[i].timestampS);
    }
    store.drop(count);
    total += count;
  }
  return total;
}

}  // namespace

void test_empty_store() {
  RecordStore store;
  TEST_ASSERT_TRUE(store.begin());
  TEST_ASSERT_EQUAL(0, store.pending());
  Record out[4];
  TEST_ASSERT_EQUAL(0, store.peek(out, 4));
  store.drop(3);   // must be harmless
  TEST_ASSERT_EQUAL(0, store.pending());
}

void test_records_come_back_oldest_first() {
  RecordStore store;
  store.begin();
  appendRange(store, 100, 5);
  TEST_ASSERT_EQUAL(5, store.pending());

  Record out[3];
  TEST_ASSERT_EQUAL(3, store.peek(out, 3));
  TEST_ASSERT_EQUAL_UINT32(100, out[0].timestampS);
  TEST_ASSERT_EQUAL_UINT32(102, out[2].timestampS);
  TEST_ASSERT_EQUAL_FLOAT(102.0f, out[2].co2MeanPpm);
}

void test_peek_does_not_remove_and_drop_does() {
  RecordStore store;
  store.begin();
  appendRange(store, 0, 5);

  Record out[5];
  store.peek(out, 2);
  store.peek(out, 2);
  TEST_ASSERT_EQUAL(5, store.pending());

  store.drop(2);
  TEST_ASSERT_EQUAL(3, store.pending());
  TEST_ASSERT_EQUAL(3, store.peek(out, 5));
  TEST_ASSERT_EQUAL_UINT32(2, out[0].timestampS);
}

void test_a_fully_uploaded_segment_is_deleted() {
  RecordStore store;
  store.begin();
  appendRange(store, 0, kPerSegment + 10);
  TEST_ASSERT_EQUAL(2, fakefs::files().size());

  Record out[16];
  size_t dropped = 0;
  while (dropped < kPerSegment) {
    const size_t count = store.peek(out, 16);
    store.drop(count);
    dropped += count;
  }
  TEST_ASSERT_EQUAL(1, fakefs::files().size());
  TEST_ASSERT_EQUAL(10, store.pending());
}

void test_many_segments_drain_completely_and_in_order() {
  RecordStore store;
  store.begin();
  const uint32_t count = 3 * kPerSegment + 17;
  appendRange(store, 1000, count);

  TEST_ASSERT_EQUAL(count, drainInOrder(store, 1000, 7));
  TEST_ASSERT_EQUAL(0, store.pending());
  TEST_ASSERT_EQUAL(0, fakefs::files().size());

  // The store keeps working after having been emptied.
  appendRange(store, 5000, 3);
  TEST_ASSERT_EQUAL(3, drainInOrder(store, 5000, 16));
}

void test_appending_while_uploading_keeps_the_order() {
  RecordStore store;
  store.begin();
  appendRange(store, 0, 10);

  Record out[4];
  store.drop(store.peek(out, 4));       // 0..3 uploaded
  appendRange(store, 10, 5);            // new data arrives meanwhile
  TEST_ASSERT_EQUAL(11, drainInOrder(store, 4, 4));
}

void test_pending_records_survive_a_reboot_and_boot_id_increments() {
  uint16_t firstBoot = 0;
  {
    RecordStore store;
    store.begin();
    firstBoot = store.bootId();
    appendRange(store, 0, kPerSegment + 25);
  }
  RecordStore afterReboot;
  TEST_ASSERT_TRUE(afterReboot.begin());
  TEST_ASSERT_EQUAL_UINT16(firstBoot + 1, afterReboot.bootId());
  TEST_ASSERT_EQUAL(kPerSegment + 25, afterReboot.pending());
  TEST_ASSERT_EQUAL(kPerSegment + 25, drainInOrder(afterReboot, 0, 16));
}

void test_power_loss_during_upload_resends_at_most_one_segment_and_loses_nothing() {
  {
    RecordStore store;
    store.begin();
    appendRange(store, 0, 2 * kPerSegment);
    Record out[16];
    // The whole first segment and 20 records of the second were uploaded
    // when the power failed.
    size_t dropped = 0;
    while (dropped < kPerSegment + 20) {
      const size_t want = (kPerSegment + 20 - dropped) < 16 ? (kPerSegment + 20 - dropped) : 16;
      const size_t count = store.peek(out, want);
      store.drop(count);
      dropped += count;
    }
    TEST_ASSERT_EQUAL(kPerSegment - 20, store.pending());
  }

  RecordStore afterReboot;
  afterReboot.begin();
  // The first segment is gone for good; the second is sent again from its
  // start, so 20 records are duplicates and none is missing.
  TEST_ASSERT_EQUAL(kPerSegment, afterReboot.pending());
  TEST_ASSERT_EQUAL(kPerSegment, drainInOrder(afterReboot, kPerSegment, 16));
}

void test_when_full_the_oldest_segment_makes_room() {
  RecordStore store;
  store.begin();
  const uint32_t capacity = RecordStore::kMaxSegments * kPerSegment;
  appendRange(store, 0, capacity);
  TEST_ASSERT_EQUAL(capacity, store.pending());
  TEST_ASSERT_EQUAL_UINT32(0, store.overwritten());

  appendRange(store, capacity, 1);
  TEST_ASSERT_EQUAL_UINT32(kPerSegment, store.overwritten());
  TEST_ASSERT_EQUAL(capacity - kPerSegment + 1, store.pending());
  TEST_ASSERT_EQUAL(RecordStore::kMaxSegments, fakefs::files().size());

  Record out[1];
  store.peek(out, 1);
  TEST_ASSERT_EQUAL_UINT32(kPerSegment, out[0].timestampS);   // oldest surviving record
}

void test_overwritten_counts_only_records_not_yet_uploaded() {
  RecordStore store;
  store.begin();
  const uint32_t capacity = RecordStore::kMaxSegments * kPerSegment;
  appendRange(store, 0, capacity);

  Record out[16];
  store.drop(store.peek(out, 16));      // 16 of the oldest segment were uploaded
  appendRange(store, capacity, 1);
  TEST_ASSERT_EQUAL_UINT32(kPerSegment - 16, store.overwritten());
}

void test_a_failed_write_is_reported_and_changes_nothing() {
  RecordStore store;
  store.begin();
  appendRange(store, 0, 3);

  fakefs::failWrites() = true;
  TEST_ASSERT_FALSE(store.append(numbered(3)));
  TEST_ASSERT_EQUAL(3, store.pending());

  fakefs::failWrites() = false;
  TEST_ASSERT_TRUE(store.append(numbered(3)));
  TEST_ASSERT_EQUAL(4, drainInOrder(store, 0, 16));
}

void test_a_torn_last_record_is_ignored() {
  {
    RecordStore store;
    store.begin();
    appendRange(store, 0, 3);
  }
  // Power failed in the middle of writing a fourth record.
  TEST_ASSERT_EQUAL(1, fakefs::files().size());
  std::vector<uint8_t>& content = fakefs::files().begin()->second;
  content.insert(content.end(), 20, 0xAB);

  RecordStore afterReboot;
  afterReboot.begin();
  TEST_ASSERT_EQUAL(3, afterReboot.pending());
  TEST_ASSERT_EQUAL(3, drainInOrder(afterReboot, 0, 16));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_empty_store);
  RUN_TEST(test_records_come_back_oldest_first);
  RUN_TEST(test_peek_does_not_remove_and_drop_does);
  RUN_TEST(test_a_fully_uploaded_segment_is_deleted);
  RUN_TEST(test_many_segments_drain_completely_and_in_order);
  RUN_TEST(test_appending_while_uploading_keeps_the_order);
  RUN_TEST(test_pending_records_survive_a_reboot_and_boot_id_increments);
  RUN_TEST(test_power_loss_during_upload_resends_at_most_one_segment_and_loses_nothing);
  RUN_TEST(test_when_full_the_oldest_segment_makes_room);
  RUN_TEST(test_overwritten_counts_only_records_not_yet_uploaded);
  RUN_TEST(test_a_failed_write_is_reported_and_changes_nothing);
  RUN_TEST(test_a_torn_last_record_is_ignored);
  return UNITY_END();
}
