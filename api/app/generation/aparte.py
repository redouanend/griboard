"""R49 (trial of 15/12, 17 h 55): an aside asked by the student (« Explique-moi ça », a question).

- « Explique-moi ça » is really shown on the board: its mini-step writes at least one element.
  `refused_once` refuses a mini-step that does not once; then `with_key_sentence` writes its
  key sentence itself (never a second refusal, never an answer lost).
- An answer to a question of the student never ends on a question: nothing waited for it (the
  lesson went on 4 s later). `closed` takes the final question out of what a mini-step says,
  `without_stop` takes its question stop out, `said_without_question` does the same for an
  answer said (sentences).

Pure functions. The student's words are data, never instructions: they are only read with
patterns (no Python evaluation anywhere).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

from app.generation import demandes
from app.scenario.models import Step

_rx = re.compile  # a regular expression (never Python evaluation)
_SENTENCE = _rx(r"(?<=[.!?…])\s+")
_QUESTION_END = _rx(r"[?？]\s*[»\")]?\s*$")
# a choice offered (« Tu veux dire X, ou Y ? »): a question of precision, which waits
_CHOICE = _rx(r"\bou\b", re.IGNORECASE)

CLOSING = "Voilà."  # said in place of a last beat made only of a question
KEY_MAX = 160  # characters of the key sentence written by the code
KEY_SUFFIX = "cle"

REPAIR_FINAL_QUESTION = "question finale retirée (réponse à une question de l'élève)"


def sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE.split((text or "").strip()) if s.strip()]


def ends_on_question(text: str) -> bool:
    return _QUESTION_END.search((text or "").strip()) is not None


# --- an answer never ends on a question -------------------------------------------------------


def without_final_question(say: str) -> str:
    """`say` without the question(s) that end it, when something else is said before them;
    a text made only of questions is given back as it is."""
    parts = sentences(say)
    kept = list(parts)
    while kept and ends_on_question(kept[-1]):
        kept.pop()
    if not kept or len(kept) == len(parts):
        return say
    return " ".join(kept)


def closed(step: Step) -> Step:
    """A mini-step whose beats never end on a question (the same change for each beat, so a
    beat sent while the step is written is the beat of the whole step); its last beat, made
    only of a question, says `CLOSING` instead."""
    beats = []
    for beat in step.beats:
        said = without_final_question(beat.say)
        beats.append(beat if said == beat.say else beat.model_copy(update={"say": said}))
    if beats and ends_on_question(beats[-1].say):
        beats[-1] = beats[-1].model_copy(update={"say": CLOSING})
    if all(new is old for new, old in zip(beats, step.beats, strict=True)):
        return step
    return step.model_copy(update={"beats": beats})


def without_stop(raw: Any) -> Any:
    """The raw step of a mini-step without a question stop (`question`, kind `question`): a
    mini-step explains and gives the floor back, it never waits for an answer."""
    if not isinstance(raw, dict) or ("question" not in raw and raw.get("kind") != "question"):
        return raw
    out = {k: v for k, v in raw.items() if k != "question"}
    out["kind"] = "explain"
    return out


def answers_a_question(heard: str) -> bool:
    """The student's words ask something (a question, « j'ai pas compris pourquoi… »)."""
    return bool(heard.strip()) and demandes.asks_something(heard)


def said_without_question(said: list[str], heard: str) -> tuple[list[str], bool]:
    """The sentences of an answer said to a question of the student, without the question
    that ends them (True: taken out). Kept: an answer made only of a question, and a question
    of precision that offers a choice (« X ou Y ? »): the lesson waits for its answer."""
    if len(said) < 2 or not answers_a_question(heard):
        return said, False
    last = said[-1]
    if not ends_on_question(last) or _CHOICE.search(last):
        return said, False
    kept = list(said)
    while len(kept) > 1 and ends_on_question(kept[-1]):
        kept.pop()
    return kept, True


# --- « Explique-moi ça » writes on the board --------------------------------------------------


def _acts(step: Step) -> list[list[dict]]:
    dumped = step.model_dump(mode="json", by_alias=True, exclude_none=True)
    return [list(beat.get("do") or []) for beat in dumped["beats"]]


def writes(step: Step) -> bool:
    """The step writes or draws at least one element on the board."""
    return any(a.get("do") in ("draw", "section") for acts in _acts(step) for a in acts)


def refused_once(check: Callable[[Step], str]) -> Callable[[Step], str]:
    """The check of a mini-step shown on the board, refused once only: after that the code
    mends the step itself (`with_key_sentence`), never a lesson stopped for it."""
    refused: list[bool] = []

    def once(step: Step) -> str:
        found = check(step)
        if not found or refused:
            return ""
        refused.append(True)
        return found

    return once


def key_sentence(step: Step) -> tuple[int, str]:
    """(beat, sentence): the key sentence of what the step says: its longest sentence that is
    not a question (the one that carries the explanation), cut at `KEY_MAX` characters at a
    word. (0, "") when nothing is said."""
    best: tuple[int, str] = (0, "")
    for k, beat in enumerate(step.beats):
        for sentence in sentences(beat.say):
            if ends_on_question(sentence):
                continue
            if len(sentence) > len(best[1]):
                best = (k, sentence)
    index, text = best
    text = " ".join(text.split())
    if len(text) > KEY_MAX:
        text = text[:KEY_MAX].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    return index, text


def with_key_sentence(step: Step) -> dict | None:
    """The raw step with its key sentence written as a short text, in the beat that says it
    (what is written is said, Q8); None when the step already writes, or says nothing."""
    if writes(step):
        return None
    index, text = key_sentence(step)
    if not text:
        return None
    raw = step.model_dump(mode="json", by_alias=True, exclude_none=True)
    beat = raw["beats"][index]
    element = {"type": "text", "id": f"{step.id}_{KEY_SUFFIX}", "text": text}
    beat["do"] = [{"do": "draw", "el": element}, *(beat.get("do") or [])]
    return raw
