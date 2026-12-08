import hashlib
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from generator import bundle_to_json, generate_bundle  # noqa: E402
from helpers import compliant_bundle, mixed_bundle  # noqa: E402


class TestGenerator(unittest.TestCase):
    def test_deterministic_mixed(self):
        self.assertEqual(bundle_to_json(generate_bundle()),
                         bundle_to_json(generate_bundle()))

    def test_deterministic_compliant(self):
        self.assertEqual(bundle_to_json(generate_bundle(mixed=False)),
                         bundle_to_json(generate_bundle(mixed=False)))

    def test_mixed_md5_pinned(self):
        md5 = hashlib.md5(bundle_to_json(mixed_bundle()).encode()).hexdigest()
        self.assertEqual(md5, "2d4c216c27e55389d390221a370ffa16")

    def test_compliant_md5_pinned(self):
        md5 = hashlib.md5(bundle_to_json(compliant_bundle()).encode()).hexdigest()
        self.assertEqual(md5, "cd425f552908d268d24d17d6a2c797d6")

    def test_counts(self):
        for bundle in (mixed_bundle(), compliant_bundle()):
            self.assertEqual(len(bundle["truth"]), 48)
            self.assertEqual(len(bundle["outputs"]), 192)

    def test_every_truth_row_has_a_filler(self):
        for row in mixed_bundle()["truth"]:
            self.assertTrue(any(t["is_filler"] for t in row["tokens"]))

    def test_outputs_cover_all_pairs(self):
        pairs = {(o["system"], o["mode"]) for o in mixed_bundle()["outputs"]}
        self.assertEqual(pairs, {("EchoScribe", "verbatim"),
                                 ("EchoScribe", "clean"),
                                 ("ClearCast", "verbatim"),
                                 ("ClearCast", "clean")})

    def test_timestamps_ordered(self):
        for row in mixed_bundle()["truth"]:
            starts = [t["start"] for t in row["tokens"]]
            self.assertEqual(starts, sorted(starts))


if __name__ == "__main__":
    unittest.main()
