#pragma once

// Station-mode WiFi that never blocks: begin() starts the connection and
// service() restarts the attempt when the link has been down for a while.
namespace wifi {

void begin(const char* ssid, const char* password);
void service();
bool isConnected();
int rssi();

}  // namespace wifi
