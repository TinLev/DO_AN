#include "app_tasks.h"

#include <atomic>

#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <freertos/FreeRTOS.h>
#include <freertos/queue.h>
#include <freertos/semphr.h>
#include <freertos/task.h>

#include "app_config.h"
#include "backlog_uploader.h"
#include "board_pins.h"
#include "buzzer_sequencer.h"
#include "climate_control.h"
#include "digital_output.h"
#include "co2_forecaster.h"
#include "forecast_coefficients.h"
#include "iir_filter.h"
#include "kalman_filter.h"
#include "measurement.h"
#include "median_filter.h"
#include "mqtt_publisher.h"
#include "offline_aggregator.h"
#include "push_button.h"
#include "record_store.h"
#include "round_display.h"
#include "sensor_hub.h"
#include "slew_rate_limiter.h"
#include "telemetry_json.h"
#include "threshold_monitor.h"
#include "time_source.h"
#include "time_sync.h"
#include "ui_controller.h"
#include "ui_pages.h"
#include "wifi_manager.h"

#if __has_include("secrets.h")
#include "secrets.h"
#define AQM_NETWORK_ENABLED 1
#else
#define AQM_NETWORK_ENABLED 0
#endif

namespace {

constexpr UBaseType_t kSamplingPriority = 3;
constexpr UBaseType_t kProcessingPriority = 2;
constexpr UBaseType_t kBackgroundPriority = 1;
constexpr uint32_t kTaskStackBytes = 4096;
// Formatted floating-point output, file system and network calls all need
// a deeper stack than the bare sampling loop.
constexpr uint32_t kIoTaskStackBytes = 8192;
// The TLS handshake runs on the comms task's stack and needs several kB more.
constexpr uint32_t kCommsTaskStackBytes = 12288;
constexpr UBaseType_t kQueueLength = 8;
// The storage task can wait for the comms task while a backlog batch is
// being acknowledged (a few seconds); this queue must cover that.
constexpr UBaseType_t kStorageQueueLength = 64;

struct StoredSample {
  Measurement raw;
  float co2Filtered;
  float tvocFiltered;
};

struct UplinkSample {
  Measurement raw;
  float co2Filtered;
  float pm25Filtered;
  float tvocFiltered;
  float co2ForecastShort;
  float co2ForecastLong;
  AlertLevel level;
  AlertLevel previousLevel;
  AlertLevel vocLevel;
  AlertLevel previousVocLevel;
};

QueueHandle_t measurementQueue = nullptr;
QueueHandle_t storageQueue = nullptr;
QueueHandle_t uplinkQueue = nullptr;
volatile uint32_t droppedSamples = 0;

// The store is written by the storage task and drained by the comms task.
RecordStore recordStore;
SemaphoreHandle_t storeMutex = nullptr;
bool storeReady = false;

// True while the MQTT session is up. Written by the comms task only.
std::atomic<bool> linkUp{false};
std::atomic<bool> wifiConnected{false};
// Records waiting in the store, for the display.
std::atomic<uint32_t> pendingRecords{0};

// Holds the latest snapshot only: the display never needs an older one.
QueueHandle_t displayQueue = nullptr;
std::atomic<bool> nextPageRequested{false};

// Inputs of the buzzer, written by the processing and display tasks. The
// buzzer itself is only touched from app::serviceBuzzer().
std::atomic<uint8_t> worstAlertLevel{0};
std::atomic<bool> earlyWarningActive{false};
std::atomic<bool> muteRequested{false};
std::atomic<bool> chirpRequested{false};

DigitalOutput buzzerPin(pins::kBuzzer, config::kBuzzerActiveLow);
BuzzerSequencer buzzerSequencer({config::kBuzzerBeepMs, config::kBuzzerGapMs,
                                 config::kBuzzerEarlyWarningBeepMs,
                                 config::kBuzzerWarningRepeatMs,
                                 config::kBuzzerCriticalRepeatMs});

// Highest priority so that slow consumers never shift the sampling instants.
void samplingTask(void*) {
  TickType_t lastWake = xTaskGetTickCount();
  for (;;) {
    vTaskDelayUntil(&lastWake, pdMS_TO_TICKS(config::kSamplePeriodMs));

    Measurement m = {};
    m.uptimeMs = millis();
    if (!sensors::read(m)) {
      continue;
    }
    if (xQueueSend(measurementQueue, &m, 0) != pdTRUE) {
      droppedSamples = droppedSamples + 1;
    }
  }
}

void processingTask(void*) {
  SlewRateLimiter co2Limiter(config::kCo2MaxRisePpmPerS, config::kCo2MaxFallPpmPerS);
  ScalarKalmanFilter co2Filter(config::kCo2ProcessVariance,
                               config::kCo2MeasurementVariance);
  MedianFilter<5> pm25Despike;
  FirstOrderLowPass pm25Smooth(config::kPm25LowPassAlpha);
  ThresholdMonitor co2Monitor(config::kCo2NoticePpm, config::kCo2WarningPpm,
                              config::kCo2CriticalPpm, config::kCo2HysteresisPpm);
  MedianFilter<5> tvocDespike;
  FirstOrderLowPass tvocSmooth(config::kTvocLowPassAlpha);
  ThresholdMonitor vocMonitor(config::kTvocNoticePpb, config::kTvocWarningPpb,
                              config::kTvocCriticalPpb, config::kTvocHysteresisPpb);
  // Static: the forecaster holds its history and is too large for the stack.
  static Co2Forecaster forecaster({
      config::kForecastStepSamples,
      config::kForecastStepMinutes,
      config::kForecastShortMinutes,
      config::kForecastLongMinutes,
      config::kControlLeadMinutes,
      config::kForecastMethod,
      config::kTrendWindowMinutes,
      coeffs::kArLags,
      coeffs::kArOrder,
      coeffs::kArIntercept,
      coeffs::kArExogGain,
      {config::kCo2NoticePpm, config::kCo2WarningPpm, config::kCo2CriticalPpm},
      config::kDriftWindowMinutes,
      config::kDriftLevelMinutes,
      config::kDriftMinWindowMinutes,
      config::kDriftGain,
      config::kEarlyWarningConfirmMinutes,
      config::kEtaHorizonMinutes,
  });

  uint32_t previousUptimeMs = 0;
  uint32_t maxJitterMs = 0;
  uint32_t samplesSinceReport = 0;
  uint32_t samplesSinceUplink = 0;
  bool havePrevious = false;
  bool warmupOver = false;

  Serial.println("uptime_ms,co2_raw,co2_filt,pm25_raw,pm25_filt,"
                 "temp_c,rh_pct,press_hpa,occupied,co2_level,fan_pct,purifier,hum_relay,"
                 "tvoc_raw,tvoc_filt,voc_level");

  const float stepS = static_cast<float>(config::kSamplePeriodMs) / 1000.0f;

  for (;;) {
    Measurement m;
    if (xQueueReceive(measurementQueue, &m, portMAX_DELAY) != pdTRUE) {
      continue;
    }

    // A missing reading (NaN) must not enter a filter: it would corrupt the
    // filter state for every sample that follows.
    const float co2Filtered =
        isnan(m.co2Ppm) ? NAN : co2Filter.update(co2Limiter.update(m.co2Ppm, stepS));
    const float pm25Filtered =
        isnan(m.pm25UgM3) ? NAN : pm25Smooth.update(pm25Despike.update(m.pm25UgM3));

    const float tvocFiltered =
        isnan(m.tvocPpb) ? NAN : tvocSmooth.update(tvocDespike.update(m.tvocPpb));

    // The first readings after a (re)boot cannot be trusted: the sensor is
    // still conditioning and the filter has no prior state to limit the first
    // sample against. While warming up, hold the alerts at Normal, keep
    // the readings out of the forecast, and hold the CO2 control loop (a
    // false-high warm-up reading must not drive the fan); data is still logged.
    const bool warmingUp = m.uptimeMs < config::kSensorWarmupMs;
    if (!warmingUp && !warmupOver) {
      warmupOver = true;
      Serial.printf("# co2 warm-up over at %lu ms; alerts live\n",
                    static_cast<unsigned long>(m.uptimeMs));
    }

    const AlertLevel before = co2Monitor.level();
    const AlertLevel after =
        isnan(co2Filtered) ? before : co2Monitor.update(co2Filtered, warmingUp);
    const AlertLevel vocBefore = vocMonitor.level();
    const AlertLevel vocAfter =
        isnan(tvocFiltered) ? vocBefore : vocMonitor.update(tvocFiltered, warmingUp);

    // The limit whose alert is active now; the forecast looks at the next one.
    const float latchedLimit = after == AlertLevel::Critical  ? config::kCo2CriticalPpm
                               : after == AlertLevel::Warning ? config::kCo2WarningPpm
                               : after == AlertLevel::Notice  ? config::kCo2NoticePpm
                                                              : NAN;
    const bool forecastChanged =
        warmingUp ? false : forecaster.update(co2Filtered, m.occupied, latchedLimit);
    const Co2Forecast& prediction = forecaster.latest();
    const float co2AtControlLead = prediction.valid ? prediction.atControlLead : NAN;

    worstAlertLevel = static_cast<uint8_t>(after > vocAfter ? after : vocAfter);
    earlyWarningActive = !warmingUp && prediction.valid && prediction.warning.active;

    // During warm-up pass NaN for CO2 so the control loop holds its previous
    // output (fan off) instead of reacting to an untrusted reading.
    const float co2ForControl = warmingUp ? NAN : co2Filtered;
    const Actuation actuation =
        climate::update(m, co2ForControl, pm25Filtered, co2AtControlLead, stepS);
    sensors::observeActuation(actuation);

    Serial.printf("%lu,%.0f,%.1f,%.1f,%.1f,%.2f,%.1f,%.1f,%d,%s,%.0f,%d,%d,%.0f,%.0f,%s\n",
                  static_cast<unsigned long>(m.uptimeMs), m.co2Ppm, co2Filtered,
                  m.pm25UgM3, pm25Filtered,
                  m.temperatureC, m.humidityPct, m.pressureHpa,
                  m.occupied ? 1 : 0, toString(after),
                  100.0f * actuation.fanFraction, actuation.purifierOn ? 1 : 0,
                  actuation.humidityRelayOn ? 1 : 0,
                  m.tvocPpb, tvocFiltered, toString(vocAfter));

    // Lines starting with '#' are events and diagnostics, not data rows.
    if (after != before) {
      Serial.printf("# alert co2 %s -> %s at %.0f ppm\n", toString(before),
                    toString(after), co2Filtered);
    }
    if (vocAfter != vocBefore) {
      Serial.printf("# alert voc %s -> %s at %.0f ppb\n", toString(vocBefore),
                    toString(vocAfter), tvocFiltered);
    }

    // eta_min is the time until the forecast reaches `limit`; 0 = not expected
    // within the forecast horizon.
    if (forecastChanged && prediction.valid) {
      Serial.printf("# forecast co2 now=%.0f p%u=%.0f p%u=%.0f limit=%.0f eta_min=%u\n",
                    prediction.current,
                    static_cast<unsigned>(config::kForecastShortMinutes), prediction.shortTerm,
                    static_cast<unsigned>(config::kForecastLongMinutes), prediction.longTerm,
                    prediction.warning.limit,
                    static_cast<unsigned>(prediction.warning.minutesToLimit));
    }

    if (storageQueue != nullptr) {
      const StoredSample stored = {m, co2Filtered, tvocFiltered};
      xQueueSend(storageQueue, &stored, 0);
    }

    if (displayQueue != nullptr) {
      UiSnapshot shown = {};
      shown.co2Ppm = co2Filtered;
      shown.co2Level = after;
      shown.co2ForecastPpm = prediction.valid ? prediction.shortTerm : NAN;
      shown.forecastMinutes = config::kForecastShortMinutes;
      shown.warningActive = prediction.valid && prediction.warning.active;
      shown.minutesToLimit = prediction.warning.minutesToLimit;
      shown.warningLimitPpm = prediction.warning.limit;
      shown.etaMinutes = prediction.valid ? prediction.etaMinutes : 0;
      shown.etaLimitPpm = prediction.etaLimit;
      shown.temperatureC = m.temperatureC;
      shown.humidityPct = m.humidityPct;
      shown.pm25UgM3 = pm25Filtered;
      shown.tvocPpb = tvocFiltered;
      shown.vocLevel = vocAfter;
      shown.fanFraction = actuation.fanFraction;
      shown.fanRpm = climate::fanRpm();
      shown.purifierOn = actuation.purifierOn;
      shown.humidityRelayOn = actuation.humidityRelayOn;
      shown.wifiUp = wifiConnected;
      shown.linkUp = linkUp;
      shown.pendingRecords = pendingRecords;
      shown.uptimeS = m.uptimeMs / 1000;
      xQueueOverwrite(displayQueue, &shown);
    }

    // Live messages are decimated; an alert change is sent immediately.
    ++samplesSinceUplink;
    const bool levelChanged = after != before || vocAfter != vocBefore;
    if (uplinkQueue != nullptr &&
        (samplesSinceUplink >= config::kUploadPeriodSamples || levelChanged)) {
      const UplinkSample sample = {m,
                                   co2Filtered,
                                   pm25Filtered,
                                   tvocFiltered,
                                   prediction.valid ? prediction.shortTerm : NAN,
                                   prediction.valid ? prediction.longTerm : NAN,
                                   after,
                                   before,
                                   vocAfter,
                                   vocBefore};
      xQueueSend(uplinkQueue, &sample, 0);
      samplesSinceUplink = 0;
    }

    if (havePrevious) {
      const uint32_t period = m.uptimeMs - previousUptimeMs;
      const uint32_t jitter = period > config::kSamplePeriodMs
                                  ? period - config::kSamplePeriodMs
                                  : config::kSamplePeriodMs - period;
      if (jitter > maxJitterMs) {
        maxJitterMs = jitter;
      }
    }
    previousUptimeMs = m.uptimeMs;
    havePrevious = true;

    if (++samplesSinceReport >= config::kHealthReportPeriodSamples) {
      Serial.printf("# health samples=%lu max_jitter_ms=%lu dropped=%lu free_heap=%lu "
                    "link=%s fan_rpm=%lu\n",
                    static_cast<unsigned long>(samplesSinceReport),
                    static_cast<unsigned long>(maxJitterMs),
                    static_cast<unsigned long>(droppedSamples),
                    static_cast<unsigned long>(ESP.getFreeHeap()),
                    linkUp ? "up" : "down",
                    static_cast<unsigned long>(climate::fanRpm()));
      samplesSinceReport = 0;
      maxJitterMs = 0;
    }
  }
}

// Reduces the sample stream to one record per window and stores the windows
// during which the link was down.
//
// A dead link is only noticed after the MQTT keep-alive expires, so samples
// published just before that are lost. To cover them, the last window that
// looked healthy is held back and stored as well if the next one sees the
// link down. Stored windows can therefore overlap live data already received;
// they carry the "aggregated" flag.
void storageTask(void*) {
  OfflineAggregator aggregator(config::kOfflineWindowSamples);
  Record held = {};
  bool haveHeld = false;
  bool linkDownSeen = false;

  for (;;) {
    StoredSample sample;
    if (xQueueReceive(storageQueue, &sample, portMAX_DELAY) != pdTRUE) {
      continue;
    }
    if (!linkUp) {
      linkDownSeen = true;
    }

    Record record;
    if (!aggregator.add(sample.raw, sample.co2Filtered, sample.tvocFiltered, record)) {
      continue;
    }
    const timesource::Stamp stamp = timesource::now();
    record.timestampS = stamp.seconds;
    record.bootId = recordStore.bootId();
    if (stamp.isEpoch) {
      record.flags |= recordflags::kEpochTime;
    }

    if (!linkDownSeen) {
      held = record;
      haveHeld = true;
      continue;
    }

    xSemaphoreTake(storeMutex, portMAX_DELAY);
    bool ok = true;
    if (haveHeld) {
      ok = recordStore.append(held);
    }
    ok = recordStore.append(record) && ok;
    const size_t pending = recordStore.pending();
    const uint32_t overwritten = recordStore.overwritten();
    xSemaphoreGive(storeMutex);
    pendingRecords = static_cast<uint32_t>(pending);

    haveHeld = false;
    linkDownSeen = false;
    if (ok) {
      Serial.printf("# stored aggregate pending=%u overwritten=%lu\n",
                    static_cast<unsigned>(pending), static_cast<unsigned long>(overwritten));
    } else {
      Serial.println("# storage write failed");
    }
  }
}

#if AQM_NETWORK_ENABLED

constexpr size_t kTopicBytes = 64;
constexpr size_t kPayloadBytes = 384;
constexpr TickType_t kCommsPollTicks = pdMS_TO_TICKS(200);

char telemetryTopic[kTopicBytes];
char backlogTopic[kTopicBytes];
char eventTopic[kTopicBytes];
char statusTopic[kTopicBytes];

void commsTask(void*) {
  // Plain TCP for a broker on the local network; TLS with a device
  // certificate for a broker on the Internet (AWS IoT Core).
  WiFiClient plainTransport;
  WiFiClientSecure tlsTransport;
  Client* transport = &plainTransport;
  if (secrets::kMqttUseTls) {
    tlsTransport.setCACert(secrets::kMqttRootCa);
    if (secrets::kMqttClientCert[0] != '\0') {
      tlsTransport.setCertificate(secrets::kMqttClientCert);
      tlsTransport.setPrivateKey(secrets::kMqttClientKey);
    }
    transport = &tlsTransport;
  }
  MqttPublisher mqtt(*transport, secrets::kMqttHost, secrets::kMqttPort, secrets::kDeviceId,
                     statusTopic);
  BacklogUploader uploader(recordStore, mqtt, backlogTopic);

  wifi::begin(secrets::kWifiSsid, secrets::kWifiPassword);
  timesync::begin();
  mqtt.begin(config::kMqttKeepAliveS, config::kMqttTimeoutMs);

  bool wifiWasUp = false;

  for (;;) {
    UplinkSample sample;
    const bool haveSample = xQueueReceive(uplinkQueue, &sample, kCommsPollTicks) == pdTRUE;

    wifi::service();
    const bool wifiUp = wifi::isConnected();
    if (wifiUp != wifiWasUp) {
      Serial.printf("# wifi %s\n", wifiUp ? "connected" : "lost");
      wifiWasUp = wifiUp;
      wifiConnected = wifiUp;
    }

    bool up = false;
    if (wifiUp) {
      const bool clockSet = timesync::service();
      // A certificate can only be checked against a valid date, so a TLS
      // session is not attempted before the clock has been set.
      if (clockSet || !secrets::kMqttUseTls) {
        up = mqtt.service();
      }
    }
    if (up != linkUp) {
      Serial.printf("# link %s\n", up ? "up" : "down");
      linkUp = up;
    }
    if (!up) {
      continue;
    }

    if (haveSample) {
      char payload[kPayloadBytes];
      const timesource::Stamp stamp = timesource::now();
      const telemetry::LiveSample live = {sample.raw,
                                          sample.co2Filtered,
                                          sample.pm25Filtered,
                                          sample.tvocFiltered,
                                          sample.co2ForecastShort,
                                          sample.co2ForecastLong,
                                          toString(sample.level),
                                          toString(sample.vocLevel)};
      if (telemetry::formatLive(live, stamp, payload, sizeof(payload)) > 0) {
        mqtt.publish(telemetryTopic, payload, 0);
      }
      if (sample.vocLevel != sample.previousVocLevel &&
          telemetry::formatAlert("voc", toString(sample.previousVocLevel),
                                 toString(sample.vocLevel), sample.tvocFiltered, stamp, payload,
                                 sizeof(payload)) > 0) {
        mqtt.publish(eventTopic, payload, 1);
      }
      if (sample.level != sample.previousLevel &&
          telemetry::formatAlert("co2", toString(sample.previousLevel), toString(sample.level),
                                 sample.co2Filtered, stamp, payload, sizeof(payload)) > 0) {
        mqtt.publish(eventTopic, payload, 1);
      }
    }

    if (storeReady && xSemaphoreTake(storeMutex, 0) == pdTRUE) {
      const size_t sent = uploader.service();
      const size_t pending = recordStore.pending();
      xSemaphoreGive(storeMutex);
      pendingRecords = static_cast<uint32_t>(pending);
      if (sent > 0) {
        Serial.printf("# backlog sent=%u pending=%u\n", static_cast<unsigned>(sent),
                      static_cast<unsigned>(pending));
      }
    }
  }
}

bool startComms() {
  snprintf(telemetryTopic, sizeof(telemetryTopic), "aqm/%s/telemetry", secrets::kDeviceId);
  snprintf(backlogTopic, sizeof(backlogTopic), "aqm/%s/backlog", secrets::kDeviceId);
  snprintf(eventTopic, sizeof(eventTopic), "aqm/%s/event", secrets::kDeviceId);
  snprintf(statusTopic, sizeof(statusTopic), "aqm/%s/status", secrets::kDeviceId);

  uplinkQueue = xQueueCreate(kQueueLength, sizeof(UplinkSample));
  if (uplinkQueue == nullptr) {
    return false;
  }
  return xTaskCreate(commsTask, "comms", kCommsTaskStackBytes, nullptr, kBackgroundPriority,
                     nullptr) == pdPASS;
}

#else

bool startComms() {
  Serial.println("# network disabled: include/secrets.h not found");
  return true;
}

#endif  // AQM_NETWORK_ENABLED

// Storage is optional: if the flash file system cannot be mounted the device
// keeps measuring, without the offline buffer.
void startStorage() {
  storeMutex = xSemaphoreCreateMutex();
  if (storeMutex == nullptr || !recordStore.begin()) {
    Serial.println("# storage unavailable: offline buffering disabled");
    return;
  }
  storageQueue = xQueueCreate(kStorageQueueLength, sizeof(StoredSample));
  if (storageQueue == nullptr) {
    return;
  }
  if (xTaskCreate(storageTask, "storage", kIoTaskStackBytes, nullptr, kBackgroundPriority,
                  nullptr) != pdPASS) {
    vQueueDelete(storageQueue);
    storageQueue = nullptr;
    return;
  }
  storeReady = true;
  pendingRecords = static_cast<uint32_t>(recordStore.pending());
  Serial.printf("# storage boot_id=%u pending=%u\n", recordStore.bootId(),
                static_cast<unsigned>(recordStore.pending()));
}

// Draws the screens and reads the two buttons. Lowest priority: a slow
// redraw must never delay sampling or processing.
void displayTask(void*) {
  // Static: 28.8 kB, too large for the task stack.
  static IndexedCanvas canvas;
  UiController ui(config::kDisplayAutoHomeMs, config::kDisplayBlinkPeriodMs);
  PushButton nextButton(config::kButtonDebounceMs);
  PushButton homeButton(config::kButtonDebounceMs);

  UiSnapshot shown = {};
  shown.co2Ppm = NAN;
  shown.co2ForecastPpm = NAN;
  shown.temperatureC = NAN;
  shown.humidityPct = NAN;
  shown.pm25UgM3 = NAN;
  shown.tvocPpb = NAN;

  pinMode(pins::kButtonNext, INPUT_PULLUP);
  pinMode(pins::kButtonHome, INPUT_PULLUP);
  rounddisplay::begin({pins::kLcdCs, pins::kLcdMosi, pins::kLcdSck, pins::kLcdDc, pins::kLcdReset,
                       pins::kLcdBacklight},
                      config::kDisplaySpiHz);

  for (;;) {
    UiSnapshot incoming;
    if (xQueueReceive(displayQueue, &incoming, pdMS_TO_TICKS(config::kButtonPollMs)) == pdTRUE) {
      shown = incoming;
      ui.onSnapshot(shown);
    }

    const uint32_t nowMs = millis();
    const bool nextPressed = nextButton.update(digitalRead(pins::kButtonNext) == LOW, nowMs);
    if (nextPressed || nextPageRequested.exchange(false)) {
      ui.nextPage(nowMs);
    }
    const bool homePressed = homeButton.update(digitalRead(pins::kButtonHome) == LOW, nowMs);
    if (homePressed) {
      ui.home();
    }
    // Any key acknowledges the alert that is sounding.
    if (nextPressed || homePressed) {
      muteRequested = true;
    }

    if (ui.tick(nowMs)) {
      renderPage(canvas, ui.page(), shown, ui.blinkOn());
      rounddisplay::show(canvas, kUiPalette);
    }
  }
}

// The display is optional: without it the device measures and reports as before.
void startDisplay() {
  if (!config::kDisplayEnabled) {
    return;
  }
  displayQueue = xQueueCreate(1, sizeof(UiSnapshot));
  if (displayQueue == nullptr) {
    return;
  }
  if (xTaskCreate(displayTask, "display", kIoTaskStackBytes, nullptr, kBackgroundPriority,
                  nullptr) != pdPASS) {
    vQueueDelete(displayQueue);
    displayQueue = nullptr;
  }
}

}  // namespace

namespace app {

void showNextDisplayPage() {
  nextPageRequested = true;
}

void muteBuzzer() {
  muteRequested = true;
}

void serviceBuzzer() {
  if (!config::kBuzzerEnabled) {
    return;
  }
  const uint32_t nowMs = millis();
  if (muteRequested.exchange(false)) {
    buzzerSequencer.mute();
  }
  if (chirpRequested.exchange(false)) {
    buzzerSequencer.chirp(nowMs);
  }
  buzzerSequencer.onState(static_cast<AlertLevel>(worstAlertLevel.load()), earlyWarningActive,
                          nowMs);
  buzzerPin.set(buzzerSequencer.tick(nowMs));
}

void selfTest() {
  Serial.println("# selftest start: fan, relays, buzzer, display");
  // The outputs test blocks; do not leave a beep hanging meanwhile.
  buzzerPin.set(false);
  climate::selfTest();

  if (config::kBuzzerEnabled) {
    Serial.println("# selftest buzzer: one beep");
    chirpRequested = true;
    for (int i = 0; i < 25; ++i) {
      serviceBuzzer();
      delay(config::kBuzzerServicePeriodMs);
    }
  }

  if (displayQueue != nullptr) {
    Serial.println("# selftest display: showing every screen");
    for (int page = 0; page < static_cast<int>(kUiPageCount); ++page) {
      nextPageRequested = true;
      delay(1500);
    }
  }
  Serial.println("# selftest done");
}

bool start() {
  measurementQueue = xQueueCreate(kQueueLength, sizeof(Measurement));
  if (measurementQueue == nullptr) {
    return false;
  }

  climate::begin();
  if (config::kBuzzerEnabled) {
    buzzerPin.begin();
  }
  startDisplay();

  // Queues used by the processing task must exist before it starts.
  startStorage();
  const bool commsOk = startComms();

  const BaseType_t processingOk = xTaskCreate(
      processingTask, "processing", kIoTaskStackBytes, nullptr, kProcessingPriority, nullptr);
  const BaseType_t samplingOk = xTaskCreate(
      samplingTask, "sampling", kTaskStackBytes, nullptr, kSamplingPriority, nullptr);
  return commsOk && processingOk == pdPASS && samplingOk == pdPASS;
}

}  // namespace app
