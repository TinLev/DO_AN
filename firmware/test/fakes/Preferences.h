#pragma once

// In-memory stand-in for the ESP32 Preferences (NVS) API, for host unit tests.

#include <stdint.h>

#include <map>
#include <string>

namespace fakenvs {

inline std::map<std::string, uint16_t>& values() {
  static std::map<std::string, uint16_t> storage;
  return storage;
}

inline void reset() {
  values().clear();
}

}  // namespace fakenvs

class Preferences {
 public:
  bool begin(const char* name, bool /*readOnly*/ = false) {
    namespace_ = name;
    return true;
  }

  uint16_t getUShort(const char* key, uint16_t fallback = 0) {
    const auto found = fakenvs::values().find(namespace_ + "/" + key);
    return found == fakenvs::values().end() ? fallback : found->second;
  }

  size_t putUShort(const char* key, uint16_t value) {
    fakenvs::values()[namespace_ + "/" + key] = value;
    return sizeof(value);
  }

  void end() {}

 private:
  std::string namespace_;
};
