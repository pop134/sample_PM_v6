"""Text normalisation shared by indexing and querying.

Indexing and searching must tokenise identically, or a document is stored
under words the query can never produce. Keeping the one implementation here
is what guarantees that.
"""

from __future__ import annotations

import re
import unicodedata

# Anything that is not a letter or a digit separates words. Apostrophes are
# included deliberately, so "chef's" indexes as "chef" and "s" rather than
# as a token no one would type.
_SPLIT = re.compile(r"[^0-9a-z]+")

# Words too common to narrow anything down, and short enough that dropping
# them costs no precision.
STOP_WORDS = frozenset(
    {"a", "an", "and", "the", "of", "or", "to", "in", "on", "for", "with"}
)


def fold(value: str) -> str:
    """Lowercase and strip accents so 'Purée' and 'puree' match."""

    decomposed = unicodedata.normalize("NFKD", value)
    stripped = "".join(ch for ch in decomposed if not unicodedata.combining(ch))
    return stripped.lower()


def tokenize(value: str | None) -> list[str]:
    """Split text into the normalised tokens used by the index."""

    if not value:
        return []
    return [
        token
        for token in _SPLIT.split(fold(value))
        if token and token not in STOP_WORDS
    ]


def keyword_blob(*parts: str | None) -> str:
    """Join several fields into one deduplicated, space-delimited token string.

    Leading and trailing spaces are kept so a query can match on whole-token
    boundaries with ``LIKE '% token %'`` rather than matching inside a word.
    """

    seen: dict[str, None] = {}
    for part in parts:
        for token in tokenize(part):
            seen.setdefault(token, None)
    return " " + " ".join(seen) + " " if seen else " "
