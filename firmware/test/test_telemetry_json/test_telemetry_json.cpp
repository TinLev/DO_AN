// The MQTT payloads, checked against docs/interfaces/mqtt_topics.md by
// parsing them back.

#include <math.h>
#include <string.h>

#include <ArduinoJson.h>
#include <unity.h>

#include "telemetry_json.h"

void setUp() {}
void tearDown() {}

namespace {

Measurement typicalMeasurement() {
  Measurement m = {};
  m.co2Ppm = 612.4f;
  m.pm1UgM3 = NAN;
  m.pm25UgM3 = NAN;
  m.pm10UgM3 = NAN;
  m.tvocPpb = 231.0f;
  m.temperatureC = 27.348f;
  m.humidityPct = 61.23f;
  m.pressureHpa = NAN;
  m.occupied = true;
  return m;
}

// A typical sample: no dust sensor, no long forecast yet.
telemetry::LiveSample typicalSample() {
  telemetry::LiveSample sample = {};
  sample.raw = typicalMeasurement();
  sample.co2Filtered = 608.44f;
  sample.pm25Filtered = NAN;
  sample.tvocFiltered = 228.6f;
  sample.co2ForecastShort = 655.4f;
  sample.co2ForecastLong = NAN;
  sample.co2Level = "normal";
  sample.vocLevel = "normal";
  return sample;
}

}  // namespace

void test_live_message_fields_and_rounding() {
  char payload[384];
  const size_t length =
      telemetry::formatLive(typicalSample(), {1794900000u, true}, payload, sizeof(payload));
  TEST_ASSERT_TRUE(length > 0);
  TEST_ASSERT_EQUAL(strlen(payload), length);

  JsonDocument doc;
  TEST_ASSERT_TRUE(deserializeJson(doc, payload) == DeserializationError::Ok);
  TEST_ASSERT_EQUAL_UINT32(1794900000u, doc["ts"].as<uint32_t>());
  TEST_ASSERT_TRUE(doc["up"].isNull());
  TEST_ASSERT_EQUAL_FLOAT(612.0f, doc["co2"].as<float>());
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 608.4f, doc["co2_f"].as<float>());
  TEST_ASSERT_EQUAL_FLOAT(655.0f, doc["co2_p15"].as<float>());
  TEST_ASSERT_EQUAL_FLOAT(231.0f, doc["tvoc"].as<float>());
  TEST_ASSERT_EQUAL_FLOAT(229.0f, doc["tvoc_f"].as<float>());
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 27.35f, doc["temp"].as<float>());
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 61.2f, doc["rh"].as<float>());
  TEST_ASSERT_EQUAL(1, doc["occ"].as<int>());
  TEST_ASSERT_EQUAL_STRING("normal", doc["level"].as<const char*>());
  TEST_ASSERT_EQUAL_STRING("normal", doc["voc_level"].as<const char*>());
}

void test_missing_values_are_null_not_nan() {
  telemetry::LiveSample sample = typicalSample();
  sample.raw.tvocPpb = NAN;
  sample.tvocFiltered = NAN;
  sample.co2ForecastShort = NAN;
  char payload[384];
  telemetry::formatLive(sample, {1794900000u, true}, payload, sizeof(payload));
  // "nan" is not valid JSON; a strict parser on the server would reject it.
  TEST_ASSERT_NULL(strstr(payload, "nan"));
  TEST_ASSERT_NULL(strstr(payload, "NaN"));
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"pm25\":null"));
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"press\":null"));
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"co2_p30\":null"));
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"tvoc\":null"));
  TEST_ASSERT_NOT_NULL(strstr(payload, "\"tvoc_f\":null"));
}

void test_without_wall_clock_the_uptime_is_sent_instead() {
  char payload[384];
  telemetry::formatLive(typicalSample(), {125u, false}, payload, sizeof(payload));
  JsonDocument doc;
  deserializeJson(doc, payload);
  TEST_ASSERT_TRUE(doc["ts"].isNull());
  TEST_ASSERT_EQUAL_UINT32(125u, doc["up"].as<uint32_t>());
}

void test_backlog_record() {
  Record record = {};
  record.bootId = 7;
  record.flags = recordflags::kAggregated | recordflags::kEpochTime;
  record.sampleCount = 60;
  record.co2MeanPpm = 640.24f;
  record.co2MinPpm = 612.0f;
  record.co2MaxPpm = 671.0f;
  record.pm25MeanUgM3 = NAN;
  record.pm25MinUgM3 = NAN;
  record.pm25MaxUgM3 = NAN;
  record.temperatureC = 27.31f;
  record.humidityPct = 61.4f;
  record.pressureHpa = NAN;
  record.occupiedFraction = 0.25f;
  record.tvocMeanPpb = 310.4f;

  char payload[384];
  TEST_ASSERT_TRUE(telemetry::formatRecord(record, {1794900060u, true}, payload,
                                           sizeof(payload)) > 0);
  JsonDocument doc;
  TEST_ASSERT_TRUE(deserializeJson(doc, payload) == DeserializationError::Ok);
  TEST_ASSERT_EQUAL_UINT32(1794900060u, doc["ts"].as<uint32_t>());
  TEST_ASSERT_TRUE(doc["boot"].isNull());
  TEST_ASSERT_EQUAL(1, doc["agg"].as<int>());
  TEST_ASSERT_EQUAL(60, doc["n"].as<int>());
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 640.2f, doc["co2_f"].as<float>());
  TEST_ASSERT_TRUE(doc["co2"].isNull());
  TEST_ASSERT_EQUAL_FLOAT(612.0f, doc["co2_min"].as<float>());
  TEST_ASSERT_EQUAL_FLOAT(671.0f, doc["co2_max"].as<float>());
  TEST_ASSERT_TRUE(doc["pm25"].isNull());
  TEST_ASSERT_EQUAL_FLOAT(310.0f, doc["tvoc_f"].as<float>());
  TEST_ASSERT_EQUAL_FLOAT(0.25f, doc["occ"].as<float>());
}

void test_backlog_record_from_an_earlier_boot_carries_uptime_and_boot() {
  Record record = {};
  record.bootId = 7;
  record.flags = recordflags::kAggregated;
  record.sampleCount = 60;
  record.co2MeanPpm = 700.0f;

  char payload[384];
  telemetry::formatRecord(record, {3600u, false}, payload, sizeof(payload));
  JsonDocument doc;
  deserializeJson(doc, payload);
  TEST_ASSERT_TRUE(doc["ts"].isNull());
  TEST_ASSERT_EQUAL_UINT32(3600u, doc["up"].as<uint32_t>());
  TEST_ASSERT_EQUAL(7, doc["boot"].as<int>());
}

void test_alert_message() {
  char payload[200];
  TEST_ASSERT_TRUE(telemetry::formatAlert("co2", "normal", "notice", 1003.24f,
                                          {1794900123u, true}, payload, sizeof(payload)) > 0);
  JsonDocument doc;
  deserializeJson(doc, payload);
  TEST_ASSERT_EQUAL_STRING("co2", doc["quantity"].as<const char*>());
  TEST_ASSERT_EQUAL_STRING("normal", doc["from"].as<const char*>());
  TEST_ASSERT_EQUAL_STRING("notice", doc["to"].as<const char*>());
  TEST_ASSERT_FLOAT_WITHIN(1e-3f, 1003.2f, doc["value"].as<float>());
}

void test_a_buffer_that_is_too_small_yields_nothing() {
  char payload[40];
  TEST_ASSERT_EQUAL(0, telemetry::formatLive(typicalSample(), {1794900000u, true}, payload,
                                             sizeof(payload)));
}

void test_payloads_fit_the_firmware_buffers() {
  // Worst case: every field present with long values.
  telemetry::LiveSample sample = {};
  sample.raw.co2Ppm = 4999.0f;
  sample.raw.pm1UgM3 = 999.9f;
  sample.raw.pm25UgM3 = 999.9f;
  sample.raw.pm10UgM3 = 999.9f;
  sample.raw.tvocPpb = 99999.0f;
  sample.raw.temperatureC = -12.34f;
  sample.raw.humidityPct = 100.0f;
  sample.raw.pressureHpa = 1013.2f;
  sample.raw.occupied = true;
  sample.co2Filtered = 4999.9f;
  sample.pm25Filtered = 999.9f;
  sample.tvocFiltered = 99999.0f;
  sample.co2ForecastShort = 4999.0f;
  sample.co2ForecastLong = 4999.0f;
  sample.co2Level = "critical";
  sample.vocLevel = "critical";
  char payload[384];
  const size_t length =
      telemetry::formatLive(sample, {4294967295u, true}, payload, sizeof(payload));
  TEST_ASSERT_TRUE(length > 0);
  // The MQTT client buffer is 512 bytes including the topic and header.
  TEST_ASSERT_TRUE(length < 384);

  Record record = {};
  record.bootId = 65535;
  record.flags = recordflags::kAggregated;
  record.sampleCount = 60;
  record.co2MeanPpm = 4999.9f;
  record.co2MinPpm = 4999.0f;
  record.co2MaxPpm = 4999.0f;
  record.pm25MeanUgM3 = 999.9f;
  record.pm25MinUgM3 = 999.9f;
  record.pm25MaxUgM3 = 999.9f;
  record.temperatureC = -12.34f;
  record.humidityPct = 100.0f;
  record.pressureHpa = 1013.2f;
  record.occupiedFraction = 0.33f;
  record.tvocMeanPpb = 99999.0f;
  const size_t recordLength =
      telemetry::formatRecord(record, {4294967295u, false}, payload, sizeof(payload));
  TEST_ASSERT_TRUE(recordLength > 0);
  TEST_ASSERT_TRUE(recordLength < 384);
}

int main(int, char**) {
  UNITY_BEGIN();
  RUN_TEST(test_live_message_fields_and_rounding);
  RUN_TEST(test_missing_values_are_null_not_nan);
  RUN_TEST(test_without_wall_clock_the_uptime_is_sent_instead);
  RUN_TEST(test_backlog_record);
  RUN_TEST(test_backlog_record_from_an_earlier_boot_carries_uptime_and_boot);
  RUN_TEST(test_alert_message);
  RUN_TEST(test_a_buffer_that_is_too_small_yields_nothing);
  RUN_TEST(test_payloads_fit_the_firmware_buffers);
  return UNITY_END();
}
