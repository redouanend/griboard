"""The result of a question written by the code (Q10): numbers said and written in French, the
rounding asked, the boxed result, the correction of a wrong answer. Split out of `fil.py` (N1a)."""

from __future__ import annotations

import json
import math
import re
from typing import TYPE_CHECKING, Any

from app.generation import (
    controls,
    tournures,
)
from app.generation.fil_base import (
    _dump,
)
from app.scenario.models import Step

if TYPE_CHECKING:
    from app.generation.fil import FilSession


_rx = re.compile  # patterns only (no Python evaluation anywhere)


RESULT_SAY = tournures.RESULT[0]  # Q10: one of `tournures.RESULT`, rotating


def _number_fr(value: float) -> str:
    """2.0 -> « 2 », 18000 -> « 18 000 », 25.2 -> « 25,2 » (French writing)."""
    text = f"{value:,.6f}".rstrip("0").rstrip(".")
    return text.replace(",", "\u202f").replace(".", ",")


# Q3 (bench of 12/12): the echo wrote the error of the solution, the raw value (« 5 m/s^2 »)
# or more decimals than asked (« 1 591,5 Hz » for « arrondi à l'unité »)
_ERROR_START = _rx(r"^\W*(?:on pourrait|erreur|pi[eè]ge|faux|attention|non\b|pas\b)", re.I)


_PLACES = {"l'unité": 0, "l’unité": 0, "dixième": 1, "centième": 2, "millième": 3}


def _rounding(question: Any) -> tuple[int | None, int | None]:
    """The rounding the question asks (decimals, or significant figures), else from its
    tolerance (tol 0.5: the unit, 0.05: the tenth)."""
    ask = question.ask.casefold()
    for word, places in _PLACES.items():
        if re.search(rf"\b(?:arrondie?s?|à|au)\s+(?:l[’']unité|{word})", ask) or (
            word in ask and "arrondi" in ask
        ):
            return places, None
    m = re.search(r"(\d)\s*chiffres?\s*significatifs?", ask)
    if m:
        return None, int(m.group(1))
    tol = question.answer.tol or 0
    if tol > 0:
        return max(0, math.ceil(-math.log10(2 * tol) - 1e-9)), None
    return None, None


def _rounded(question: Any) -> float:
    value = float(question.answer.value)
    places, figures = _rounding(question)
    if figures and value:
        places = max(0, figures - 1 - math.floor(math.log10(abs(value))))
    return round(value, places) if places is not None else value


def unit_text(unit: str | None) -> str:
    """« m/s^2 » → « m/s² », « kg*m » → « kg·m » (the unit as written by hand)."""
    if not unit:
        return ""
    sup = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")
    unit = re.sub(r"\^\{?(-?\d+)\}?", lambda m: m.group(1).translate(sup), unit)
    return unit.replace("*", "·")


def _errors_of(question: Any) -> set[str]:
    """The elements of a solution that show the error (struck, crossed, circled, in red)."""
    out: set[str] = set()
    for beat in question.solution:
        for act in beat.do:
            kind = getattr(act, "do", "")
            if kind in ("strike", "erase"):
                out |= set(getattr(act, "ids", None) or [])
            elif kind in ("cross", "circle"):
                out.add(str(getattr(act, "id", "")).split(".")[0])
            el = getattr(act, "el", None)
            if kind == "draw" and str(getattr(el, "color", "") or "").upper() == "#C0392B":
                out.add(el.id)
    return out


def _solution_result(question: Any, wants: set[str]) -> dict | None:
    """The last line of the solution (a formula first, else a text) whose last number is the
    value (`wants`: its digits), never a line that shows the error."""
    errors = _errors_of(question)
    found: dict | None = None
    for beat in reversed(question.solution):
        for act in reversed(beat.do):
            if getattr(act, "do", "") != "draw":
                continue
            el = getattr(act, "el", None)
            kind = getattr(el, "type", "")
            if kind not in ("text", "math") or getattr(el, "id", "") in errors:
                continue
            text = getattr(el, "text", None) if kind == "text" else getattr(el, "tex", None)
            if not isinstance(text, str) or _digits(text) not in wants:
                continue
            if kind == "text" and (_ERROR_START.search(text) or "≠" in text):
                continue
            if kind == "math":
                return {"type": "math", "tex": text[:400]}
            found = found or {"type": "text", "text": text[:200]}
    return found


def _number_tex(value: float) -> str:
    return _number_fr(value).replace(",", "{,}").replace("\u202f", "\\,")


def result_line(question: Any) -> str:
    """R2: the line written under the calculation: the solution's last text that shows the
    value (« $I = 2\\,A$ »), else « Résultat : 2 A ». Q3: never a line of the error, the
    value rounded as asked, the unit written by hand (« m/s² »), the symbol asked when the
    question names one (« $u_1 = 4$ »)."""
    found = _number_result(question)
    return found["text"] if found["type"] == "text" else f"${found['tex']}$"


def _number_result(question: Any) -> dict:
    answer = question.answer
    value = _rounded(question)
    wants = {re.sub(r"\D", "", _number_fr(v)) for v in (value, float(answer.value))} - {""}
    found = _solution_result(question, wants)
    if found is not None:
        return found
    unit = f" {unit_text(answer.unit)}" if answer.unit else ""
    symbols = [c.strip() for c in re.findall(r"\$([^$]{1,16})\$", question.ask)]
    symbols = [c for c in symbols if re.fullmatch(r"[A-Za-z\\][\w\\{}^()',]*", c)]
    if len(symbols) == 1:
        return {
            "type": "text",
            "text": f"**Résultat :** ${symbols[0]} = {_number_tex(value)}${unit}",
        }
    return {"type": "text", "text": f"**Résultat :** {_number_fr(value)}{unit}"}


CHOICE_SAY = tournures.CHOICE[0]  # Q10: one of `tournures.CHOICE`, rotating


def _digits(text: str) -> str:
    numbers = re.findall(r"\d[\d\s\u202f{},.~\\]*", text)
    return re.sub(r"\D", "", numbers[-1]) if numbers else ""


def result_element(question: Any, el_id: str) -> dict:
    """R2: the text written under the calculation (`result_line`, Q3: a formula of the
    solution when there is one). R4: a right choice: the solution's last line (text or
    formula) that ends on the number of the choice (« ŷ = 7 + 0,5 × 3 = 8,5 »), else
    « Réponse : <the choice> ». Q3: never a line that shows the error."""
    if question.answer.type != "choice":
        return {"id": el_id, **_number_result(question)}
    choice = (question.choices or [""])[question.answer.index]
    want = _digits(choice)
    if want:
        found = _solution_result(question, {want})
        if found is not None:
            return (
                {"id": el_id, **found}
                if found["type"] == "math"
                else {
                    "type": "text",
                    "id": el_id,
                    "text": found["text"],
                }
            )
    shown = re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice).strip() or choice
    return {"type": "text", "id": el_id, "text": f"**Réponse :** {shown}"[:200]}


LETTERS = "ABCDEF"


def correct_answer(question: Any) -> tuple[str, str]:
    """R9 (feedback 59): the right answer of a question, as written on the board and as said
    (« **Bonne réponse :** C. Un vote », « la C »)."""
    answer = question.answer
    if answer.type == "choice":
        letter = LETTERS[answer.index] if answer.index < len(LETTERS) else str(answer.index + 1)
        choice = (question.choices or [""])[answer.index]
        shown = re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice).strip() or choice
        return f"**Bonne réponse :** {letter}. {shown}"[:200], f"la {letter}"
    if answer.type == "number":
        value = _number_fr(answer.value)
        unit = f" {answer.unit}" if answer.unit else ""
        return f"**Bonne réponse :** {value}{unit}"[:200], f"{value}{unit}"
    if answer.type == "expr":
        shown = str(answer.value).replace("**", "^").replace("*", "×")
        return f"**Bonne réponse :** {shown}"[:200], ""
    return f"**Bonne réponse :** {answer.criteria[0]}"[:200], ""


def _explanation(question: Any) -> str:
    """R9: one sentence that says why (the solution's first sentence, else the first hint),
    without board marks."""
    from app.generation.judge import sentences

    for text in [*(b.say for b in question.solution), *question.hints]:
        plain = re.sub(r"\$[^$]*\$|\*", "", text or "")
        plain = re.sub(r"\s+", " ", plain).strip()
        for sentence in sentences(plain):
            if len(sentence) >= 12:
                return sentence[:220]
    return ""


def correction_beat(
    question: Any, after: str, explain: bool = True, earlier: list[str] | None = None
) -> dict:
    """R9 (feedback 59): after a wrong answer, the next step starts by writing the question
    again (its « À toi » box went away with the step) and the right answer under it, with one
    sentence of explanation said. Written by the code, no call. Q5: `explain` false when the
    step holds the take-up of the error (it says why, from the student's own answer: the
    solution's first sentence often refutes another error)."""
    written, said = correct_answer(question)
    ask = re.sub(r"\s+", " ", question.ask).strip()
    lines = [
        {"do": "draw", "el": {"type": "text", "id": f"cq_{after}", "text": ask[:200]}},
        {"do": "draw", "el": {"type": "text", "id": f"res_{after}", "text": written}},
    ]
    # Q10: `earlier` (the sentences said so far): the first sentence rotates
    group = tournures.CORRECTION if said else tournures.CORRECTION_BARE
    first = tournures.pick(group, earlier or []).format(said=said)
    why = _explanation(question) if explain else ""
    say = f"{first} {why}".strip() if why and why not in first else first
    return {"say": say[:300], "do": lines}


# Q5 (point 5): right first time, a short validation (and the result when nothing shows it)
# Q10: the first variant of each group of `tournures`; the sentence said rotates (`tournures.pick`)
FIRST_SAY = tournures.FIRST[0]


HELPED_SAY = tournures.HELPED[0]


FIRST_RESULT_SAY = tournures.FIRST_RESULT[0]


FIRST_CHOICE_SAY = tournures.FIRST_CHOICE[0]


def _taken_up(step: Step) -> bool:
    """Q5: the step starts with a take-up of the error (its elements `rp_…`, or its first
    sentence quoting the answer)."""
    head = _dump(step.beats[0]) if step.beats else {}
    text = json.dumps(head, ensure_ascii=False)
    return '"rp_' in text or "tu as répondu" in text.casefold()


def _result_written(question: Any, step: Step) -> bool:
    """Q5 (point 5): the step already writes the result of `question` (its value's digits, or
    the words of the right choice) in its first beats: the code copies nothing under it."""
    if question.answer.type == "number":
        wants = {
            re.sub(r"\D", "", _number_fr(v)) for v in (_rounded(question), question.answer.value)
        }
        wants -= {""}
        if not wants:
            return False
    else:
        choice = (question.choices or [""])[question.answer.index]
        want_words = controls.keywords(re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice))
        if not want_words:
            return False
    for beat in step.beats[:2]:
        for act in beat.do:
            el = getattr(act, "el", None)
            if getattr(act, "do", "") != "draw" or el is None:
                continue
            text = getattr(el, "text", None) or getattr(el, "tex", None)
            if not isinstance(text, str):
                continue
            if question.answer.type == "number":
                if _digits(text) in wants:
                    return True
            elif want_words <= controls.keywords(text):
                return True
    return False


def _boxed_on_board(session: FilSession, question: Any) -> bool:
    """Q6 (point 7): the result of `question` is already boxed on the board, the same (its
    value's digits, or the words of the right choice), in the beats of the steps played."""
    if question.answer.type == "number":
        wants = {
            re.sub(r"\D", "", _number_fr(v)) for v in (_rounded(question), question.answer.value)
        } - {""}
        want_words: set[str] = set()
    else:
        wants = set()
        choice = (question.choices or [""])[question.answer.index]
        want_words = controls.keywords(re.sub(r"^\s*[A-Fa-f]\s*[.)]\s*", "", choice))
    if not wants and not want_words:
        return False
    for st in getattr(session, "steps", None) or []:
        raw = _dump(st)
        beats = [b for b in raw.get("beats") or [] if isinstance(b, dict)]
        boxed = {
            str(a.get("id"))
            for b in beats
            for a in b.get("do") or []
            if isinstance(a, dict) and a.get("do") == "box"
        }
        for b in beats:
            for a in b.get("do") or []:
                el = a.get("el") if isinstance(a, dict) and a.get("do") == "draw" else None
                if not isinstance(el, dict) or str(el.get("id")) not in boxed:
                    continue
                text = el.get("tex") or el.get("text")
                if not isinstance(text, str):
                    continue
                if wants and _digits(text) in wants:
                    return True
                if want_words and want_words <= controls.keywords(text):
                    return True
    return False
