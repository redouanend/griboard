"""R13 (test of 10/12, point 81): the question of a step never names a point, a line or a figure
by a letter that is written nowhere on the board (« la sécante AB » when A and B were drawn but
not named). Checked by the code once the step is valid:

- a name right after a noun of geometry (« la sécante AB », « les points A et B », « la tangente
  en A », « le segment [AB] ») is taken out by the code: « la sécante », « les points »;
- a name the code cannot take out without breaking the sentence (« Que vaut [AB] ? ») is left to
  a short repair of the question alone (`left`); never a refused step for it.

What counts as written: the texts, formulas, lists, labels, axes and cells of every element of
the steps played so far and of this step (an erased one too: it was read). The question box
itself is never counted (it is the sentence checked).
"""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_rx = re.compile  # regular expressions only (no Python evaluation anywhere)

# the keys of an element whose strings are written on the board
_WRITTEN = {
    "text", "tex", "items", "title", "lines", "label", "xlabel", "ylabel", "values", "xs",
    "head", "cells", "p", "result", "params",
}  # fmt: skip
# never written on the board: what is said, the question box, ids and styles
_NOT_BOARD = {"say", "question", "id", "type", "color", "role", "symbol", "sym", "d", "fn"}

_TEX_COMMAND = _rx(r"\\[A-Za-z]+")
# a capital letter (or 2 to 4 of them: « AB », « ABC ») standing alone, primes allowed
_LETTERS = _rx(r"(?<![A-Za-zÀ-ÖØ-öø-ÿ])([A-Z]{1,4})'*(?![A-Za-zÀ-ÖØ-öø-ÿ])")

_NOUNS = (
    r"points?|droites?|demi-droites?|s[ée]cantes?|tangentes?|segments?|triangles?|"
    r"quadrilat[èe]res?|carr[ée]s?|rectangles?|parall[ée]logrammes?|losanges?|polygones?|"
    r"cercles?|courbes?|figures?|vecteurs?|angles?|c[ôo]t[ée]s?|sommets?|milieux?|milieu|"
    r"arcs?|cordes?|rayons?|diam[èe]tres?|hauteurs?|m[ée]dianes?|m[ée]diatrices?|"
    r"bissectrices?|longueurs?|distances?|aires?|p[ée]rim[èe]tres?|centres?|rep[èe]res?"
)
# one name: « A », « AB », « A' », « (AB) », « [AB] », « $AB$ », « $\overrightarrow{AB}$ »
_NAME = r"\$?[(\[]?\$?(?:\\(?:overrightarrow|vec|overline)\{)?[A-Z]{1,4}'*\}?\$?[)\]]?\$?"
_AFTER_NOUN = _rx(
    rf"(?i:\b(?:{_NOUNS}))(?P<tail>(?:\s+(?i:en|de|du))?\s+(?P<names>{_NAME}"
    rf"(?:\s*(?:,|\bet\b|\bou\b)\s*{_NAME})*))(?![A-Za-zÀ-ÖØ-öø-ÿ0-9'_^{{])"
)
# a name the code cannot take out: « [AB] », « (AB) », « $AB$ » (looked for only in a sentence
# about a figure: « (ML) », « $R$ » elsewhere are an acronym, a quantity)
_BRACKETED = _rx(r"\[\s*[A-Z]{2,4}\s*\]|\(\s*[A-Z]{2,4}\s*\)|\$\s*[A-Z]{2,4}'*\s*\$")
_GEOMETRY = _rx(rf"(?i:\b(?:{_NOUNS})\b)")
# capitals that are an acronym, never the name of a point (« la courbe ROC »)
ACRONYMS = {
    "ROC", "AUC", "PIB", "ADN", "ARN", "QCM", "IA", "ML", "SVM", "PCA", "ACP", "TVA", "USA",
    "UE", "ONU", "OK", "KNN", "RNN", "CNN", "GPU", "CPU", "LLM", "API", "SQL", "HTML", "CSS",
    "URL", "PDF", "SI", "UV", "IR", "RMS", "PH", "IRM", "SNCF", "TGV", "XIX", "XX", "XVI",
    "XVII", "XVIII", "XXI", "III", "II", "IV", "VI", "VII", "VIII", "IX", "XI", "XII",
}  # fmt: skip


def _acronym(names: str) -> bool:
    return any(m.group(1) in ACRONYMS for m in _LETTERS.finditer(_TEX_COMMAND.sub(" ", names)))


def _strings(node: Any, written: bool = False) -> Iterable[str]:
    if isinstance(node, str):
        if written:
            yield node
    elif isinstance(node, dict):
        for key, value in node.items():
            if key in _NOT_BOARD:
                continue
            yield from _strings(value, written or key in _WRITTEN)
    elif isinstance(node, list):
        for value in node:
            yield from _strings(value, written)


def letters_of(text: str) -> set[str]:
    """The capital letters that name something in `text` (« AB » gives A and B)."""
    plain = _TEX_COMMAND.sub(" ", text)
    return {c for m in _LETTERS.finditer(plain) for c in m.group(1)}


def board_letters(steps: Iterable[Any]) -> set[str]:
    """The letters written on the board by these steps (models or dumped dicts)."""
    found: set[str] = set()
    for step in steps:
        raw = step if isinstance(step, dict) else step.model_dump(mode="json", by_alias=True)
        for beat in raw.get("beats") or []:
            for text in _strings(beat.get("do") or []):
                found |= letters_of(text)
        if raw.get("board"):
            for text in _strings(raw["board"]):
                found |= letters_of(text)
    return found


def _tidy(text: str) -> str:
    text = re.sub(r"[ \t]{2,}", " ", text)
    text = re.sub(r" +([,.;)])", r"\1", text)
    return text.strip()


def without_letters(text: str, board: set[str]) -> tuple[str, list[str], list[str]]:
    """`text` with each name after a noun of geometry that the board does not show taken out;
    the names taken out, and the names still there that the board does not show (bracketed or
    in a formula: only a repair can rewrite them)."""
    removed: list[str] = []

    def strip(m: re.Match) -> str:
        if letters_of(m.group("names")) <= board or _acronym(m.group("names")):
            return m.group(0)
        removed.append(m.group("names").strip())
        return m.group(0)[: m.start("tail") - m.start()]

    out = _tidy(_AFTER_NOUN.sub(strip, text)) if _AFTER_NOUN.search(text) else text
    left = [
        m.group(0)
        for m in _BRACKETED.finditer(out)
        if _GEOMETRY.search(text) and not letters_of(m.group(0)) <= board
        and not _acronym(m.group(0))
    ]  # fmt: skip
    return out, removed, left


def unnamed_letters(question: Any, board: set[str]) -> tuple[Any, list[str], list[str]]:
    """The question (a model) with the names that the board does not show taken out of its
    `ask`, choices and hints; the lines for the journal; the names left (a repair)."""
    lines: list[str] = []
    left: list[str] = []
    update: dict[str, Any] = {}

    def fix(where: str, text: str) -> str:
        out, removed, rest = without_letters(text, board)
        if removed:
            lines.append(f"{where}: letters not on the board taken out: {', '.join(removed)}")
        left.extend(rest)
        return out

    ask = fix("question", question.ask)
    if ask != question.ask:
        update["ask"] = ask
    if question.choices:
        choices = [fix(f"choice {i}", c) for i, c in enumerate(question.choices)]
        if choices != question.choices:
            update["choices"] = choices
    hints = [fix(f"hint {i}", h) for i, h in enumerate(question.hints)]
    if hints != question.hints:
        update["hints"] = hints
    return (question.model_copy(update=update) if update else question), lines, left


def letters_error(left: list[str]) -> str:
    """The message of the short repair of the question (the names the board does not show)."""
    names = ", ".join(dict.fromkeys(left))
    return (
        f"question_letters: the question names {names}, written nowhere on the board: name"
        " the points on the board first, or say it without letters (« la sécante », « le"
        " segment »)"
    )
