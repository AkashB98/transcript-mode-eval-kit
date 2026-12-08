"""Shared bundle builders for the test suite (not a test module)."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from generator import generate_bundle  # noqa: E402


def mixed_bundle():
    return generate_bundle(mixed=True)


def compliant_bundle():
    return generate_bundle(mixed=False)


def hand_ref():
    """A two-filler reference row for hand-computed scoring tests."""
    return {"utterance_id": "X", "speaker_id": "SPK-01", "tokens": [
        {"word": "um", "is_filler": True, "start": 0.0, "end": 0.3},
        {"word": "hello", "is_filler": False, "start": 0.45, "end": 0.75},
        {"word": "uh", "is_filler": True, "start": 0.9, "end": 1.2},
        {"word": "world", "is_filler": False, "start": 1.35, "end": 1.65}]}


def hand_output(mode, words, text, speaker="SPK-01"):
    return {"utterance_id": "X", "system": "S", "mode": mode,
            "speaker_id": speaker,
            "words": [{"word": w, "start": s, "end": s + 0.3}
                      for w, s in words],
            "text": text}
