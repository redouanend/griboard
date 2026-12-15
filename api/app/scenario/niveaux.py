"""The five levels of a lesson and the words that name one (Q9, moved here by R45 so that the
schema reads them too): the student's level (free text: « L3 », « Terminale », « BTS »…) and
the level the model writes in its header in its own words (« sup », « supérieur »). Patterns
only.
"""

from __future__ import annotations

import re
import unicodedata

LEVELS = ("college", "lycee", "prepa_bts_but", "licence", "master")

_rx = re.compile  # patterns only


def plain(text: str) -> str:
    """Lower case, no accent, straight apostrophes."""
    t = unicodedata.normalize("NFD", str(text).casefold().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# the words of a level given as such (the request's `level`, the header's `niveau`): short
# codes allowed
_GIVEN = (
    ("master", _rx(r"\b(?:master|m[12]|bac\s*\+\s*[45]|ingenieur|doctorat)\b")),
    ("licence", _rx(r"\b(?:licence|l[123]|fac|universite|bac\s*\+\s*3)\b")),
    (
        "prepa_bts_but",
        _rx(r"\b(?:prepa|cpge|mpsi|pcsi|mp|pc|psi|bts|but|iut|dut|spe|bac\s*\+\s*[12])\b"),
    ),
    ("lycee", _rx(r"\b(?:lycee|seconde|2nde|premiere|1re|1ere|terminale|tle|bac(?!\s*\+))\b")),
    (
        "college",
        _rx(r"\b(?:college|[3-6]e|[3-6]eme|sixieme|cinquieme|quatrieme|troisieme|brevet)\b"),
    ),
)


# R45: higher education with nothing more said (« sup », « supérieur », « post-bac », « études
# supérieures »), unless the text names a level too (« supérieur (L2) », « maths sup » stays
# what its other words say). R47 (decision of Redouane, 15/12): `licence`, no longer
# `prepa_bts_but`
_SUP = _rx(r"\b(?:(?:enseignement |etudes? )?superieure?s?|sup|post-?bac)\b")
SUP_LEVEL = "licence"
# « maths sup », « math spé », « taupe » name the classes préparatoires, not « sup » alone
_PREPA_NAMES = _rx(r"\b(?:maths?\s*(?:sup|spe)|hypokhagne|khagne|taupe)\b")


def level_of(text: str) -> str | None:
    """The level a student's level names (« L3 », « Terminale », « lycée », `licence`…), None
    for a text that names none (or two)."""
    flat = plain(text).strip()
    if flat in LEVELS:
        return flat
    if _PREPA_NAMES.search(flat):
        return "prepa_bts_but"
    rest = _SUP.sub(" ", flat)
    found = {level for level, rx in _GIVEN if rx.search(rest)}
    if not found and rest != flat:
        return SUP_LEVEL
    return found.pop() if len(found) == 1 else None
