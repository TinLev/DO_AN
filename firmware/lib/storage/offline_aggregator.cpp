#include "offline_aggregator.h"

#include <math.h>

void OfflineAggregator::Stat::clear() {
  sum = 0.0f;
  min = 0.0f;
  max = 0.0f;
  count = 0;
}

void OfflineAggregator::Stat::add(float value) {
  if (isnan(value)) {
    return;
  }
  if (count == 0 || value < min) {
    min = value;
  }
  if (count == 0 || value > max) {
    max = value;
  }
  sum += value;
  ++count;
}

float OfflineAggregator::Stat::mean() const {
  return count > 0 ? sum / static_cast<float>(count) : NAN;
}

float OfflineAggregator::Stat::minimum() const {
  return count > 0 ? min : NAN;
}

float OfflineAggregator::Stat::maximum() const {
  return count > 0 ? max : NAN;
}

OfflineAggregator::OfflineAggregator(uint8_t windowSamples)
    : windowSamples_(windowSamples > 0 ? windowSamples : 1) {
  reset();
}

void OfflineAggregator::reset() {
  samples_ = 0;
  occupiedSamples_ = 0;
  co2_.clear();
  co2Filtered_.clear();
  tvocFiltered_.clear();
  pm25_.clear();
  temperature_.clear();
  humidity_.clear();
  pressure_.clear();
}

bool OfflineAggregator::add(const Measurement& m, float co2Filtered, float tvocFiltered,
                            Record& out) {
  co2_.add(m.co2Ppm);
  co2Filtered_.add(co2Filtered);
  tvocFiltered_.add(tvocFiltered);
  pm25_.add(m.pm25UgM3);
  temperature_.add(m.temperatureC);
  humidity_.add(m.humidityPct);
  pressure_.add(m.pressureHpa);
  if (m.occupied) {
    ++occupiedSamples_;
  }
  if (++samples_ < windowSamples_) {
    return false;
  }

  out.flags = recordflags::kAggregated;
  out.sampleCount = samples_;
  out.co2MeanPpm = co2Filtered_.mean();
  out.co2MinPpm = co2_.minimum();
  out.co2MaxPpm = co2_.maximum();
  out.pm25MeanUgM3 = pm25_.mean();
  out.pm25MinUgM3 = pm25_.minimum();
  out.pm25MaxUgM3 = pm25_.maximum();
  out.temperatureC = temperature_.mean();
  out.humidityPct = humidity_.mean();
  out.pressureHpa = pressure_.mean();
  out.occupiedFraction = static_cast<float>(occupiedSamples_) / static_cast<float>(samples_);
  out.tvocMeanPpb = tvocFiltered_.mean();

  reset();
  return true;
}
