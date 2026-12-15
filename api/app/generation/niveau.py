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
# R45: « de première espèce », « en première année », « une seconde » (a duration), « bac+2 »
# name no class of the lycée: an ordinal before a noun, a duration and the years after the
# baccalauréat are left out
_NOT_A_CLASS = (
    r"(?!\s+(?:ann[ée]e|esp[èe]ce|partie|approche|approximation|fois|[ée]tape|question|loi|forme"
    r"|m[ée]thode|phase|moiti[ée]|[ée]quation|condition|solution|d[ée]riv[ée]e|int[ée]grale"
    r"|composante|colonne|ligne|valeur|variable|case|bo[îi]te|bille|boule|balle|urne|pi[èe]ce"
    r"|carte|tentative|exp[ée]rience|mesure|harmonique|zone|couche|g[ée]n[ée]ration|position"
    r"|vitesse|it[ée]ration|lecture|main|place|personne|roue|voiture|minute|fonction|s[ée]rie"
    r"|suite|ordre)\b)"
)
_LYCEE = _rx(
    r"(?i)\b(?:lyc[ée]e|bac\b(?!\s*\+)|baccalaur[ée]at"
    r"|(?:en|de|ma|classe\s+de)\s+(?:seconde|2\s*(?:nde|de)|premi[èe]re|1\s*(?:re|[èe]re))\b"
    + _NOT_A_CLASS
    + r"|(?:en|de|ma|une?|classe\s+de)\s+(?:terminale|tle)\b)"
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
