#include "co2_forecaster.h"

#include <math.h>

namespace {

size_t pathStepsFor(const Co2ForecastSettings& settings) {
  const size_t steps = settings.longMinutes / (settings.stepMinutes > 0 ? settings.stepMinutes : 1);
  if (steps < 1) {
    return 1;
  }
  return steps > Co2Forecaster::kMaxPathSteps ? Co2Forecaster::kMaxPathSteps : steps;
}

}  // namespace

Co2Forecaster::Co2Forecaster(const Co2ForecastSettings& settings)
    : settings_(settings),
      pathSteps_(pathStepsFor(settings)),
      series_(settings.stepSamples),
      trend_(settings.trendWindowSteps),
      ar_(settings.arLags, settings.arOrder, settings.arIntercept, settings.arExogGain),
      drift_(settings.driftWindowSteps > 0 ? settings.driftWindowSteps : 120,
             settings.driftLevelSteps > 0 ? settings.driftLevelSteps : 5,
             settings.driftMinWindowSteps > 0 ? settings.driftMinWindowSteps : 30,
             settings.driftGain > 0.0f ? settings.driftGain : 0.7f),
      state_{false, NAN, NAN, NAN, NAN, {false, 0, NAN}, 0, NAN} {}

float Co2Forecaster::at(const float* path, uint8_t minutes) const {
  size_t index = minutes / settings_.stepMinutes;
  if (index < 1) {
    index = 1;
  }
  if (index > pathSteps_) {
    index = pathSteps_;
  }
  return path[index - 1];
}

bool Co2Forecaster::update(float co2Filtered, bool occupied, float latchedLimit) {
  const size_t before = series_.size();
  const bool appended = series_.add(co2Filtered);
  if (!appended) {
    // A gap empties the history; the previous forecast is then stale.
    if (series_.size() < before) {
      state_.valid = false;
      warningRun_ = 0;
      return true;
    }
    return false;
  }

  float history[kHistoryPoints];
  const size_t length = series_.copyTo(history);

  float path[kMaxPathSteps];
  bool ok = false;
  switch (settings_.method) {
    case ForecastMethod::Ar:
      ok = ar_.predict(history, length, occupied ? 1.0f : 0.0f, path, pathSteps_);
      break;
    case ForecastMethod::Drift:
      ok = drift_.predict(history, length, path, pathSteps_);
      break;
    case ForecastMethod::Trend:
      ok = trend_.predict(history, length, path, pathSteps_);
      break;
  }
  if (!ok) {
    state_.valid = false;
    warningRun_ = 0;
    return true;
  }

  state_.valid = true;
  state_.current = history[length - 1];
  state_.shortTerm = at(path, settings_.shortMinutes);
  state_.longTerm = at(path, settings_.longMinutes);
  state_.atControlLead = at(path, settings_.controlLeadMinutes);
  const float reference =
      (!isnan(latchedLimit) && latchedLimit > state_.current) ? latchedLimit : state_.current;
  state_.warning =
      evaluateEarlyWarning(state_.current, path, pathSteps_,
                           nextLimitAbove(reference, settings_.limitsPpm, 3),
                           settings_.stepMinutes);

  // The path is a straight line for the drift and trend methods, so its
  // slope can be carried beyond its end.
  state_.etaMinutes = 0;
  state_.etaLimit = state_.warning.limit;
  if (settings_.etaHorizonMinutes > 0 && pathSteps_ >= 2 && !isnan(state_.warning.limit)) {
    const float slope = (path[pathSteps_ - 1] - path[0]) / static_cast<float>(pathSteps_ - 1);
    if (slope > 0.0f) {
      const float level = path[0] - slope;
      const float minutes =
          (state_.warning.limit - level) / slope * static_cast<float>(settings_.stepMinutes);
      if (minutes > 0.0f && minutes <= static_cast<float>(settings_.etaHorizonMinutes)) {
        state_.etaMinutes = static_cast<uint16_t>(ceilf(minutes));
      }
    }
  }

  if (state_.warning.active) {
    const bool sameLimit = warningRun_ > 0 && warningRunLimit_ == state_.warning.limit;
    warningRun_ = sameLimit ? (warningRun_ < 255 ? warningRun_ + 1 : 255) : 1;
    warningRunLimit_ = state_.warning.limit;
    if (warningRun_ < settings_.warningConfirmSteps) {
      state_.warning.active = false;
      state_.warning.minutesToLimit = 0;
    }
  } else {
    warningRun_ = 0;
  }
  return true;
}
