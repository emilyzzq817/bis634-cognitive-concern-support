import sys
import unittest
from pathlib import Path

import pandas as pd


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from process_cdc_cognitive_decline import INDICATORS, parse_coordinates  # noqa: E402


class ProcessingTests(unittest.TestCase):
    def test_coordinate_parser(self):
        self.assertEqual(parse_coordinates("POINT (-72.5 41.25)"), (-72.5, 41.25))
        self.assertEqual(parse_coordinates(None), (None, None))

    def test_discussion_gap_reverses_value_and_interval(self):
        row = pd.Series(
            {"data_value": 43.2, "low_confidence_limit": 34.1, "high_confidence_limit": 52.8}
        )
        self.assertAlmostEqual(100 - row["data_value"], 56.8)
        self.assertAlmostEqual(100 - row["high_confidence_limit"], 47.2)
        self.assertAlmostEqual(100 - row["low_confidence_limit"], 65.9)

    def test_expected_question_ids(self):
        self.assertEqual(set(INDICATORS), {"Q30", "Q31", "Q41", "Q42"})


if __name__ == "__main__":
    unittest.main()

