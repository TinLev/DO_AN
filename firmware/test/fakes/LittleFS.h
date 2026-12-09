#pragma once

// In-memory stand-in for the Arduino LittleFS API, for host unit tests.
// Only what lib/storage uses is implemented. The contents live in a static
// map, so they survive the destruction of the object under test: creating
// a new RecordStore over the same map models a reboot.

#include <stddef.h>
#include <stdint.h>
#include <string.h>

#include <map>
#include <string>
#include <vector>

namespace fakefs {

inline std::map<std::string, std::vector<uint8_t>>& files() {
  static std::map<std::string, std::vector<uint8_t>> storage;
  return storage;
}

// When set, writes store nothing and report zero bytes (a full or failing flash).
inline bool& failWrites() {
  static bool fail = false;
  return fail;
}

inline void reset() {
  files().clear();
  failWrites() = false;
}

}  // namespace fakefs

class File {
 public:
  File() = default;

  static File regular(const std::string& path) {
    File file;
    file.valid_ = true;
    file.path_ = path;
    return file;
  }

  static File directory(const std::string& path) {
    File file;
    file.valid_ = true;
    file.isDirectory_ = true;
    const std::string prefix = path + "/";
    for (const auto& entry : fakefs::files()) {
      if (entry.first.compare(0, prefix.size(), prefix) == 0) {
        file.children_.push_back(entry.first);
      }
    }
    return file;
  }

  explicit operator bool() const { return valid_; }

  size_t size() const {
    const auto found = fakefs::files().find(path_);
    return found == fakefs::files().end() ? 0 : found->second.size();
  }

  // The bare file name, as the ESP32 core returns it.
  const char* name() const {
    const size_t slash = path_.rfind('/');
    return slash == std::string::npos ? path_.c_str() : path_.c_str() + slash + 1;
  }

  size_t write(const uint8_t* data, size_t length) {
    if (!valid_ || isDirectory_ || fakefs::failWrites()) {
      return 0;
    }
    std::vector<uint8_t>& content = fakefs::files()[path_];
    content.insert(content.end(), data, data + length);
    return length;
  }

  bool seek(size_t position) {
    position_ = position;
    return true;
  }

  size_t read(uint8_t* out, size_t length) {
    const auto found = fakefs::files().find(path_);
    if (found == fakefs::files().end() || position_ >= found->second.size()) {
      return 0;
    }
    const size_t available = found->second.size() - position_;
    const size_t count = length < available ? length : available;
    memcpy(out, found->second.data() + position_, count);
    position_ += count;
    return count;
  }

  File openNextFile() {
    if (!isDirectory_ || nextChild_ >= children_.size()) {
      return File();
    }
    return regular(children_[nextChild_++]);
  }

  void close() {}

 private:
  bool valid_ = false;
  bool isDirectory_ = false;
  std::string path_;
  size_t position_ = 0;
  std::vector<std::string> children_;
  size_t nextChild_ = 0;
};

class FakeLittleFS {
 public:
  bool begin(bool /*formatOnFail*/ = false) { return true; }
  bool mkdir(const char* /*path*/) { return true; }

  File open(const char* path, const char* mode = "r") {
    const std::string name(path);
    if (mode[0] == 'a' || mode[0] == 'w') {
      if (fakefs::failWrites()) {
        return File();
      }
      if (mode[0] == 'w') {
        fakefs::files()[name].clear();
      } else {
        fakefs::files()[name];
      }
      return File::regular(name);
    }
    if (fakefs::files().count(name) > 0) {
      return File::regular(name);
    }
    // Anything that is not a file is treated as a directory.
    return File::directory(name);
  }

  bool remove(const char* path) { return fakefs::files().erase(path) > 0; }
};

// One instance per translation unit is fine: all state is in fakefs::files().
static FakeLittleFS LittleFS;
