"""Per-output mode-compliance scoring.

THE HEADLINE is mode compliance, per output:

- verbatim output is COMPLIANT iff it retains every filler token
  of the reference (filler retention is complete);
- clean output is COMPLIANT iff it retains no filler token at all
  (filler removal is complete).

Supporting signals in the same cell: token-level filler retention /
removal rates, word-timestamp drift (mean absolute drift over
aligned words, and the share of aligned words drifting beyond the
contract tolerance), and speaker-label swaps (output speaker differs
from the reference speaker).

WER — word error rate — is computed ONLY as background context,
against the mode-appropriate reference, and lives under a
``background_wer`` key. It is never the headline, never gated on,
and a low or high WER says nothing by itself about mode compliance:
a perfectly fluent transcript that silently cleaned a verbatim
request has low WER against the clean reference and still failed
the mode it was asked for.
"""
from __future__ import annotations

from collections import Counter

from fillers import filler_words, is_filler, reference_text


def edit_distance(a: list, b: list) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1,
                           prev[j - 1] + (0 if ca == cb else 1)))
        prev = cur
    return prev[len(b)]


def wer(ref_text: str, hyp_text: str) -> float:
    """Background-only word error rate."""
    rw, hw = ref_text.split(), hyp_text.split()
    if not rw:
        return 0.0 if not hw else 1.0
    return edit_distance(rw, hw) / len(rw)


def retained_fillers(ref_tokens: list, out_words: list) -> int:
    """How many reference filler occurrences survive in the output,
    counted per filler word with multiplicity."""
    ref_counts = Counter(filler_words(ref_tokens))
    out_counts = Counter(w["word"] for w in out_words if is_filler(w["word"]))
    return sum(min(ref_counts[w], out_counts.get(w, 0)) for w in ref_counts)


def aligned_drifts(ref_tokens: list, out_words: list) -> list:
    """Absolute timestamp drift for output words greedily aligned to
    reference tokens with the same word, in order."""
    drifts = []
    pos = 0
    for w in out_words:
        for k in range(pos, len(ref_tokens)):
            if ref_tokens[k]["word"] == w["word"]:
                drifts.append(round(abs(w["start"] - ref_tokens[k]["start"]), 6))
                pos = k + 1
                break
    return drifts


def score_output(ref_row: dict, output: dict, drift_tolerance_s: float) -> dict:
    """Score one output against its reference row. The compliance
    verdict depends only on filler retention vs the mode promise."""
    tokens = ref_row["tokens"]
    total_fillers = len(filler_words(tokens))
    kept = retained_fillers(tokens, output["words"])
    if output["mode"] == "verbatim":
        compliant = kept == total_fillers
        filler_rate = round(kept / total_fillers, 6) if total_fillers else 1.0
        rate_key = "filler_retention_rate"
    else:  # clean
        compliant = kept == 0
        removed = total_fillers - kept
        filler_rate = round(removed / total_fillers, 6) if total_fillers else 1.0
        rate_key = "filler_removal_rate"
    drifts = aligned_drifts(tokens, output["words"])
    breaches = sum(1 for d in drifts if d > drift_tolerance_s)
    return {
        "utterance_id": ref_row["utterance_id"],
        "system": output["system"],
        "mode": output["mode"],
        "compliant": compliant,
        "fillers_total": total_fillers,
        "fillers_retained": kept,
        rate_key: filler_rate,
        "mean_abs_drift_s": round(sum(drifts) / len(drifts), 6) if drifts else 0.0,
        "drift_breach_rate": round(breaches / len(drifts), 6) if drifts else 0.0,
        "speaker_swapped": output["speaker_id"] != ref_row["speaker_id"],
        "background_wer": round(
            wer(reference_text(tokens, output["mode"]), output["text"]), 6),
    }


def score_bundle(bundle: dict) -> list:
    """Score every output in the bundle, in bundle order."""
    tol = bundle["contract"]["drift_tolerance_s"]
    refs = {r["utterance_id"]: r for r in bundle["truth"]}
    return [score_output(refs[o["utterance_id"]], o, tol)
            for o in bundle["outputs"]]
