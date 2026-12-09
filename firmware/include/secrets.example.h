#pragma once

#include <stdint.h>

// Copy this file to secrets.h and fill it in. secrets.h is ignored by Git:
// it holds the WiFi password and, for AWS, the device's private key.
// Without secrets.h the firmware builds and runs with the network disabled.
namespace secrets {

// The ESP32 only supports 2.4 GHz networks.
constexpr char kWifiSsid[] = "wifi-name";
constexpr char kWifiPassword[] = "wifi-password";

// Also used as the MQTT client id. With AWS IoT Core it must be the name of
// the "thing" the certificate is attached to.
constexpr char kDeviceId[] = "aqm-01";

// --- Option A: broker on the local network (cloud/docker-compose.yml) ---
// Address of the computer running the broker; plain MQTT on port 1883.
constexpr char kMqttHost[] = "192.168.1.10";
constexpr uint16_t kMqttPort = 1883;
constexpr bool kMqttUseTls = false;
constexpr char kMqttRootCa[] = "";
constexpr char kMqttClientCert[] = "";
constexpr char kMqttClientKey[] = "";

// --- Option B: AWS IoT Core (see cloud/aws/DEPLOYMENT.md) ---
// Remove the six lines of option A above and use these instead, pasting the
// three files downloaded when the certificate was created.
//
// constexpr char kMqttHost[] = "xxxxxxxxxxxxxx-ats.iot.ap-southeast-1.amazonaws.com";
// constexpr uint16_t kMqttPort = 8883;
// constexpr bool kMqttUseTls = true;
// constexpr char kMqttRootCa[] = R"PEM(
// -----BEGIN CERTIFICATE-----
// ... contents of AmazonRootCA1.pem ...
// -----END CERTIFICATE-----
// )PEM";
// constexpr char kMqttClientCert[] = R"PEM(
// -----BEGIN CERTIFICATE-----
// ... contents of xxxx-certificate.pem.crt ...
// -----END CERTIFICATE-----
// )PEM";
// constexpr char kMqttClientKey[] = R"PEM(
// -----BEGIN RSA PRIVATE KEY-----
// ... contents of xxxx-private.pem.key ...
// -----END RSA PRIVATE KEY-----
// )PEM";

}  // namespace secrets
