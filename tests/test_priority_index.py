import math
from statistics import median
import unittest

from analysis import _percentile_scores, load_profiles, priority_index
from dashboard import component_profile_figure


class PriorityIndexTests(unittest.TestCase):
    def test_ties_and_equal_values(self):
        self.assertEqual(_percentile_scores([1, 1, 3]), [25.0, 25.0, 100.0])
        self.assertEqual(_percentile_scores([2, 2]), [50.0, 50.0])

    def test_pooled_profile_coverage_and_ranking(self):
        result = priority_index(load_profiles(), "2019-2022",
                                {"scd": 1, "function": 1, "assistance": 1, "discussion": 1})
        self.assertEqual(result["metadata"]["period_type"], "pooled")
        self.assertEqual(result["metadata"]["states_included"], len(result["data"]))
        self.assertEqual(result["data"][0]["rank"], 1)
        self.assertGreaterEqual(result["data"][0]["score"], result["data"][-1]["score"])
        self.assertTrue(all(0 <= row["score"] <= 100 for row in result["data"]))
        sensitivity = result["metadata"]["weight_sensitivity"]
        self.assertEqual(sensitivity["top_n_overlap"], 10)
        self.assertEqual(sensitivity["entered_top_n"], [])
        self.assertEqual(sensitivity["left_top_n"], [])

    def test_weight_change_reports_top_ten_turnover(self):
        result = priority_index(load_profiles(), "2019-2022",
                                {"scd": 3, "function": 0, "assistance": 0, "discussion": 0})
        sensitivity = result["metadata"]["weight_sensitivity"]
        self.assertEqual(sensitivity["top_n_overlap"], 5)
        self.assertEqual(len(sensitivity["entered_top_n"]), 5)
        self.assertEqual(len(sensitivity["left_top_n"]), 5)

    def test_profile_context_uses_published_intervals_and_scored_state_medians(self):
        result = priority_index(load_profiles(), "2019-2022",
                                {"scd": 1, "function": 1, "assistance": 1, "discussion": 1})
        texas = next(row for row in result["data"] if row["state"] == "TX")
        self.assertEqual(texas["component_confidence_intervals"]["scd"],
                         {"low": 12.1, "high": 14.4})
        self.assertEqual(texas["component_confidence_intervals"]["discussion"],
                         {"low": 53.7, "high": 62.6})
        self.assertEqual(result["metadata"]["component_medians"]["scd"],
                         median(row["component_percentages"]["scd"]
                                for row in result["data"]))

    def test_component_chart_centers_percentiles_and_marks_excluded_weight(self):
        weights = {"scd": 1, "function": 1, "assistance": 0, "discussion": 1}
        result = priority_index(load_profiles(), "2019-2022", weights)
        texas = next(row for row in result["data"] if row["state"] == "TX")
        figure = component_profile_figure(
            texas, result["metadata"]["component_medians"], weights)
        self.assertEqual(list(figure.data[0].x),
                         [texas["component_percentiles"][key] - 50 for key in weights])
        self.assertEqual(figure.data[0].marker.color[2], "#8c969c")
        self.assertEqual(figure.data[0].customdata[0][3], "12.1–14.4%")

    def test_invalid_weights(self):
        profiles = load_profiles()
        for invalid in (-1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                priority_index(profiles, "2019-2022",
                               {"scd": invalid, "function": 1, "assistance": 1, "discussion": 1})
        with self.assertRaises(ValueError):
            priority_index(profiles, "2019-2022",
                           {"scd": 0, "function": 0, "assistance": 0, "discussion": 0})


if __name__ == "__main__":
    unittest.main()
