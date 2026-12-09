#pragma once

// Network time (SNTP, UTC). Feeds timesource once the clock is valid and
// refreshes it periodically to follow the oscillator drift.
namespace timesync {

void begin();

// Call while the network is up. Returns true once the clock has been set.
bool service();

}  // namespace timesync
