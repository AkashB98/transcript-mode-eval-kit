"""Mode contract: what each transcript mode promises, declared first.

A mode contract declares the two output modes, the closed filler
lexicon both sides agree on, the systems under test, and the
thresholds the compliance matrix is read against: the per-cell
compliance floor, and the word-timestamp drift tolerance in seconds.

There is NO refusal gate in this kit. A system that fails the
contract does not get hidden — it gets a cell in the compliance
matrix saying exactly how it failed, per mode. The contract exists
so that "failed" is a declared standard, not a vibe.
"""
from __future__ import annotations

from fillers import FILLERS, MODES

COMPLIANCE_FLOOR = 0.90
DRIFT_TOLERANCE_S = 0.25


def build_contract() -> dict:
    return {
        "benchmark_id": "transcript-mode-eval-v1",
        "customer": "Meridian Meetings Co (fictional)",
        "systems": ["EchoScribe", "ClearCast"],
        "modes": list(MODES),
        "filler_lexicon": sorted(FILLERS),
        "compliance_floor": COMPLIANCE_FLOOR,
        "drift_tolerance_s": DRIFT_TOLERANCE_S,
        "speakers": ["SPK-01", "SPK-02"],
    }


def validate_contract(contract: dict) -> list:
    """Return declaration-level issues with the contract itself."""
    issues = []
    if not isinstance(contract, dict):
        return ["contract: not an object"]
    for key in ("benchmark_id", "customer", "systems", "modes",
                "filler_lexicon", "compliance_floor",
                "drift_tolerance_s", "speakers"):
        if key not in contract:
            issues.append(f"contract: missing field '{key}'")
    if issues:
        return issues
    if contract["modes"] != list(MODES):
        issues.append("contract: modes must be exactly ['verbatim', 'clean']")
    if not isinstance(contract["systems"], list) or len(contract["systems"]) != 2:
        issues.append("contract: exactly two systems are required")
    if sorted(contract["filler_lexicon"]) != sorted(FILLERS):
        issues.append("contract: filler_lexicon does not match the kit lexicon")
    floor = contract["compliance_floor"]
    if not isinstance(floor, (int, float)) or not 0 < floor <= 1:
        issues.append("contract: compliance_floor must be in (0, 1]")
    tol = contract["drift_tolerance_s"]
    if not isinstance(tol, (int, float)) or tol <= 0:
        issues.append("contract: drift_tolerance_s must be positive")
    if not contract["speakers"]:
        issues.append("contract: no speakers declared")
    return issues
