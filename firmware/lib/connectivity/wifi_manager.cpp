#include "wifi_manager.h"

// Device only: depends on the Arduino network stack.
#if defined(ARDUINO)

#include <Arduino.h>
#include <WiFi.h>

namespace {

constexpr uint32_t kRetryPeriodMs = 15000;

const char* ssid = nullptr;
const char* password = nullptr;
uint32_t lastAttemptMs = 0;

}  // namespace

namespace wifi {

void begin(const char* networkSsid, const char* networkPassword) {
  ssid = networkSsid;
  password = networkPassword;
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(ssid, password);
  lastAttemptMs = millis();
}

void service() {
  if (isConnected() || ssid == nullptr) {
    return;
  }
  if (millis() - lastAttemptMs < kRetryPeriodMs) {
    return;
  }
  WiFi.disconnect();
  WiFi.begin(ssid, password);
  lastAttemptMs = millis();
}

bool isConnected() {
  return WiFi.status() == WL_CONNECTED;
}

int rssi() {
  return WiFi.RSSI();
}

}  // namespace wifi

#endif  // ARDUINO
