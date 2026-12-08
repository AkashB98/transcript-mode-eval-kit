import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from contract import validate_contract  # noqa: E402
from validation import validate_bundle  # noqa: E402
from helpers import compliant_bundle, mixed_bundle  # noqa: E402


class TestValidation(unittest.TestCase):
    def test_both_flavours_validate_clean(self):
        # Structural validation passes even on the mixed bundle: its
        # failures are quality findings for the matrix, not structure.
        self.assertEqual(validate_bundle(mixed_bundle()), [])
        self.assertEqual(validate_bundle(compliant_bundle()), [])

    def test_contract_valid(self):
        self.assertEqual(validate_contract(mixed_bundle()["contract"]), [])

    def test_contract_wrong_modes_flagged(self):
        contract = copy.deepcopy(mixed_bundle()["contract"])
        contract["modes"] = ["verbatim"]
        self.assertTrue(any("modes" in i for i in validate_contract(contract)))

    def test_duplicate_truth_id_flagged(self):
        bundle = copy.deepcopy(mixed_bundle())
        bundle["truth"].append(copy.deepcopy(bundle["truth"][0]))
        self.assertTrue(any("duplicate" in i
                            for i in validate_bundle(bundle)))

    def test_filler_flag_inconsistent_flagged(self):
        bundle = copy.deepcopy(mixed_bundle())
        for tok in bundle["truth"][0]["tokens"]:
            if tok["word"] == "um":
                tok["is_filler"] = False
        self.assertTrue(any("inconsistent" in i
                            for i in validate_bundle(bundle)))

    def test_missing_output_coverage_flagged(self):
        bundle = copy.deepcopy(mixed_bundle())
        bundle["outputs"] = bundle["outputs"][:-1]
        self.assertTrue(any("do not match" in i
                            for i in validate_bundle(bundle)))

    def test_text_words_mismatch_flagged(self):
        bundle = copy.deepcopy(mixed_bundle())
        bundle["outputs"][0]["text"] = "tampered text"
        self.assertTrue(any("does not match words" in i
                            for i in validate_bundle(bundle)))

    def test_undeclared_speaker_flagged(self):
        bundle = copy.deepcopy(mixed_bundle())
        bundle["truth"][0]["speaker_id"] = "SPK-99"
        self.assertTrue(any("undeclared speaker" in i
                            for i in validate_bundle(bundle)))


if __name__ == "__main__":
    unittest.main()
