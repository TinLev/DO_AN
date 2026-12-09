#pragma once

#include <stddef.h>

// GENERATED FILE - do not edit. Regenerate with:
//   python -m aqm_forecast.export <table>_1min.csv
//
// Source data: device-monitor-261118-225755_1min.csv (1430 one-minute points)
// Generated:   2026-11-20 04:49
//
// AR(5) on first differences of the one-minute CO2 series (ppm).
namespace coeffs {

constexpr size_t kArOrder = 5;
constexpr float kArIntercept = 0.36583517f;
// kArLags[0] multiplies the most recent difference.
constexpr float kArLags[kArOrder] = {0.22101129f, -0.089623593f, -0.034472624f, -0.039859639f, -0.029625128f};
constexpr float kArExogGain = 0.0f;

}  // namespace coeffs
