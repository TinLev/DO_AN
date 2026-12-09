#pragma once

#include <Client.h>
#include <MQTT.h>
#include <stdint.h>

// MQTT session over a caller-supplied transport: a plain TCP client for a
// broker on the local network, a TLS client for AWS IoT Core.
// Not thread-safe: all calls must come from one task.
class MqttPublisher {
 public:
  MqttPublisher(Client& transport, const char* host, uint16_t port, const char* clientId,
                const char* statusTopic);

  void begin(uint16_t keepAliveS, uint32_t timeoutMs);

  // Keeps the session alive and reconnects (rate-limited) when it is lost.
  // Returns whether the session is up.
  bool service();

  bool isConnected();

  // QoS 1 returns only after the broker has acknowledged the message.
  bool publish(const char* topic, const char* payload, int qos);

 private:
  static constexpr uint32_t kReconnectPeriodMs = 5000;
  static constexpr int kBufferBytes = 512;

  MQTTClient client_;
  Client& transport_;
  const char* host_;
  uint16_t port_;
  const char* clientId_;
  const char* statusTopic_;
  uint32_t lastAttemptMs_ = 0;
  bool attempted_ = false;
};
