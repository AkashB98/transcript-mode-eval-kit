import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from matrix import build_matrix, build_report  # noqa: E402
from helpers import compliant_bundle, mixed_bundle  # noqa: E402


class TestMatrix(unittest.TestCase):
    def test_mixed_below_floor_pinned(self):
        matrix = build_matrix(mixed_bundle())
        self.assertEqual(matrix["below_floor"], ["ClearCast/verbatim"])

    def test_clearcast_verbatim_cell_pinned(self):
        cell = build_matrix(mixed_bundle())["cells"]["ClearCast"]["verbatim"]
        self.assertEqual(cell["compliance_rate"], 0.479167)
        self.assertEqual(cell["compliant"], 23)
        self.assertEqual(cell["filler_retention_rate"], 0.5)
        self.assertFalse(cell["meets_floor"])

    def test_compliant_all_cells_perfect(self):
        matrix = build_matrix(compliant_bundle())
        self.assertEqual(matrix["below_floor"], [])
        for modes in matrix["cells"].values():
            for cell in modes.values():
                self.assertEqual(cell["compliance_rate"], 1.0)
                self.assertTrue(cell["meets_floor"])

    def test_matrix_always_produced_no_refusal(self):
        report = build_report(mixed_bundle())
        self.assertIn("compliance_matrix", report)
        self.assertNotIn("REFUSED", str(report))
        self.assertEqual(report["below_floor"], ["ClearCast/verbatim"])

    def test_wer_is_background_key_only(self):
        cell = build_matrix(mixed_bundle())["cells"]["EchoScribe"]["verbatim"]
        self.assertIn("background_wer", cell)
        self.assertEqual(cell["background_wer"], 0.007234)

    def test_drift_separates_systems(self):
        cells = build_matrix(mixed_bundle())["cells"]
        self.assertEqual(cells["EchoScribe"]["verbatim"]["drift_breach_rate"], 0.0)
        self.assertGreater(
            cells["ClearCast"]["verbatim"]["drift_breach_rate"], 0.3)


if __name__ == "__main__":
    unittest.main()
