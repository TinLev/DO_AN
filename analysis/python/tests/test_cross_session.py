import unittest

import numpy as np

from aqm_forecast.cross_session import joined, leave_one_out, pooled
from aqm_forecast.evaluation import walk_forward
from aqm_forecast.models import AutoRegressive


def session(seed: int, minutes: int = 400) -> np.ndarray:
    """A level that wanders with correlated one-minute changes."""
    rng = np.random.default_rng(seed)
    change = np.zeros(minutes)
    for t in range(1, minutes):
        change[t] = 0.6 * change[t - 1] + rng.normal(0.0, 4.0)
    return 800.0 + np.cumsum(change)


class CrossSessionTest(unittest.TestCase):
    def test_joined_series_are_separated_by_a_gap(self):
        out = joined([np.array([1.0, 2.0]), np.array([3.0])])
        np.testing.assert_array_equal(np.isnan(out), [False, False, True, False])

    def test_every_model_is_scored_on_the_same_origins(self):
        results = leave_one_out({"a": session(1), "b": session(2)})
        for session_results in results.values():
            first = session_results[0].origins
            for result in session_results[1:]:
                np.testing.assert_array_equal(result.origins, first)

    def test_the_ar_model_is_not_fitted_on_the_session_it_is_scored_on(self):
        a, b = session(1), session(2)
        results = leave_one_out({"a": a, "b": b})
        ar_on_a = next(r for r in results["a"] if r.model == "ar(5)")
        fitted_on_b = AutoRegressive(order=5).fit(b)
        expected = walk_forward(fitted_on_b, a, int(ar_on_a.origins[0]), [5, 15, 30, 60],
                                fit=False)
        np.testing.assert_allclose(ar_on_a.forecasts[5], expected.forecasts[5])

    def test_correlated_changes_learned_on_one_session_help_on_another(self):
        results = pooled(leave_one_out({"a": session(1), "b": session(2), "c": session(3)}))
        errors = {r.model: r.errors().set_index("horizon")["rmse"] for r in results}
        self.assertLess(errors["ar(5)"][5], errors["persistence"][5])

    def test_pooled_results_hold_all_sessions(self):
        results = leave_one_out({"a": session(1), "b": session(2)})
        total = sum(len(r[0].origins) for r in results.values())
        self.assertEqual(len(pooled(results)[0].origins), total)

    def test_one_session_is_refused(self):
        with self.assertRaises(ValueError):
            leave_one_out({"a": session(1)})


if __name__ == "__main__":
    unittest.main()
