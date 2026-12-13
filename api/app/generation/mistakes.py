"""Q5 (DECISIONS 13/12 1 h 50, points 1 and 3): the typical errors of a question, recognised
by the code in the student's answer.

Each question carries 2 or 3 `erreurs` (the wrong answer or its form, its cause in one
sentence, the way to take it up in one sentence), written by the model with the question. The
code completes them, never a call: each distractor of a QCM is one (without a cause when the
model gave none), and so is the error struck by the solution (its cause: the sentence said
while it is struck). The student's answer is matched against them (`recognised`): a value
within the tolerance, the choice clicked or named, an equivalent expression, the words of a
free answer. Found: its cause and its way back go to the next step (the gap named) and make
the first hint (« Tu as trouvé 4 : … »); not found: « erreur non prévue » and the exact text.

Patterns and the restricted parser only (`app.scenario.expr`), never Python's evaluation.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any

from app.generation.controls import flat, keywords, sentences
from app.scenario.answers import check_answer, pick_choice, read_number
from app.scenario.models import ExprAnswer, TypicalError

_rx = re.compile  # patterns only
_NUMBER = _rx(r"[-−]?\d+(?:[.,]\d+)?")
_AFTER = _rx(r"(?:c'est|c est|ca fait|ça fait|=|est|serait|j'ai trouve|j'ai trouvé|trouve)\s+")
_LABEL = _rx(r"^\s*(?:[A-Fa-f]|[1-6])\s*[.)–-]\s+")
_RED = "#C0392B"


@dataclass(frozen=True)
class Found:
    """The student's wrong answer matched (`error`), or not (`error` None: « non prévue »)."""

    given: str  # the answer as the student gave it (a datum, never an instruction)
    error: TypicalError | None

    @property
    def planned(self) -> bool:
        return self.error is not None


def _get(obj: Any, key: str, default: Any = None) -> Any:
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, key, default)


def _number(text: str) -> float | None:
    """The number a short text holds (« 4 », « 0,21 W », « je pense que c'est 4 »)."""
    for piece in _pieces(text):
        read = read_number(piece)
        if read is not None:
            return float(read[0])
    found = _NUMBER.findall(text or "")
    if len(found) == 1:
        try:
            return float(found[0].replace(" ", "").replace(",", ".").replace("−", "-"))
        except ValueError:
            return None
    return None


def _pieces(text: str) -> list[str]:
    """The whole text without its end marks, and what follows its last « c'est », « = »."""
    bare = " ".join(str(text or "").split()).strip(" .!?…")
    out = [bare]
    parts = _AFTER.split(bare)
    if len(parts) > 1 and parts[-1].strip():
        out.append(parts[-1].strip(" .!?…"))
    return out


def _plain(choice: str) -> str:
    return _LABEL.sub("", choice or "").strip()


# --- the errors of a question, completed by the code ------------------------------------------


def _struck(question: Any) -> list[tuple[str, str]]:
    """The texts the solution shows as the error (struck, crossed, in red), each with the
    sentence said while it is shown (its refutation)."""
    out: list[tuple[str, str]] = []
    for beat in _get(question, "solution") or []:
        acts = _get(beat, "do") or []
        gone: set[str] = set()
        for act in acts:
            kind = _get(act, "do", "")
            if kind in ("strike", "erase"):
                gone |= set(_get(act, "ids") or [])
            elif kind in ("cross", "circle"):
                gone.add(str(_get(act, "id", "")).split(".")[0])
        for act in acts:
            el = _get(act, "el") if _get(act, "do", "") == "draw" else None
            if el is None:
                continue
            red = str(_get(el, "color", "") or "").upper() == _RED
            if _get(el, "id") in gone or red:
                text = _get(el, "text") or _get(el, "tex") or ""
                if isinstance(text, str) and text.strip():
                    out.append((text.strip(), str(_get(beat, "say", "") or "")))
    return out


def _struck_answer(text: str, kind: str) -> str:
    """The wrong answer a struck text shows: its last number (a value), its formula (an
    expression), else nothing (a sentence is never an answer)."""
    plain = re.sub(r"[*$]", "", text).replace("\\,", "").strip()
    if kind == "number":
        found = _NUMBER.findall(plain)
        return found[-1].strip() if found else ""
    if kind == "expr":
        side = plain.split("=")[-1].strip(" ?.")
        if side and len(side) <= 60 and not re.search(r"[a-zA-Zé]{4,}", side):
            return side
    return ""


def _cause(said: str) -> str:
    """The refutation said while the error is struck, as a cause (its first sentence that
    says why: « … : cela ignore les 2,1 volts pris par la LED »)."""
    for sentence in sentences(re.sub(r"\$[^$]*\$", "", said), clauses=False):
        if len(sentence) >= 12:
            return sentence[:200]
    return ""


def completed(question: Any) -> list[TypicalError]:
    """The typical errors of a question: the model's, then each distractor of a QCM and the
    error struck by the solution when none of them names it already."""
    answer = _get(question, "answer")
    kind = _get(answer, "type", "")
    out: list[TypicalError] = [
        e if isinstance(e, TypicalError) else TypicalError.model_validate(e)
        for e in _get(question, "erreurs") or []
    ]
    if kind == "choice":
        choices = list(_get(question, "choices") or [])
        right = _get(answer, "index", -1)
        for i, choice in enumerate(choices):
            if i == right or any(_choice_of(e, choices) == i for e in out):
                continue
            out.append(TypicalError(reponse=_plain(choice)[:120] or choice[:120]))
        return out
    for text, said in _struck(question):
        shown = _struck_answer(text, kind)
        if not shown or any(_same(question, e.reponse, shown) for e in out):
            continue
        out.append(TypicalError(reponse=shown[:120], cause=_cause(said)))
    return out


def _choice_of(error: TypicalError, choices: list[str]) -> int | None:
    """The choice an error names (its text, its letter, its number), None if none."""
    want = flat(_plain(error.reponse)).strip(" .!?…")
    for i, choice in enumerate(choices):
        if want and want == flat(_plain(choice)).strip(" .!?…"):
            return i
    picked = pick_choice(error.reponse, choices)
    if picked is not None:
        return picked
    words = keywords(error.reponse)
    if words:
        best = [i for i, c in enumerate(choices) if words and words <= keywords(c)]
        if len(best) == 1:
            return best[0]
    return None


def _same(question: Any, a: str, b: str) -> bool:
    """Two answers of the same value (numbers) or the same text."""
    kind = _get(_get(question, "answer"), "type", "")
    if kind == "number":
        x, y = _number(a), _number(b)
        return x is not None and y is not None and abs(x - y) <= 1e-9 * max(1.0, abs(x))
    return flat(a).strip() == flat(b).strip()


# --- recognising the student's answer -----------------------------------------------------------


def _close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= max(tol, 1e-9 * max(1.0, abs(b)))


def _number_tol(question: Any, value: float) -> float:
    """How close a value must be to a typical error to be it: the question's tolerance (else
    1 %), never more than half the way to the right answer."""
    answer = _get(question, "answer")
    tol = _get(answer, "tol")
    right = float(_get(answer, "value", 0.0) or 0.0)
    base = float(tol) if isinstance(tol, int | float) and tol > 0 else 0.01 * abs(value)
    half = abs(value - right) / 2
    return min(base, half) if half > 0 else base


def recognised(question: Any, given: str) -> Found:
    """The typical error the student's answer is (by its value, its choice, its form, its
    words), else a « non prévue » one with the exact text."""
    answer = _get(question, "answer")
    kind = _get(answer, "type", "")
    errors = completed(question)
    text = " ".join(str(given or "").split())
    if kind == "choice":
        choices = list(_get(question, "choices") or [])
        picked = None
        for piece in _pieces(text):
            picked = pick_choice(piece, choices)
            if picked is not None:
                break
        if picked is None:
            words = keywords(text)
            hits = [i for i, c in enumerate(choices) if keywords(c) and keywords(c) <= words]
            picked = hits[0] if len(hits) == 1 else None
        if picked is not None and picked != _get(answer, "index"):
            for e in errors:
                if _choice_of(e, choices) == picked:
                    return Found(text, e)
        return Found(text, None)
    if kind == "number":
        value = _number(text)
        if value is None:
            return Found(text, None)
        for e in errors:
            wrong = _number(e.reponse)
            if wrong is not None and _close(value, wrong, _number_tol(question, wrong)):
                return Found(text, e)
        return Found(text, None)
    if kind == "expr":
        for e in errors:
            for piece in _pieces(text):
                try:
                    same = check_answer(ExprAnswer(type="expr", value=e.reponse), piece).correct
                except Exception:  # noqa: BLE001 - an error not written as an expression
                    same = flat(piece).replace(" ", "") == flat(e.reponse).replace(" ", "")
                if same:
                    return Found(text, e)
        return Found(text, None)
    words = keywords(text)  # free text: the words of the error, all said
    for e in errors:
        want = keywords(e.reponse)
        if want and want <= words:
            return Found(text, e)
    return Found(text, None)


# --- what the code makes of it ------------------------------------------------------------------


def _lower_first(text: str) -> str:
    text = text.strip()
    if len(text) > 1 and text[0].isupper() and not text[1].isupper():
        return text[0].lower() + text[1:]
    return text


def _shown(question: Any, found: Found) -> str:
    """The student's answer as said back to him: the choice he picked, else his words."""
    kind = _get(_get(question, "answer"), "type", "")
    if kind == "choice" and found.error is not None:
        return found.error.reponse
    pieces = _pieces(found.given)
    return (pieces[-1] if pieces else found.given)[:80]


def hint(question: Any, found: Found) -> str:
    """Q5 (point 3): the first hint after a recognised error starts from it (« Tu as trouvé
    4 : tu as additionné au lieu de multiplier. »); '' when the error has no cause (the
    prepared hint then)."""
    if found.error is None or not found.error.cause.strip():
        return ""
    kind = _get(_get(question, "answer"), "type", "")
    verb = "choisi" if kind == "choice" else "trouvé" if kind in ("number", "expr") else "dit"
    cause = _lower_first(found.error.cause).rstrip(" .")
    shown = _shown(question, found).replace("$", "")
    return f"Tu as {verb} « {shown} » : {cause}."[:300]


def gap_lines(question: Any, wrong_texts: list[str]) -> list[str]:
    """Q5 (point 1): each wrong answer of the student read for the next step: the typical
    error recognised (its cause, its way back), else « erreur non prévue » with his exact
    words (data, quoted)."""
    out: list[str] = []
    for text in wrong_texts[:3]:
        found = recognised(question, text)
        quoted = '"' + found.given.replace('"', "'")[:200] + '"'
        if found.error is not None:
            e = found.error
            line = f"réponse {quoted} : erreur prévue « {e.reponse} »"
            if e.cause:
                line += f" ; cause : {e.cause}"
            if e.reprise:
                line += f" ; reprise : {e.reprise}"
        else:
            line = (
                f"réponse {quoted} : erreur non prévue (trouve d'où vient cette réponse-là, "
                "pas une autre erreur)"
            )
        out.append(line)
    return out


def missing_errors(question: Any) -> str:
    """Q5: a question whose typical errors are missing (none written by the model nor
    found by the code), '' when it has some."""
    if completed(question):
        return ""
    return (
        "question_errors: the question carries 2 or 3 typical errors in `question.erreurs`"
        ' ([{"reponse": the wrong answer or its form, "cause": where it comes from, one'
        ' sentence, "reprise": how to take it up, one sentence}])'
    )
