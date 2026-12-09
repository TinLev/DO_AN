#pragma once

#include <math.h>
#include <stddef.h>
#include <stdint.h>

#include "ar_predictor.h"
#include "decimated_series.h"
#include "drift_predictor.h"
#include "early_warning.h"
#include "trend_predictor.h"

// Trend and Drift need no training. Ar uses coefficients fitted offline.
// Drift is the method chosen from the first measured day: see drift_predictor.h.
enum class ForecastMethod : uint8_t { Trend, Ar, Drift };

struct Co2ForecastSettings {
  uint16_t stepSamples;        // samples averaged into one forecast step
  uint16_t stepMinutes;        // length of one step
  uint8_t shortMinutes;        // reported horizons
  uint8_t longMinutes;
  uint8_t controlLeadMinutes;  // horizon handed to the controller
  ForecastMethod method;
  uint8_t trendWindowSteps;
  const float* arLags;         // arLags[0] multiplies the most recent difference
  size_t arOrder;
  float arIntercept;
  float arExogGain;
  float limitsPpm[3];          // alert limits, ascending
  // Drift method only; zero selects the defaults in the constructor.
  uint8_t driftWindowSteps;
  uint8_t driftLevelSteps;
  uint8_t driftMinWindowSteps;
  float driftGain;
  // The early warning is raised only after this many consecutive forecasts
  // have called for it against the same limit. A reading that wanders just
  // under a limit otherwise raises and drops the warning within minutes.
  // 0 or 1 = at once.
  uint8_t warningConfirmSteps;
  // How far ahead the time to the next limit is estimated; 0 disables it.
  uint16_t etaHorizonMinutes;
};

struct Co2Forecast {
  bool valid;            // false until enough history has been collected
  float current;         // latest step mean
  float shortTerm;       // shortMinutes ahead
  float longTerm;        // longMinutes ahead
  float atControlLead;   // controlLeadMinutes ahead
  EarlyWarning warning;  // against the next alert limit above `current`
  // Rough time until the next limit if the present drift continues, looking
  // further ahead than the forecast path. 0 = not rising, or beyond
  // etaHorizonMinutes. Information for the display, not an alert.
  uint16_t etaMinutes;
  float etaLimit;
};

// Builds the slow series from the filtered samples and, once per step,
// predicts the next `longMinutes`. Pure logic, no hardware access.
class Co2Forecaster {
 public:
  // Long enough for the drift window (120 steps) plus its level average.
  static constexpr size_t kHistoryPoints = 128;
  static constexpr size_t kMaxPathSteps = 64;

  explicit Co2Forecaster(const Co2ForecastSettings& settings);

  // Feed every filtered sample (NaN if missing). Returns true when the
  // forecast has just been recomputed or invalidated.
  //
  // `latchedLimit` is the limit of the alert level that is active now, or
  // NaN at the normal level. Because of the alert hysteresis the value can
  // be below that limit while the level still holds; the early warning and
  // the time to limit then refer to the next limit above it, never to the
  // one that is already being signalled.
  bool update(float co2Filtered, bool occupied, float latchedLimit = NAN);

  const Co2Forecast& latest() const { return state_; }

 private:
  float at(const float* path, uint8_t minutes) const;

  Co2ForecastSettings settings_;
  size_t pathSteps_;
  DecimatedSeries<kHistoryPoints> series_;
  TrendPredictor trend_;
  ArPredictor ar_;
  DriftPredictor drift_;
  Co2Forecast state_;
  uint8_t warningRun_ = 0;      // consecutive forecasts calling for a warning
  float warningRunLimit_ = 0.0f;
};
