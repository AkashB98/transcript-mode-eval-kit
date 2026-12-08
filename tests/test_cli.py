import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from cli import EXIT_ERROR, EXIT_FAIL, EXIT_OK, main as cli_main  # noqa: E402
from generator import generate_bundle, write_bundle  # noqa: E402


def _run(argv):
    with redirect_stdout(io.StringIO()) as out, redirect_stderr(io.StringIO()):
        code = cli_main(argv)
    return code, out.getvalue()


class TestCli(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="mode-eval-cli-")
        self.mixed = os.path.join(self.tmp, "mixed.json")
        self.good = os.path.join(self.tmp, "compliant.json")
        write_bundle(generate_bundle(mixed=True), self.mixed)
        write_bundle(generate_bundle(mixed=False), self.good)

    def test_check_exit_codes(self):
        self.assertEqual(_run(["check", "--input", self.mixed])[0], EXIT_FAIL)
        self.assertEqual(_run(["check", "--input", self.good])[0], EXIT_OK)
        self.assertEqual(
            _run(["check", "--input", "/tmp/no-such-mode-eval-xyz.json"])[0],
            EXIT_ERROR)

    def test_generate_compliant_flag(self):
        out_path = os.path.join(self.tmp, "gen.json")
        code, _ = _run(["generate", "--compliant", "--out", out_path])
        self.assertEqual(code, EXIT_OK)
        with open(out_path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh)["manifest"]["flavour"], "compliant")

    def test_matrix_command_shape(self):
        code, text = _run(["matrix", "--input", self.mixed])
        self.assertEqual(code, EXIT_OK)
        payload = json.loads(text)
        self.assertEqual(payload["below_floor"], ["ClearCast/verbatim"])
        self.assertIn("EchoScribe", payload["cells"])

    def test_validate_command(self):
        code, text = _run(["validate", "--input", self.mixed])
        self.assertEqual(code, EXIT_OK)
        self.assertEqual(json.loads(text), {"valid": True, "issues": []})

    def test_report_headline_names_compliance(self):
        code, text = _run(["report", "--input", self.mixed])
        self.assertEqual(code, EXIT_OK)
        self.assertIn("mode compliance", json.loads(text)["headline"])


if __name__ == "__main__":
    unittest.main()
