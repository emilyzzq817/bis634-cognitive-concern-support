import unittest

from analysis import load_long, trend_analysis, trend_many


class TrendTests(unittest.TestCase):
    @staticmethod
    def row(year, estimate=None, status="available"):
        return {"locationabbr": "CT", "location_level": "state_or_dc",
                "period_type": "annual", "indicator": "scd_prevalence",
                "is_overall_stratum": "True", "yearstart": str(year),
                "analysis_ready": "True" if estimate is not None else "False",
                "estimate_status": status, "data_value": str(estimate) if estimate is not None else "",
                "low_confidence_limit": str(estimate - 1) if estimate is not None else "",
                "high_confidence_limit": str(estimate + 1) if estimate is not None else ""}

    def test_three_points_use_actual_years(self):
        rows = [self.row(2015, 10), self.row(2017, 14), self.row(2022, 24)]
        result = trend_analysis(rows, "CT", "scd_prevalence")
        self.assertEqual(result["analysis"]["classification"], "exploratory_trend")
        self.assertEqual(result["analysis"]["slope_pp_per_year"], 2)
        self.assertEqual(result["analysis"]["first_to_last_change_pp"], 14)
        self.assertIn({"year": 2016, "reason": "not_published"}, result["metadata"]["missing_years"])

    def test_two_points_are_change_not_trend(self):
        result = trend_analysis([self.row(2015, 10), self.row(2022, 14)],
                                "CT", "scd_prevalence")
        self.assertEqual(result["analysis"]["classification"], "two_point_change")
        self.assertIsNone(result["analysis"]["slope_pp_per_year"])

    def test_same_year_peer_median_excludes_selected_state_and_pooled_data(self):
        ct = self.row(2022, 30)
        la = {**self.row(2022, 10), "locationabbr": "LA"}
        ny = {**self.row(2022, 20), "locationabbr": "NY"}
        pooled = {**self.row(2022, 90), "locationabbr": "CA", "period_type": "pooled"}
        suppressed = {**self.row(2022, None), "locationabbr": "MA"}
        result = trend_analysis([ct, la, ny, pooled, suppressed], "CT", "scd_prevalence")
        self.assertEqual(result["data"][0]["other_states_median_pct"], 15)
        self.assertEqual(result["data"][0]["other_states_count"], 2)

    def test_suppressed_and_pooled_are_not_used(self):
        pooled = self.row(2019, 100)
        pooled["period_type"] = "pooled"
        rows = [self.row(2015, 10), self.row(2017, None, "suppressed_unreliable"), pooled]
        result = trend_analysis(rows, "CT", "scd_prevalence")
        self.assertEqual(result["analysis"]["classification"], "insufficient_data")
        self.assertIn({"year": 2017, "reason": "suppressed_unreliable"},
                      result["metadata"]["missing_years"])

    def test_us_annual_observations_and_reporting_counts(self):
        rows = load_long()
        result = trend_analysis(rows, "US", "scd_prevalence")
        self.assertTrue(result["data"])
        for point in result["data"]:
            states = {r["locationabbr"] for r in rows if r["location_level"] == "state_or_dc"
                      and r["yearstart"] == str(point["year"]) and r["period_type"] == "annual"
                      and r["indicator"] == "scd_prevalence" and r["is_overall_stratum"] == "True"
                      and r["analysis_ready"] == "True"}
            self.assertEqual(point["states_reporting"], len(states))

    def test_batch_all_locations(self):
        result = trend_many(load_long(), "all", "scd_prevalence")
        self.assertEqual(len(result["data"]), 52)
        self.assertIn("DC", result["data"])
        self.assertIn("US", result["data"])

    def test_batch_reports_all_invalid_codes(self):
        with self.assertRaisesRegex(ValueError, "XX, ZZ"):
            trend_many([], "CT,XX,ZZ", "scd_prevalence")

    def test_unknown_state(self):
        with self.assertRaises(ValueError):
            trend_analysis(load_long(), "XX", "scd_prevalence")

    def test_real_data_has_no_duplicate_annual_overall_keys(self):
        rows = load_long()
        selected = [row for row in rows if row["location_level"] == "state_or_dc"
                    and row["period_type"] == "annual" and row["is_overall_stratum"] == "True"]
        keys = [(row["locationabbr"], row["indicator"], row["yearstart"]) for row in selected]
        self.assertEqual(len(keys), len(set(keys)))


if __name__ == "__main__":
    unittest.main()
