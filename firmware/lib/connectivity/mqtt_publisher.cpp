// Device only: depends on the Arduino network stack.
#if defined(ARDUINO)

#include "mqtt_publisher.h"

#include <Arduino.h>

MqttPublisher::MqttPublisher(Client& transport, const char* host, uint16_t port,
                             const char* clientId, const char* statusTopic)
    : client_(kBufferBytes),
      transport_(transport),
      host_(host),
      port_(port),
      clientId_(clientId),
      statusTopic_(statusTopic) {}

void MqttPublisher::begin(uint16_t keepAliveS, uint32_t timeoutMs) {
  client_.begin(host_, port_, transport_);
  client_.setOptions(keepAliveS, true, static_cast<int>(timeoutMs));
  // The broker publishes this on our behalf if the session dies.
  client_.setWill(statusTopic_, "offline", true, 1);
}

bool MqttPublisher::service() {
  if (client_.connected()) {
    client_.loop();
    return client_.connected();
  }
  if (attempted_ && millis() - lastAttemptMs_ < kReconnectPeriodMs) {
    return false;
  }
  attempted_ = true;
  lastAttemptMs_ = millis();
  if (!client_.connect(clientId_)) {
    return false;
  }
  client_.publish(statusTopic_, "online", true, 1);
  return true;
}

bool MqttPublisher::isConnected() {
  return client_.connected();
}

bool MqttPublisher::publish(const char* topic, const char* payload, int qos) {
  return client_.publish(topic, payload, false, qos);
}

#endif  // ARDUINO
