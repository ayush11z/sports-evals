"""Comparing player names across sources.

Names are a weak signal on their own ("Dani Alves" vs "Daniel Alves da Silva",
"I. Rakitić" vs "Ivan Rakitić"), so the linker uses them only as a check after
blocking by match, club and shirt number or birth date.
"""

import re
import unicodedata
from difflib import SequenceMatcher


def normalize(name: str | None) -> str:
    """Lowercase, strip accents and punctuation: "Ivan Rakitić" -> "ivan rakitic".
    Anything that isn't text (None, or pandas' NaN for a missing value) becomes ""."""
    if not isinstance(name, str):
        return ""
    decomposed = unicodedata.normalize("NFKD", name)
    no_accents = "".join(c for c in decomposed if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", no_accents.lower()).strip()


def _token_overlap(a: list[str], b: list[str]) -> float:
    """Share of the shorter name's words found in the longer one. A one-letter word
    counts as an initial, so "i" matches "ivan"."""
    short, long_ = (a, b) if len(a) <= len(b) else (b, a)
    if not short:
        return 0.0
    matched = sum(
        1 for t in short if t in long_ or (len(t) == 1 and any(w.startswith(t) for w in long_))
    )
    return matched / len(short)


def name_similarity(a: str | None, b: str | None) -> float:
    """0 (unrelated) to 1 (same). Takes the better of word overlap and character similarity."""
    na, nb = normalize(a), normalize(b)
    if not na or not nb:
        return 0.0
    return max(_token_overlap(na.split(), nb.split()), SequenceMatcher(None, na, nb).ratio())


def best_similarity(names: list[str | None], other: str | None) -> float:
    """Best score over several spellings of one player (e.g. full name and nickname)."""
    return max((name_similarity(n, other) for n in names), default=0.0)
