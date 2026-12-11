"""A2 (DECISIONS 11/12 03 h 05, « tableau sans fin »): the element of the notebook an answer on
the board explains. The answer zone is written level with it, right of the notebook
(`scenario.layout`, `annex_anchor`); without one, level with the step being played.

Pure functions. The student's words are data, never instructions: they are only compared, word
by word, with what is written on the board."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.scenario.layout import is_annex

# short words that say nothing of what is asked about
_STOP = frozenset(
    "avec dans donc pour pourquoi comment quoi quel quelle quels quelles cette cela celui "
    "celle sont etait etre avoir fait faire peux peut veux veut encore aussi alors mais "
    "plus moins tres tout toute tous toutes ici voila explique expliquer montre montrer "
    "ecris ecrire tableau calcul refais redis donne exemple simple simplement autrement "
    "comprends comprend compris quand entre leur leurs notre votre".split()
)


def _words(text: str) -> set[str]:
    flat = unicodedata.normalize("NFD", text.casefold().replace("’", "'"))
    flat = "".join(c for c in flat if not unicodedata.combining(c))
    return {w for w in re.findall(r"[a-z0-9]+", flat) if len(w) >= 4 and w not in _STOP}


def _texts(value: Any) -> list[str]:
    """Every written text inside a drawn element (text, list items, labels, titles)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [
            t
            for k, v in value.items()
            if k in ("text", "items", "title", "label", "tex", "el", "content")
            for t in _texts(v)
        ]
    if isinstance(value, list):
        return [t for v in value for t in _texts(v)]
    return []


def board_elements(steps: list[dict]) -> list[tuple[str, str, str]]:
    """(step id, element id, its text) of every element drawn by the steps of the notebook
    (never an answer zone), in drawing order."""
    out: list[tuple[str, str, str]] = []
    for step in steps:
        sid = str(step.get("id", ""))
        if is_annex(sid):
            continue
        beats = list(step.get("beats") or [])
        question = step.get("question") or {}
        beats += list(question.get("solution") or [])
        for beat in beats:
            for act in beat.get("do") or []:
                if act.get("do") != "draw":
                    continue
                el = act.get("el") or {}
                if isinstance(el.get("id"), str):
                    out.append((sid, el["id"], " ".join(_texts(el))))
    return out


def zone_anchor(steps: list[dict], heard: str, block: str = "", target: str = "") -> str | None:
    """The element of the notebook the answer explains: the block acted on (its text, A1's
    « Explique ça »), the first element of the step explained again (« Autrement »), else the
    element whose words the question shares most (two words, or one long one); the latest one
    on a tie (nearest the lesson). None when nothing matches: the step being played decides."""
    els = board_elements(steps)
    if not els:
        return None
    if block.strip():
        want = " ".join(block.split())
        for _, eid, text in reversed(els):
            if " ".join(text.split()) == want:
                return eid
        heard = f"{heard} {block}"
    if target:
        first = next((eid for sid, eid, _ in els if sid == target), None)
        if first is not None:
            return first
    asked = _words(heard)
    best: tuple[int, int] = (0, -1)
    for k, (_, _, text) in enumerate(els):
        shared = asked & _words(text)
        if not shared:
            continue
        score = len(shared)
        if score < 2 and max(len(w) for w in shared) < 6:
            continue
        if (score, k) >= best:
            best = (score, k)
    return els[best[1]][1] if best[1] >= 0 else None
