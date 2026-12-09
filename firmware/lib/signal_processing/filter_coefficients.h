#pragma once

#include <stddef.h>

// Placeholder: 8-tap moving average. To be replaced by the taps exported
// from analysis/matlab/s04_export_coefficients.m once the filters are designed.
namespace coeffs {

constexpr size_t kPmFirLength = 8;
const float kPmFirTaps[kPmFirLength] = {
    0.125f, 0.125f, 0.125f, 0.125f, 0.125f, 0.125f, 0.125f, 0.125f,
};

}  // namespace coeffs
