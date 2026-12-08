import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fillers import clean_text, reference_text, verbatim_text  # noqa: E402
from scoring import aligned_drifts, retained_fillers, score_output, wer  # noqa: E402
from helpers import hand_output, hand_ref  # noqa: E402


class TestScoring(unittest.TestCase):
    def test_reference_texts(self):
        tokens = hand_ref()["tokens"]
        self.assertEqual(verbatim_text(tokens), "um hello uh world")
        self.assertEqual(clean_text(tokens), "hello world")
        self.assertEqual(reference_text(tokens, "clean"), "hello world")

    def test_verbatim_missing_one_filler_fails(self):
        out = hand_output("verbatim",
                          [("um", 0.1), ("hello", 0.45), ("world", 1.35)],
                          "um hello world", speaker="SPK-02")
        row = score_output(hand_ref(), out, 0.25)
        self.assertFalse(row["compliant"])
        self.assertEqual(row["fillers_retained"], 1)
        self.assertEqual(row["filler_retention_rate"], 0.5)
        self.assertTrue(row["speaker_swapped"])
        self.assertEqual(row["mean_abs_drift_s"], 0.033333)

    def test_verbatim_full_retention_passes(self):
        out = hand_output("verbatim",
                          [("um", 0.0), ("hello", 0.45), ("uh", 0.9),
                           ("world", 1.35)], "um hello uh world")
        row = score_output(hand_ref(), out, 0.25)
        self.assertTrue(row["compliant"])
        self.assertEqual(row["filler_retention_rate"], 1.0)
        self.assertEqual(row["background_wer"], 0.0)

    def test_clean_full_removal_passes(self):
        out = hand_output("clean", [("hello", 0.45), ("world", 1.35)],
                          "hello world")
        row = score_output(hand_ref(), out, 0.25)
        self.assertTrue(row["compliant"])
        self.assertEqual(row["filler_removal_rate"], 1.0)

    def test_clean_kept_filler_fails(self):
        out = hand_output("clean",
                          [("um", 0.0), ("hello", 0.45), ("world", 1.35)],
                          "um hello world")
        row = score_output(hand_ref(), out, 0.25)
        self.assertFalse(row["compliant"])
        self.assertEqual(row["fillers_retained"], 1)
        self.assertEqual(row["filler_removal_rate"], 0.5)

    def test_retained_fillers_multiplicity(self):
        tokens = hand_ref()["tokens"]
        words = [{"word": "um"}, {"word": "um"}, {"word": "hello"}]
        self.assertEqual(retained_fillers(tokens, words), 1)

    def test_drift_breach_counted(self):
        out = hand_output("verbatim",
                          [("um", 0.5), ("hello", 0.45), ("uh", 0.9),
                           ("world", 1.35)], "um hello uh world")
        row = score_output(hand_ref(), out, 0.25)
        self.assertEqual(row["drift_breach_rate"], 0.25)
        self.assertEqual(aligned_drifts(hand_ref()["tokens"], out["words"]),
                         [0.5, 0.0, 0.0, 0.0])

    def test_wer_hand_computed_background(self):
        self.assertEqual(wer("the cat sat", "the dog sat"), 1 / 3)
        self.assertEqual(wer("a b c d", "a c d"), 0.25)
        self.assertEqual(wer("", ""), 0.0)
        self.assertEqual(wer("", "x"), 1.0)


if __name__ == "__main__":
    unittest.main()
