"""Structural validation of a transcript-mode bundle.

Validation here checks STRUCTURE only: fields present, ids unique,
outputs covering exactly the truth ids for every (system, mode)
pair, timestamps ordered, speaker labels declared, filler flags
consistent with the closed lexicon. It never judges quality — a
bundle full of mode violations is structurally valid and must flow
through to the compliance matrix, which is where violations belong.
There is no refusal gate in this kit.
"""
from __future__ import annotations

from contract import validate_contract
from fillers import MODES, is_filler


def validate_bundle(bundle: dict) -> list:
    issues = []
    contract = bundle.get("contract", {})
    issues.extend(validate_contract(contract))
    systems = contract.get("systems", [])
    speakers = set(contract.get("speakers", []))

    truth = bundle.get("truth", [])
    seen_ids = set()
    for row in truth:
        for key in ("utterance_id", "speaker_id", "tokens"):
            if key not in row:
                issues.append(f"truth: row missing '{key}': {row.get('utterance_id', '?')}")
        uid = row.get("utterance_id")
        if uid in seen_ids:
            issues.append(f"truth: duplicate utterance_id '{uid}'")
        seen_ids.add(uid)
        if row.get("speaker_id") not in speakers:
            issues.append(f"truth: undeclared speaker '{row.get('speaker_id')}'")
        prev_end = None
        for tok in row.get("tokens", []):
            if is_filler(tok["word"]) != bool(tok["is_filler"]):
                issues.append(
                    f"truth: token '{tok['word']}' in '{uid}' has is_filler="
                    f"{tok['is_filler']} inconsistent with the lexicon")
            if prev_end is not None and tok["start"] < prev_end - 1e-9:
                issues.append(f"truth: tokens out of order in '{uid}'")
            if tok["end"] < tok["start"]:
                issues.append(f"truth: token ends before it starts in '{uid}'")
            prev_end = tok["end"]

    truth_ids = {r.get("utterance_id") for r in truth}
    seen_pairs = {}
    for out in bundle.get("outputs", []):
        for key in ("utterance_id", "system", "mode", "speaker_id", "words", "text"):
            if key not in out:
                issues.append(f"outputs: row missing '{key}'")
        pair = (out.get("system"), out.get("mode"))
        seen_pairs.setdefault(pair, []).append(out.get("utterance_id"))
        if out.get("mode") not in MODES:
            issues.append(f"outputs: unknown mode '{out.get('mode')}'")
        if out.get("system") not in systems:
            issues.append(f"outputs: unknown system '{out.get('system')}'")
        if out.get("speaker_id") not in speakers:
            issues.append(f"outputs: undeclared speaker '{out.get('speaker_id')}'")
        joined = " ".join(w["word"] for w in out.get("words", []))
        if joined != out.get("text"):
            issues.append(
                f"outputs: text does not match words for "
                f"{out.get('system')}/{out.get('mode')}/{out.get('utterance_id')}")
    for system in systems:
        for mode in MODES:
            ids = seen_pairs.get((system, mode), [])
            if set(ids) != truth_ids or len(ids) != len(set(ids)):
                issues.append(
                    f"outputs: {system}/{mode} ids do not match the truth "
                    f"file exactly (missing/extra/duplicate)")
    return issues
