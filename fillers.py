"""Filler / disfluency handling for transcript modes.

Two output modes are evaluated:

- ``verbatim`` — the transcript must RETAIN every filler and
  disfluency token present in the reference (``um``, ``uh``, ...).
  Dropping one is a mode-compliance failure.
- ``clean`` — the transcript must REMOVE every filler token.
  Keeping one is a mode-compliance failure.

The filler lexicon is deliberately small and closed: in this
synthetic kit a token is a filler iff it is in ``FILLERS``. That
keeps compliance decidable by counting, with no model in the loop.
"""
from __future__ import annotations

FILLERS = frozenset({"um", "uh", "er", "hmm", "like"})

MODES = ("verbatim", "clean")


def is_filler(word: str) -> bool:
    return word.lower() in FILLERS


def tokenize(text: str) -> list:
    return text.split() if text.strip() else []


def verbatim_text(tokens: list) -> str:
    """Reference text for verbatim mode: every token, in order."""
    return " ".join(t["word"] for t in tokens)


def clean_text(tokens: list) -> str:
    """Reference text for clean mode: filler tokens removed."""
    return " ".join(t["word"] for t in tokens if not t["is_filler"])


def reference_text(tokens: list, mode: str) -> str:
    if mode == "verbatim":
        return verbatim_text(tokens)
    if mode == "clean":
        return clean_text(tokens)
    raise ValueError(f"unknown mode: {mode!r}")


def filler_words(tokens: list) -> list:
    return [t["word"] for t in tokens if t["is_filler"]]


def content_words(tokens: list) -> list:
    return [t["word"] for t in tokens if not t["is_filler"]]
