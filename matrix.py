"""The compliance matrix — this kit's scorecard, with NO gate.

``build_matrix`` always returns a matrix: one cell per
(system, mode) pair carrying the headline compliance rate, the
token-level filler retention/removal rate, timestamp-drift stats,
the speaker-swap rate, and background WER for context. A cell below
the contract's compliance floor is FLAGGED (``meets_floor: False``)
and listed in the report's ``below_floor`` — it is never refused,
hidden, or blocked from being reported next to the passing cells.
That is the deliberate difference from a refusal-gate design: a
mode-compliance failure is a finding, not a reason to print nothing.
"""
from __future__ import annotations

from fillers import MODES
from scoring import score_bundle
from validation import validate_bundle


def _cell(rows: list, mode: str) -> dict:
    n = len(rows)
    rate_key = ("filler_retention_rate" if mode == "verbatim"
                else "filler_removal_rate")
    cell = {
        "n": n,
        "compliant": sum(1 for r in rows if r["compliant"]),
        "compliance_rate": round(
            sum(1 for r in rows if r["compliant"]) / n, 6) if n else 0.0,
        rate_key: round(sum(r[rate_key] for r in rows) / n, 6) if n else 0.0,
        "mean_abs_drift_s": round(
            sum(r["mean_abs_drift_s"] for r in rows) / n, 6) if n else 0.0,
        "drift_breach_rate": round(
            sum(r["drift_breach_rate"] for r in rows) / n, 6) if n else 0.0,
        "speaker_swap_rate": round(
            sum(1 for r in rows if r["speaker_swapped"]) / n, 6) if n else 0.0,
        "background_wer": round(
            sum(r["background_wer"] for r in rows) / n, 6) if n else 0.0,
    }
    return cell


def build_matrix(bundle: dict) -> dict:
    contract = bundle["contract"]
    floor = contract["compliance_floor"]
    scored = score_bundle(bundle)
    cells = {}
    below_floor = []
    for system in contract["systems"]:
        cells[system] = {}
        for mode in MODES:
            rows = [r for r in scored
                    if r["system"] == system and r["mode"] == mode]
            cell = _cell(rows, mode)
            cell["meets_floor"] = cell["compliance_rate"] >= floor
            cells[system][mode] = cell
            if not cell["meets_floor"]:
                below_floor.append(f"{system}/{mode}")
    return {"benchmark_id": contract["benchmark_id"],
            "compliance_floor": floor,
            "drift_tolerance_s": contract["drift_tolerance_s"],
            "cells": cells,
            "below_floor": sorted(below_floor)}


def build_report(bundle: dict) -> dict:
    matrix = build_matrix(bundle)
    return {
        "benchmark_id": bundle["contract"]["benchmark_id"],
        "customer": bundle["contract"]["customer"],
        "validation_issues": validate_bundle(bundle),
        "compliance_matrix": matrix["cells"],
        "compliance_floor": matrix["compliance_floor"],
        "below_floor": matrix["below_floor"],
        "headline": "per-output mode compliance (filler retention in "
                    "verbatim mode, filler removal in clean mode); "
                    "WER is background context only",
    }
