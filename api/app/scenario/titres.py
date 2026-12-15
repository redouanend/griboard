"""R43 (trial of 15/12): the list prefixes a model copies from the statement into its titles.

The statement numbers its sub-questions (« 1) », « 2) », « a. », « 2- »…) and the model
reprises them: the board showed « 1) À ton avis… » at the 2nd step, the programme
« 3. 1) Temps de chute ». Only the number of the programme is shown: the code removes these
prefixes from the plan's titles and from the section titles of a step (then numbers the first
section of the step as the programme does, `generation.ecrit_oral.numbered`).

R46 (review V5, point 4): the start of a real title was eaten (« 30° et 60° », « x - 3 = 0 »,
« 10 - 3x = 1 », « a - b au carré »). A prefix is now removed only when a space then a letter
follow it, never in a title with « = », and « 1° » is no longer a prefix (an angle is common).
Twin of `web/src/lib/lesson/titres.ts`; the cases both must pass:
`api/tests/fixtures/titres_cas.json`.
"""

from __future__ import annotations

import re

_rx = re.compile  # patterns only (no Python evaluation)

# a numbered prefix: « 1) », « 1. », « 1.2) », « 1- », « 1 – », « (1) », « Q1 : », « Q2) »;
# always followed by a space (« 3.5 m » never)
_NUMBER = _rx(
    r"\s*(?:"
    r"\(\s*\d{1,2}\s*\)"  # (1)
    r"|\d{1,2}(?:\.\d{1,2})*\s*[).]"  # 1) 1. 1.2)
    r"|\d{1,2}\s*[-–—]"  # 2- 2 –
    r"|Q\s*\d{1,2}\s*[:).-]"  # Q1 : Q2)
    r")\s+"
)
# a lettered prefix: « a) », « a. », « b- », « a - », « (a) », « I. », « IV) », « II – »; the
# « ) » and the « . » right after the letter (« x . y » is a product)
_LETTER = _rx(
    r"\s*(?:"
    r"\(\s*(?:[a-zA-Z]|[IVX]{1,4})\s*\)"  # (a) (II)
    r"|(?:[a-zA-Z]|[IVX]{1,4})[).]"  # a) a. IV.
    r"|(?:[a-zA-Z]|[IVX]{1,4})\s*[-–—]"  # a - II –
    r")\s+"
)
# what must follow: a letter after a number; after a letter (it could be a quantity: « a - b au
# carré », « x - y »), a word of two letters or more, or « À »
_LETTER_NEXT = _rx(r"[^\W\d_]")
_WORD_NEXT = _rx(r"[^\W\d_]{2}|[Àà](?![^\W\d_])")


def list_prefix(title: str) -> str:
    """The list prefixes at the start of `title` (several: « 3. 1) »), or "".

    Only prefixes followed by a space then a letter; none in a title with « = » (a formula)."""
    if "=" in title:
        return ""
    at = end = 0
    while True:
        if m := _NUMBER.match(title, at):
            follows = _LETTER_NEXT
        elif m := _LETTER.match(title, at):
            follows = _WORD_NEXT
        else:
            break
        at = m.end()
        if follows.match(title, at):
            end = at
    return title[:end]


def unprefixed(title: str) -> str:
    """`title` without its list prefixes (a prefix is always followed by a word)."""
    head = list_prefix(title)
    return title[len(head) :].strip() if head else title


# --- R48: the method question the code adds is not a line of the programme ------------------

# trial of 15/12, 17 h 40 (decision of Redouane): « À ton avis, on fait quoi ? » (added before
# the first question step of an exercise, `generation.structure`) is asked at the start of the
# step that follows it; it is no line of the programme (written, said, « Étape suivante : … »)
# and is not counted. Twin: `offProgramme` in `web/src/lib/lesson/titres.ts`.
METHOD_TITLE = "À ton avis, on fait quoi ?"
_PIECE = _rx(r"q\d+t?")  # a mini-step or the rest of a cut step: never a line of the plan


def is_method_title(title: str) -> bool:
    return unprefixed(title or "").casefold() == METHOD_TITLE.casefold()


def _field(item, name: str) -> str:
    value = item.get(name) if isinstance(item, dict) else getattr(item, name, "")
    return value if isinstance(value, str) else ""


def off_programme(plan) -> dict[str, str]:
    """The steps of the plan (items or dicts with `id` and `title`) that are no line of the
    programme: id → id of the step they open (the next step of the plan that is a line). A
    method question followed by no step stays a line (nothing to open)."""
    out: dict[str, str] = {}
    host = None
    for item in reversed(list(plan)):
        if _PIECE.fullmatch(_field(item, "id")):
            continue
        if host is not None and is_method_title(_field(item, "title")):
            out[_field(item, "id")] = host
        else:
            host = _field(item, "id")
    return out


def programme_lines(plan) -> list:
    """The items of the plan that are lines of the programme (mini-steps and the method
    question aside), in order."""
    plan = list(plan)
    off = off_programme(plan)
    return [p for p in plan if not _PIECE.fullmatch(_field(p, "id")) and _field(p, "id") not in off]
