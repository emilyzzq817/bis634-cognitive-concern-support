import math
import unittest

from app import app
from analysis import _percentile_scores, load_profiles, priority_index


class PriorityIndexTests(unittest.TestCase):
    def test_ties_and_equal_values(self):
        self.assertEqual(_percentile_scores([1, 1, 3]), [25.0, 25.0, 100.0])
        self.assertEqual(_percentile_scores([2, 2]), [50.0, 50.0])

    def test_annual_profile_coverage_and_ranking(self):
        result = priority_index(load_profiles(), "2019",
                                {"scd": 1, "function": 1, "assistance": 1, "discussion": 1})
        self.assertEqual(result["metadata"]["period_type"], "annual")
        self.assertEqual(result["metadata"]["states_included"], len(result["data"]))
        self.assertEqual(result["data"][0]["rank"], 1)
        self.assertGreaterEqual(result["data"][0]["score"], result["data"][-1]["score"])
        self.assertTrue(all(0 <= row["score"] <= 100 for row in result["data"]))

    def test_default_year_and_period_validation(self):
        client = app.test_client()
        route = "/api/analysis/priority-index"
        default = client.get(route).get_json()
        self.assertEqual(default, client.get(route + "?period=2019").get_json())
        self.assertEqual(default["parameters"]["period"], "2019")
        self.assertEqual(len(default["data"]), 32)
        metadata = default["metadata"]
        self.assertEqual(metadata["excluded_periods"], ["2019-2022"])
        missing = set(metadata["states_without_data"])
        self.assertEqual(len(missing), 19)
        self.assertTrue(missing.isdisjoint(row["state"] for row in default["data"]))
        for period in ("2019-2022", "", "2014", "2023", "19", "2019.0"):
            response = client.get(route, query_string={"period": period})
            self.assertEqual(response.status_code, 400)
            self.assertEqual(response.get_json()["error"],
                             "period must be a single year 2015–2022")
        with self.assertRaises(ValueError):
            priority_index(load_profiles(), "2019-2022", default["parameters"]["weights"])

    def test_invalid_weights(self):
        profiles = load_profiles()
        for invalid in (-1, math.inf, math.nan):
            with self.assertRaises(ValueError):
                priority_index(profiles, "2019",
                               {"scd": invalid, "function": 1, "assistance": 1, "discussion": 1})
        with self.assertRaises(ValueError):
            priority_index(profiles, "2019",
                           {"scd": 0, "function": 0, "assistance": 0, "discussion": 0})


if __name__ == "__main__":
    unittest.main()
