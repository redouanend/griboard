"""Q6 (point 3): the level a statement states itself (« je suis en 4e », « exercice de 3e »,
« en terminale »): the collège (6e to 3e) and the lycée. The model finds the level (S13i);
the code only corrects it, or gives it when the model gave none, when the student says his
class in so many words. Patterns only.
"""

from __future__ import annotations

import re
from typing import Any

_rx = re.compile  # patterns only
_COLLEGE = _rx(
    r"(?i)\b(?:coll[èe]ge|brevet|(?:en|de|ma|une?|classe\s+de)\s+(?:[3-6]\s*(?:e|[èe]me)\b"
    r"|sixi[èe]me|cinqui[èe]me|quatri[èe]me|troisi[èe]me))"
)
_LYCEE = _rx(
    r"(?i)\b(?:lyc[ée]e|bac\b|baccalaur[ée]at|(?:en|de|ma|une?|classe\s+de)\s+(?:seconde|2\s*(?:nde|de)"
    r"|premi[èe]re|1\s*(?:re|[èe]re)|terminale|tle)\b)"
)


def stated_level(statement: str) -> str | None:
    """`college` or `lycee` when the statement names the class, None otherwise (or both)."""
    college = _COLLEGE.search(statement or "") is not None
    lycee = _LYCEE.search(statement or "") is not None
    if college == lycee:
        return None
    return "college" if college else "lycee"


def with_stated_level(header: Any, statement: str) -> tuple[Any, str]:
    """The header with the level the statement states (a line for the journal, '' if kept)."""
    found = stated_level(statement)
    current = getattr(header, "niveau", None)
    if found is None or found == current:
        return header, ""
    line = f"niveau {current or '–'} → {found} (classe dite dans l'énoncé)"
    return header.model_copy(update={"niveau": found}), line
