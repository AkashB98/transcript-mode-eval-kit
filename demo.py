"""End-to-end demo: generate -> validate -> compliance matrix
(failures REPORTED, never refused) -> check -> serve.

SYNTHETIC DATA ONLY (fictional Meridian Meetings Co / EchoScribe /
ClearCast). Runs fully offline; the serve round-trip is loopback
only on an ephemeral port. Every stage asserts.

The demo leads with the matrix, because that is the point of the
kit: ClearCast silently cleans verbatim transcripts — fluent text,
wrong mode — and the honest deliverable is a matrix cell saying so,
next to the cells that pass. There is no gate to hide behind.
"""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from cli import EXIT_FAIL, EXIT_OK, main as cli_main, make_server, reset_state  # noqa: E402
from generator import generate_bundle, write_bundle  # noqa: E402
from matrix import build_matrix, build_report  # noqa: E402
from validation import validate_bundle  # noqa: E402


def _request(port: int, path: str, payload=None, method: str = "GET"):
    data = json.dumps(payload).encode() if payload is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(f"http://127.0.0.1:{port}{path}",
                                 data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read())


def main() -> None:
    print("== 1. generate the seeded MIXED bundle (seed=42) ==")
    mixed = generate_bundle()
    again = generate_bundle()
    assert mixed == again, "generator must be deterministic"
    print(f"   {len(mixed['truth'])} truth rows, "
          f"{len(mixed['outputs'])} outputs, deterministic")

    print("\n== 2. structural validation (quality is NOT judged here) ==")
    assert validate_bundle(mixed) == [], validate_bundle(mixed)[:3]
    print("   mixed bundle is structurally valid — its mode failures "
          "belong in the matrix, not in a refusal")

    print("\n== 3. THE COMPLIANCE MATRIX (headline: per-output mode compliance) ==")
    matrix = build_matrix(mixed)
    for system, modes in matrix["cells"].items():
        for mode, cell in modes.items():
            rate_key = ("filler_retention_rate" if mode == "verbatim"
                        else "filler_removal_rate")
            print(f"   {system}/{mode}: compliance {cell['compliance_rate']:.2%} "
                  f"({cell['compliant']}/{cell['n']}), {rate_key} "
                  f"{cell[rate_key]:.2%}, drift {cell['mean_abs_drift_s']:.3f}s "
                  f"(breach {cell['drift_breach_rate']:.2%}), speaker swaps "
                  f"{cell['speaker_swap_rate']:.2%}, background WER "
                  f"{cell['background_wer']:.2%} — "
                  f"{'meets floor' if cell['meets_floor'] else 'BELOW FLOOR'}")
    assert matrix["below_floor"], "the mixed bundle must flag at least one cell"

    print("\n== 4. the COMPLIANT bundle: every cell at the floor or above ==")
    compliant = generate_bundle(mixed=False)
    assert validate_bundle(compliant) == []
    cm = build_matrix(compliant)
    assert cm["below_floor"] == [], cm["below_floor"]
    for system, modes in cm["cells"].items():
        for mode, cell in modes.items():
            assert cell["compliance_rate"] == 1.0, (system, mode, cell)
    print("   all 4 cells at 100% compliance")

    print("\n== 5. CLI check gate (1 on mixed = findings, 0 on compliant, 2 on missing) ==")
    tmp = tempfile.mkdtemp(prefix="mode-eval-demo-")
    mixed_path = os.path.join(tmp, "mixed.json")
    good_path = os.path.join(tmp, "compliant.json")
    write_bundle(mixed, mixed_path)
    write_bundle(compliant, good_path)
    code_mixed = cli_main(["check", "--input", mixed_path])
    code_good = cli_main(["check", "--input", good_path])
    code_err = cli_main(["check", "--input", "/tmp/no-such-mode-eval-xyz.json"])
    print(f"   mixed={code_mixed} compliant={code_good} missing-file={code_err}")
    assert code_mixed == EXIT_FAIL and code_good == EXIT_OK and code_err == 2

    print("\n== 6. live localhost serve round-trip ==")
    reset_state(compliant)
    server = make_server(0)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        status, health = _request(port, "/health")
        assert status == 200 and health == {"status": "ok"}
        status, served_matrix = _request(port, "/matrix", payload={}, method="POST")
        assert status == 200 and served_matrix == build_matrix(compliant)
        status, served_report = _request(port, "/report")
        assert status == 200 and served_report == build_report(compliant)
        print("   POST /matrix and GET /report match local computation")
    finally:
        server.shutdown()
        server.server_close()
        reset_state()

    print("\nDemo OK: generate, validation, compliance matrix with "
          "below-floor findings, check and serve verified.")


if __name__ == "__main__":
    main()
