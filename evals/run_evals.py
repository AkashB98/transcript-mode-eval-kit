"""Golden evals for transcript-mode-eval-kit.

SYNTHETIC DATA ONLY (fictional Meridian Meetings Co / EchoScribe /
ClearCast). Every eval is deterministic: run_evals.py writes
eval_report.json and the file must be byte-identical across runs.
No timestamps, ports, or temp paths enter the report — only names,
booleans, pinned counts and hashes.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import sys
import threading
import urllib.request
from contextlib import redirect_stderr, redirect_stdout

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__))), "tests"))

from cli import EXIT_ERROR, EXIT_FAIL, EXIT_OK, main as cli_main, make_server, reset_state  # noqa: E402
from generator import bundle_to_json, generate_bundle, load_bundle, write_bundle  # noqa: E402
from helpers import hand_output, hand_ref  # noqa: E402
from matrix import build_matrix, build_report  # noqa: E402
from scoring import score_output, wer  # noqa: E402
from validation import validate_bundle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RESULTS = []


def check(name, passed, detail=""):
    RESULTS.append({"name": name, "passed": bool(passed), "detail": detail})
    print(f"  [{'PASS' if passed else 'FAIL'}] {name}" + (f" - {detail}" if detail else ""))
    return passed


def _run_cli(argv):
    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
        return cli_main(argv)


def main():
    print("== golden evals: transcript-mode-eval-kit ==")
    mixed = generate_bundle(mixed=True)
    good = generate_bundle(mixed=False)

    # E1: generator determinism (bytes pinned, both flavours)
    mixed_md5 = hashlib.md5(bundle_to_json(mixed).encode()).hexdigest()
    good_md5 = hashlib.md5(bundle_to_json(good).encode()).hexdigest()
    check("E1 generator determinism (seed=42 md5 pinned, mixed + compliant)",
          bundle_to_json(generate_bundle(mixed=True)) == bundle_to_json(mixed)
          and mixed_md5 == "2d4c216c27e55389d390221a370ffa16"
          and good_md5 == "cd425f552908d268d24d17d6a2c797d6",
          f"mixed_md5={mixed_md5} compliant_md5={good_md5}")

    # E2: counts pinned
    check("E2 counts pinned (48 truth, 192 outputs, both flavours)",
          len(mixed["truth"]) == 48 and len(mixed["outputs"]) == 192
          and len(good["truth"]) == 48 and len(good["outputs"]) == 192)

    # E3: structural validation passes on BOTH flavours
    check("E3 structural validation pinned (mixed and compliant both valid)",
          validate_bundle(mixed) == [] and validate_bundle(good) == [])

    # E4: headline cell pinned — ClearCast verbatim over-cleaning
    cell = build_matrix(mixed)["cells"]["ClearCast"]["verbatim"]
    check("E4 ClearCast/verbatim cell pinned (compliance .479167, 23/48, "
          "retention .5, swap .104167, drift breach .339261)",
          cell == {"n": 48, "compliant": 23, "compliance_rate": 0.479167,
                   "filler_retention_rate": 0.5,
                   "mean_abs_drift_s": 0.180416,
                   "drift_breach_rate": 0.339261,
                   "speaker_swap_rate": 0.104167,
                   "background_wer": 0.0636, "meets_floor": False},
          f"cell={cell}")

    # E5: below-floor flags pinned
    check("E5 below_floor pinned (mixed: [ClearCast/verbatim]; compliant: [])",
          build_matrix(mixed)["below_floor"] == ["ClearCast/verbatim"]
          and build_matrix(good)["below_floor"] == [])

    # E6: compliant matrix — every cell at 1.0 compliance
    cm = build_matrix(good)
    check("E6 compliant matrix pinned (all 4 cells compliance 1.0, WER 0.0)",
          all(c["compliance_rate"] == 1.0 and c["background_wer"] == 0.0
              for modes in cm["cells"].values() for c in modes.values()))

    # E7: EchoScribe mixed cells pinned
    ec = build_matrix(mixed)["cells"]["EchoScribe"]
    check("E7 EchoScribe cells pinned (verbatim .958333 drift 0 breach; "
          "clean .9375, swaps .020833)",
          ec["verbatim"]["compliance_rate"] == 0.958333
          and ec["verbatim"]["compliant"] == 46
          and ec["verbatim"]["drift_breach_rate"] == 0.0
          and ec["verbatim"]["background_wer"] == 0.007234
          and ec["clean"]["compliance_rate"] == 0.9375
          and ec["clean"]["speaker_swap_rate"] == 0.020833,
          f"verbatim={ec['verbatim']}")

    # E8: hand-computed verbatim scoring
    out_v = hand_output("verbatim",
                        [("um", 0.1), ("hello", 0.45), ("world", 1.35)],
                        "um hello world", speaker="SPK-02")
    row_v = score_output(hand_ref(), out_v, 0.25)
    check("E8 hand verbatim pinned (non-compliant, retention .5, "
          "drift .033333, swapped, background WER .25)",
          row_v["compliant"] is False and row_v["fillers_retained"] == 1
          and row_v["filler_retention_rate"] == 0.5
          and row_v["mean_abs_drift_s"] == 0.033333
          and row_v["speaker_swapped"] is True
          and row_v["background_wer"] == 0.25)

    # E9: hand-computed clean scoring
    out_c = hand_output("clean", [("hello", 0.45), ("world", 1.35)],
                        "hello world")
    row_c = score_output(hand_ref(), out_c, 0.25)
    check("E9 hand clean pinned (compliant, removal 1.0, WER 0.0)",
          row_c["compliant"] is True and row_c["fillers_retained"] == 0
          and row_c["filler_removal_rate"] == 1.0
          and row_c["background_wer"] == 0.0)

    # E10: background WER hand-computed
    check("E10 background WER hand-computed (sub 1/3, del 1/4)",
          wer("the cat sat", "the dog sat") == 1 / 3
          and wer("a b c d", "a c d") == 0.25)

    # E11: CLI check exit codes 1 / 0 / 2
    import tempfile
    tmp = tempfile.mkdtemp(prefix="mode-eval-evals-")
    mixed_path = os.path.join(tmp, "mixed.json")
    good_path = os.path.join(tmp, "compliant.json")
    write_bundle(mixed, mixed_path)
    write_bundle(good, good_path)
    codes_out = (_run_cli(["check", "--input", mixed_path]),
                 _run_cli(["check", "--input", good_path]),
                 _run_cli(["check", "--input", "/tmp/no-such-mode-eval-xyz.json"]))
    check("E11 CLI check exit codes 1/0/2 (mixed below-floor is a finding)",
          codes_out == (EXIT_FAIL, EXIT_OK, EXIT_ERROR), f"codes={codes_out}")

    # E12: serve round-trip matches local computation
    reset_state(good)
    server = make_server(0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        req = urllib.request.Request(
            f"http://127.0.0.1:{port}/matrix", data=b"{}",
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:
            served_matrix = json.loads(resp.read())
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/report",
                                    timeout=10) as resp:
            served_report = json.loads(resp.read())
        serve_ok = (served_matrix == build_matrix(good)
                    and served_report == build_report(good))
    finally:
        server.shutdown()
        server.server_close()
        reset_state()
    check("E12 serve round-trip matches local matrix + report", serve_ok)

    # E13: bundled fixtures pinned
    fx_mixed = load_bundle(os.path.join(ROOT, "fixtures", "mixed_bundle.json"))
    fx_good = load_bundle(os.path.join(ROOT, "fixtures", "compliant_bundle.json"))
    check("E13 fixtures pinned (identical matrices to generated bundles)",
          build_matrix(fx_mixed) == build_matrix(mixed)
          and build_matrix(fx_good) == build_matrix(good)
          and validate_bundle(fx_mixed) == [])

    # E14: no refusal anywhere — the mixed report carries the full
    # matrix, the below-floor flag, and the compliance headline.
    report = build_report(mixed)
    check("E14 no-refusal pinned (full matrix + headline, no REFUSED)",
          report["below_floor"] == ["ClearCast/verbatim"]
          and "mode compliance" in report["headline"]
          and "REFUSED" not in json.dumps(report)
          and set(report["compliance_matrix"]) == {"EchoScribe", "ClearCast"})

    passed = sum(1 for r in RESULTS if r["passed"])
    total_n = len(RESULTS)
    summary_doc = {"passed": passed, "total": total_n,
                   "all_passed": passed == total_n, "evals": RESULTS}
    with open(os.path.join(HERE, "eval_report.json"), "w", encoding="utf-8") as fh:
        fh.write(json.dumps(summary_doc, sort_keys=True) + "\n")
    print(f"\n{passed}/{total_n} evals passed -> evals/eval_report.json")
    return 0 if passed == total_n else 1


if __name__ == "__main__":
    sys.exit(main())
