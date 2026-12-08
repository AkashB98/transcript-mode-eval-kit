"""Deterministic synthetic transcript-mode bundles.

SYNTHETIC DATA ONLY. The customer (Meridian Meetings Co), both
systems (EchoScribe, ClearCast), every speaker and every transcript
are fictional and fabricated by a seeded generator. No audio exists —
outputs are declared word lists with word timestamps and a speaker
label, which is everything mode compliance needs.

Two bundle flavours:
- compliant: both systems honour both modes perfectly on fillers
  (small timestamp drift only). Every matrix cell is at 1.00.
- mixed (the default seeded bundle): planted, per-system behaviour —
  ClearCast over-cleans (it drops fillers in verbatim mode, the
  classic "helpful cleanup" failure), EchoScribe under-cleans
  slightly in clean mode, ClearCast's word timestamps drift and its
  speaker labels swap far more often. All of it is REPORTED in the
  compliance matrix; nothing is refused.
"""
from __future__ import annotations

import json
import random

from contract import build_contract
from fillers import MODES

SEED = 42
N_UTTERANCES = 48
SPEAKERS = ["SPK-01", "SPK-02"]

# (word, is_filler) templates. Fillers come only from the closed
# lexicon in fillers.py, so compliance is decidable by counting.
_T = [
    [("um", 1), ("i", 0), ("think", 0), ("the", 0), ("uh", 1),
     ("quarterly", 0), ("report", 0), ("is", 0), ("ready", 0)],
    [("so", 0), ("the", 0), ("budget", 0), ("hmm", 1), ("covers", 0),
     ("twelve", 0), ("teams", 0), ("this", 0), ("year", 0)],
    [("we", 0), ("should", 0), ("er", 1), ("ship", 0), ("the", 0),
     ("update", 0), ("on", 0), ("friday", 0), ("morning", 0)],
    [("like", 1), ("the", 0), ("new", 0), ("dashboard", 0), ("loads", 0),
     ("much", 0), ("faster", 0), ("now", 0)],
    [("the", 0), ("customer", 0), ("asked", 0), ("for", 0), ("um", 1),
     ("a", 0), ("refund", 0), ("and", 0), ("a", 0), ("receipt", 0)],
    [("i", 0), ("will", 0), ("uh", 1), ("send", 0), ("the", 0),
     ("invoice", 0), ("before", 0), ("noon", 0), ("today", 0)],
    [("er", 1), ("our", 0), ("pipeline", 0), ("caught", 0), ("three", 0),
     ("errors", 0), ("before", 0), ("release", 0)],
    [("please", 0), ("book", 0), ("a", 0), ("room", 0), ("for", 0),
     ("hmm", 1), ("twenty", 0), ("people", 0), ("next", 0), ("week", 0)],
    [("the", 0), ("trial", 0), ("ends", 0), ("um", 1), ("next", 0),
     ("tuesday", 0), ("unless", 0), ("we", 0), ("renew", 0)],
    [("we", 0), ("hired", 0), ("two", 0), ("engineers", 0), ("uh", 1),
     ("for", 0), ("the", 0), ("support", 0), ("team", 0)],
    [("like", 1), ("sales", 0), ("grew", 0), ("by", 0), ("nine", 0),
     ("percent", 0), ("this", 0), ("quarter", 0)],
    [("the", 0), ("server", 0), ("er", 1), ("restarted", 0), ("twice", 0),
     ("during", 0), ("the", 0), ("night", 0)],
]
_SUBS = {"ready": "done", "covers": "includes", "ship": "send",
         "loads": "opens", "asked": "called", "send": "mail",
         "caught": "flagged", "book": "hold", "ends": "closes",
         "hired": "added", "grew": "rose", "restarted": "rebooted"}

# Per-system behaviour. drop_filler = P(drop a filler in VERBATIM
# mode); keep_filler = P(keep a filler in CLEAN mode);
# max_drift_s = uniform word-timestamp drift bound; swap = P(the
# utterance's speaker label is swapped for the other speaker).
_BEHAVIOUR = {
    "EchoScribe": {"drop_filler": 0.05, "keep_filler": 0.12,
                   "max_drift_s": 0.05, "swap": 0.02, "sub": 0.02},
    "ClearCast": {"drop_filler": 0.45, "keep_filler": 0.05,
                  "max_drift_s": 0.35, "swap": 0.10, "sub": 0.02},
}
_PERFECT = {"drop_filler": 0.0, "keep_filler": 0.0,
            "max_drift_s": 0.05, "swap": 0.0, "sub": 0.0}


def _truth_rows() -> list:
    rows = []
    for i in range(N_UTTERANCES):
        template = _T[i % len(_T)]
        base = round(i * 10.0, 3)
        tokens = []
        for j, (word, is_filler) in enumerate(template):
            start = round(base + j * 0.45, 3)
            tokens.append({"word": word, "is_filler": bool(is_filler),
                           "start": start, "end": round(start + 0.30, 3)})
        rows.append({"utterance_id": f"UTT-{i + 1:03d}",
                     "speaker_id": SPEAKERS[i % len(SPEAKERS)],
                     "tokens": tokens})
    return rows


def _make_output(row: dict, system: str, mode: str,
                 behaviour: dict, rng: random.Random) -> dict:
    words = []
    for tok in row["tokens"]:
        if tok["is_filler"]:
            if mode == "verbatim" and rng.random() < behaviour["drop_filler"]:
                continue  # planted failure: cleaned what must be kept
            if mode == "clean" and rng.random() >= behaviour["keep_filler"]:
                continue  # correct clean-mode removal
            if mode == "clean":
                pass  # planted failure: kept what must be removed
        word = tok["word"]
        if not tok["is_filler"] and rng.random() < behaviour["sub"]:
            word = _SUBS.get(word, word)
        drift = round(rng.uniform(-behaviour["max_drift_s"],
                                  behaviour["max_drift_s"]), 3)
        start = round(tok["start"] + drift, 3)
        words.append({"word": word, "start": start,
                      "end": round(start + 0.30, 3)})
    speaker = row["speaker_id"]
    if rng.random() < behaviour["swap"]:
        speaker = SPEAKERS[1] if speaker == SPEAKERS[0] else SPEAKERS[0]
    return {"utterance_id": row["utterance_id"], "system": system,
            "mode": mode, "speaker_id": speaker, "words": words,
            "text": " ".join(w["word"] for w in words)}


def generate_bundle(seed: int = SEED, mixed: bool = True) -> dict:
    contract = build_contract()
    truth = _truth_rows()
    outputs = []
    for s_idx, system in enumerate(contract["systems"]):
        behaviour = _BEHAVIOUR[system] if mixed else _PERFECT
        for m_idx, mode in enumerate(MODES):
            rng = random.Random(seed * 1000 + s_idx * 100 + m_idx * 10)
            for row in truth:
                outputs.append(_make_output(row, system, mode, behaviour, rng))
    manifest = {"flavour": "mixed" if mixed else "compliant",
                "seed": seed, "n_utterances": len(truth),
                "systems": list(contract["systems"]),
                "modes": list(MODES)}
    return {"contract": contract, "manifest": manifest,
            "truth": truth, "outputs": outputs}


def bundle_to_json(bundle: dict) -> str:
    return json.dumps(bundle, sort_keys=True, indent=1) + "\n"


def load_bundle(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, dict) or "contract" not in data or "truth" not in data:
        raise ValueError("not a transcript-mode bundle (need contract + truth)")
    return data


def write_bundle(bundle: dict, path: str) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(bundle_to_json(bundle))
