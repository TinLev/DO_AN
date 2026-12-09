#include <math.h>

#include <unity.h>

#include "offline_aggregator.h"

void setUp() {}
void tearDown() {}

namespace {

Measurement sample(float co2, float pm25, float temperature, bool occupied) {
  Measurement m = {};
  m.co2Ppm = co2;
  m.pm25UgM3 = pm25;
  m.tvocPpb = NAN;
  m.temperatureC = temperature;
  m.humidityPct = 60.0f;
  m.pressureHpa = NAN;
  m.occupied = occupied;
  return m;
}

// Feeds a sample whose filtered CO2 equals the raw value.
bool feed(OfflineAggregator& aggregator, const Measurement& m, Record& out) {
  return aggregator.add(m, m.co2Ppm, m.tvocPpb, out);
}

}  // namespace

void test_window_reduces_to_mean_min_max() {
  OfflineAggregator aggregator(4);
  Record record = {};
  TEST_ASSERT_FALSE(feed(aggregator, sample(600, 10, 27.0f, false), record));
  TEST_ASSERT_FALSE(feed(aggregator, sample(620, 12, 27.2f, true), record));
  TEST_ASSERT_FALSE(feed(aggregator, sample(640, 50, 27.4f, true), record));
  TEST_ASSERT_TRUE(feed(aggregator, sample(660, 8, 27.6f, true), record));

  TEST_ASSERT_EQUAL_UINT8(recordflags::kAggregated, record.flags);
  TEST_ASSERT_EQUAL_UINT8(4, record.sampleCount);
  TEST_ASSERT_EQUAL_FLOAT(630.0f, record.co2MeanPpm);
  TEST_ASSERT_EQUAL_FLOAT(600.0f, record.co2MinPpm);
  TEST_ASSERT_EQUAL_FLOAT(660.0f, record.co2MaxPpm);
  TEST_ASSERT_EQUAL_FLOAT(20.0f, record.pm25MeanUgM3);
  TEST_ASSERT_EQUAL_FLOAT(8.0f, record.pm25MinUgM3);
  TEST_ASSERT_EQUAL_FLOAT(50.0f, record.pm25MaxUgM3);
  TEST_ASSERT_FLOAT_WITHIN(1e-4f, 27.3f, record.temperatureC);
  TEST_ASSERT_EQUAL_FLOAT(0.75f, record.occupiedFraction);
}

void test_missing_values_are_skipped_not_averaged_in() {
  OfflineAggregator aggregator(3);
  Record record = {};
  feed(aggregator, sample(600, NAN, 27.0f, false), record);
  feed(aggregator, sample(NAN, NAN, 27.0f, false), record);
  TEST_ASSERT_TRUE(feed(aggregator, sample(700, NAN, 27.0f, false), record));

  TEST_ASSERT_EQUAL_FLOAT(650.0f, record.co2MeanPpm);     // mean of the two valid samples
  TEST_ASSERT_EQUAL_UINT8(3, record.sampleCount);
  TEST_ASSERT_TRUE(isnan(record.pm25MeanUgM3));           // never measured in this window
  TEST_ASSERT_TRUE(isnan(record.pm25MinUgM3));
  TEST_ASSERT_TRUE(isnan(record.pressureHpa));
}

void test_each_window_starts_fresh() {
  OfflineAggregator aggregator(2);
  Record record = {};
  feed(aggregator, sample(1000, 5, 27.0f, true), record);
  feed(aggregator, sample(1000, 5, 27.0f, true), record);

  feed(aggregator, sample(400, 1, 20.0f, false), record);
  TEST_ASSERT_TRUE(feed(aggregator, sample(500, 3, 22.0f, false), record));
  TEST_ASSERT_EQUAL_FLOAT(450.0f, record.co2MeanPpm);
  TEST_ASSERT_EQUAL_FLOAT(500.0f, record.co2MaxPpm);
  TEST_ASSERT_EQUAL_FLOAT(0.0f, record.occupiedFraction);
}

void test_reset_discards_a_partial_window() {
  OfflineAggregator aggregator(2);
  Record record = {};
  feed(aggregator, sample(2000, 5, 27.0f, true), record);
  aggregator.reset();
  TEST_ASSERT_FALSE(feed(aggregator, sample(600, 5, 27.0f, false), record));
  TEST_ASSERT_TRUE(feed(aggregator, sample(700, 5, 27.0f, false), record));
  TEST_ASSERT_EQUAL_FLOAT(650.0f, record.co2MeanPpm);
}

void test_co2_mean_follows_the_filtered_signal_and_extremes_the_raw_one() {
  OfflineAggregator aggregator(3);
  Record record = {};
  // A breath plume: the raw value jumps, the filtered one barely moves.
  aggregator.add(sample(450, 5, 27.0f, true), 450.0f, NAN, record);
  aggregator.add(sample(2400, 5, 27.0f, true), 451.0f, NAN, record);
  TEST_ASSERT_TRUE(aggregator.add(sample(455, 5, 27.0f, true), 452.0f, NAN, record));

  TEST_ASSERT_EQUAL_FLOAT(451.0f, record.co2MeanPpm);
  TEST_ASSERT_EQUAL_FLOAT(450.0f, record.co2MinPpm);
  TEST_ASSERT_EQUAL_FLOAT(2400.0f, record.co2MaxPpm);
}

void test_tvoc_mean_is_that_of_the_filtered_signal() {
  OfflineAggregator aggregator(3);
  Record record = {};
  aggregator.add(sample(450, 5, 27.0f, true), 450.0f, 200.0f, record);
  aggregator.add(sample(450, 5, 27.0f, true), 450.0f, NAN, record);  // sensor skipped a cycle
  TEST_ASSERT_TRUE(aggregator.add(sample(450, 5, 27.0f, true), 450.0f, 300.0f, record));
  TEST_ASSERT_EQUAL_FLOAT(250.0f, record.tvocMeanPpb);
}

void test_tvoc_is_missing_when_the_sensor_is_absent() {
  OfflineAggregator aggregator(2);
  Record record = {};
  feed(aggregator, sample(450, 5, 27.0f, true), record);
  TEST_ASSERT_TRUE(feed(aggregator, sample(450, 5, 27.0f, true), record));
  TEST_ASSERT_TRUE(isnan(record.tvocMeanPpb));
}

void test_record_size_is_the_documented_on_disk_size() {
  TEST_ASSERT_EQUAL(52, sizeof(Record));
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_window_reduces_to_mean_min_max);
  RUN_TEST(test_missing_values_are_skipped_not_averaged_in);
  RUN_TEST(test_each_window_starts_fresh);
  RUN_TEST(test_reset_discards_a_partial_window);
  RUN_TEST(test_co2_mean_follows_the_filtered_signal_and_extremes_the_raw_one);
  RUN_TEST(test_tvoc_mean_is_that_of_the_filtered_signal);
  RUN_TEST(test_tvoc_is_missing_when_the_sensor_is_absent);
  RUN_TEST(test_record_size_is_the_documented_on_disk_size);
  return UNITY_END();
}
