import unittest

from analysis import demographic_gap, load_long


class DemographicGapTests(unittest.TestCase):
    @staticmethod
    def row(group_id, estimate=None, status="available"):
        return {"locationabbr": "CT", "location_level": "state_or_dc",
                "period_type": "annual", "yearstart": "2022",
                "indicator": "talked_to_professional", "stratificationid1": "AGE_OVERALL",
                "stratificationcategory2": "Sex", "stratificationid2": group_id,
                "analysis_ready": "True" if estimate is not None else "False",
                "estimate_status": status,
                "data_value": str(estimate) if estimate is not None else "",
                "low_confidence_limit": str(estimate - 2) if estimate is not None else "",
                "high_confidence_limit": str(estimate + 2) if estimate is not None else "",
                "data_value_footnote": "unreliable" if estimate is None else ""}

    def test_pairwise_difference_and_intervals(self):
        result = demographic_gap([self.row("MALE", 40), self.row("FEMALE", 50)],
                                 "CT", 2022, "talked_to_professional", "sex")
        self.assertEqual(result["metadata"]["comparison_status"], "available")
        self.assertEqual(result["comparisons"][0]["difference_pp_group_1_minus_2"], -10)
        self.assertEqual(result["data"][0]["ci_low"], 38)

    def test_suppression_never_becomes_zero(self):
        result = demographic_gap([self.row("MALE", 40),
                                  self.row("FEMALE", None, "suppressed_unreliable")],
                                 "CT", 2022, "talked_to_professional", "sex")
        self.assertEqual(result["comparisons"], [])
        self.assertEqual(result["metadata"]["comparison_status"], "insufficient_groups")
        self.assertEqual(result["metadata"]["groups_excluded"][0]["reason"],
                         "suppressed_unreliable")

    def test_ct_2022_race_and_overall_reference(self):
        result = demographic_gap(load_long(), "CT", 2022, "talked_to_professional", "race_ethnicity")
        self.assertEqual([row["group_id"] for row in result["data"]], ["WHT"])
        self.assertEqual(len(result["metadata"]["groups_excluded"]), 4)
        self.assertEqual(result["reference"]["label"], "State overall")
        self.assertLessEqual(result["reference"]["ci_low"], result["reference"]["estimate_pct"])
        self.assertLessEqual(result["reference"]["estimate_pct"], result["reference"]["ci_high"])

    def test_reference_missing_and_suppressed(self):
        rows = [self.row("MALE", 40)]
        for reason in ["not_published", "suppressed_unreliable"]:
            if reason == "suppressed_unreliable":
                rows.append(self.row("OVERALL", status=reason))
            result = demographic_gap(rows, "CT", 2022, "talked_to_professional", "sex")
            self.assertIsNone(result["reference"])
            self.assertEqual(result["metadata"]["reference_reason"], reason)

    def test_real_data_age_and_sex_coverage(self):
        rows = load_long()
        # A real annual state/indicator combination with both age and sex groups.
        found = False
        for year in range(2015, 2023):
            age = demographic_gap(rows, "CT", year, "scd_prevalence", "age")
            sex = demographic_gap(rows, "CT", year, "scd_prevalence", "sex")
            if age["comparisons"] and sex["comparisons"]:
                found = True
                break
        self.assertTrue(found)


if __name__ == "__main__":
    unittest.main()
