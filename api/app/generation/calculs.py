"""Q6 (DECISIONS 13/12 5 h and 17 h, point 1): the calculations written on the board checked
by the code (we stay on Haiku: the progress comes from checks the code makes).

- **Each numeric equality** written in a step (its beats and the solution of its question:
  « 220 × 0,031² ≈ 0,22 W », « 6,9 × 0,031 ≈ 0,22 », « 10^{-4,76} ≈ 1,7 × 10^{-5} ») is
  computed again by the restricted evaluator (`app.scenario.expr`, never Python's): a result
  wrong at the rounding shown (more than half a unit of its last digit) is refused once
  (`calc_error`), then the code writes the right number in its place (`corrected`).
  Only a calculation with numbers alone is read (a letter, a unit inside: not compared).
- **The expected answer of a question is never the error the solution strikes** (nor one of
  its typical `erreurs`): refused (`answer_struck`).
Patterns and the restricted evaluator only.
"""

from __future__ import annotations

import copy
import math
import re
from dataclasses import dataclass
from typing import Any

from app.generation import mistakes
from app.generation.controls import flat, keywords
from app.scenario import expr as ex

_rx = re.compile  # patterns only
_RELATION = _rx(r"(?:=|≈|≃)")
_NUM = r"\d+(?:\.\d+)?"
# the number right after a relation: a mantissa, then « × 10^k » (scientific notation)
_RIGHT = _rx(rf"^\s*(-?)\s*({_NUM})(?:\s*\*\s*10\s*\^\s*\(?\s*(-?\s*{_NUM})\s*\)?)?")
_AFTER_RIGHT_OP = _rx(r"^\s*[-+*/^(\d]")
# what a calculation with numbers alone is made of (sqrt: the only function read)
_CALC_CHARS = _rx(r"[0-9.+\-*/^()\s]|sqrt")
_HAS_OP = _rx(rf"{_NUM}\s*\)?\s*[-+*/^]\s*\(?\s*-?\s*{_NUM}|sqrt\s*\(")
_SUPER = str.maketrans({"²": "^2", "³": "^3"})


def _braced(text: str, start: int) -> tuple[str, int] | None:
    """The content of the group `{…}` opening at `start`, and the index after it."""
    if start >= len(text) or text[start] != "{":
        return None
    depth = 0
    for i in range(start, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[start + 1 : i], i + 1
    return None


def _tex_groups(text: str) -> str:
    """`\\frac{a}{b}` → `((a)/(b))`, `\\sqrt{a}` → `sqrt(a)`, `^{k}` → `^(k)`, other braces
    dropped (`\\text{W}`, `\\mathrm{…}` keep their letters: never a number alone)."""
    out, i = [], 0
    while i < len(text):
        if text.startswith("\\dfrac", i) or text.startswith("\\tfrac", i):
            text = text[:i] + "\\frac" + text[i + 6 :]
        if text.startswith("\\frac", i):
            a = _braced(text, i + 5)
            b = _braced(text, a[1]) if a else None
            if a and b:
                out.append(f"(({_tex_groups(a[0])})/({_tex_groups(b[0])}))")
                i = b[1]
                continue
        if text.startswith("\\sqrt", i):
            a = _braced(text, i + 5)
            if a:
                out.append(f"sqrt({_tex_groups(a[0])})")
                i = a[1]
                continue
        if text.startswith("^{", i):
            a = _braced(text, i + 1)
            if a:
                out.append(f"^({_tex_groups(a[0])})")
                i = a[1]
                continue
        out.append(text[i])
        i += 1
    return "".join(out)


def plain(text: str) -> str:
    """A formula or a sentence in the evaluator's terms (« $220 \\times 0{,}031^2 \\approx
    0{,}22$ » → « 220 * 0.031^2 ≈ 0.22 »); letters kept (never run)."""
    text = text.replace("{,}", ",").replace("\\,", " ").replace("\\;", " ").replace("~", " ")
    text = text.replace("\u202f", " ").replace("\u00a0", " ").replace("\u2009", " ")
    text = text.replace("\\ ", " ").replace("\\%", "%")
    text = text.replace("$", " ").replace("**", " ")
    text = re.sub(r"\\(?:approx|simeq)\b", "≈", text)
    text = re.sub(r"\\(?:times|cdot)\b|[×·]", "*", text)
    text = re.sub(r"\\div\b|÷", "/", text)
    text = re.sub(r"\\left|\\right", "", text)
    text = _tex_groups(text.translate(_SUPER))
    text = text.replace("−", "-").replace("{", "(").replace("}", ")")
    text = re.sub(r"(?<=\d),(?=\d)", ".", text)
    return re.sub(r"(?<=\d) (?=\d{3}(?!\d|\.\d))", "", text)  # « 18 000 »


def _left_calc(left: str) -> str:
    """The calculation with numbers alone that ends `left` (« P = 220 * 0.031^2 » → « 220 *
    0.031^2 »), '' when none (a letter or a unit before the relation)."""
    end = len(left.rstrip())
    i = end
    while i > 0:
        if left[max(0, i - 4) : i] == "sqrt":
            i -= 4
            continue
        if _CALC_CHARS.fullmatch(left[i - 1]):
            i -= 1
            continue
        break
    chunk = left[i:end].strip()
    before = left[:i].rstrip()[-1:]
    if chunk and chunk[0] in "+-*/^(" and before and (before.isalnum() or before in "_)]"):
        return ""  # « 2a + 3 + 1 »: a letter takes part in the calculation
    # the calculation starts with a number, a parenthesis, a minus or sqrt, balanced
    while chunk and (chunk[0] in "+*/^)" or chunk.count(")") > chunk.count("(")):
        if chunk[0] in "+*/^)":
            chunk = chunk[1:].lstrip()
            continue
        break
    while chunk.count("(") > chunk.count(")") and chunk.startswith("("):
        chunk = chunk[1:].lstrip()
    if not chunk or chunk.count("(") != chunk.count(")") or not _HAS_OP.search(chunk):
        return ""
    return chunk


@dataclass(frozen=True)
class Wrong:
    """A numeric equality whose result is wrong at the rounding shown."""

    el: str  # the element written
    calc: str  # the calculation, as read
    shown: str  # the result as written (« 0.22 »)
    right: str  # the right result at the same rounding (« 0.21 »)
    value: float  # the value computed

    def message(self, step_id: str) -> str:
        return (
            f"calculation: step `{step_id}`, element `{self.el}`: « {self.calc} » gives"
            f" {_fmt(self.value)}, not {self.shown.replace('.', ',')} (at the rounding shown:"
            f" {self.right.replace('.', ',')}). Write each result computed from the numbers"
            " written just before it (the rounded ones), or write the exact form first"
        )


def _fmt(v: float) -> str:
    return f"{v:.6g}".replace(".", ",")


def _decimals(num: str) -> int:
    return len(num.split(".")[1]) if "." in num else 0


def wrong_equalities(text: str, el: str = "") -> list[Wrong]:
    """The equalities of a text whose calculation does not give the number written after
    them (half a unit of its last digit of slack, the scientific notation read)."""
    p = plain(text)
    marks = list(_RELATION.finditer(p))
    out: list[Wrong] = []
    for k, m in enumerate(marks):
        start = marks[k - 1].end() if k else 0
        calc = _left_calc(p[start : m.start()])
        if not calc:
            continue
        stop = marks[k + 1].start() if k + 1 < len(marks) else len(p)
        rest = p[m.end() : stop]
        r = _RIGHT.match(rest)
        if r is None or _AFTER_RIGHT_OP.match(rest[r.end() :]):
            continue  # the right side is a calculation too, or nothing: not compared
        if re.match(r"\s*[A-Za-z_(]", rest[r.end() :]) and r.group(3) is None:
            # a unit may follow (« 0,22 W »), never a letter glued as a factor (« 2x »)
            if re.match(r"[A-Za-z_(]", rest[r.end() :]):
                continue
        try:
            got = ex.evaluate(calc.replace(" ", ""), {})
        except Exception:  # noqa: BLE001 - not read by the restricted parser: not compared
            continue
        if not math.isfinite(got):
            continue
        mant, exp = r.group(2), r.group(3)
        sign = -1.0 if r.group(1) else 1.0
        scale = 10.0 ** float(exp.replace(" ", "")) if exp else 1.0
        shown = sign * float(mant) * scale
        d = _decimals(mant)
        tol = 0.5 * 10.0**-d * scale
        percent = re.match(r"\s*\\?%", rest[r.end() :]) is not None
        if percent and abs(got) <= 1.5:  # « 9/18 = 50 % »: the calculation gives a share
            got *= 100
        if abs(got - shown) <= tol * (1 + 1e-6) + 1e-12 * max(1.0, abs(shown)):
            continue
        right = f"{abs(got) / scale:.{d}f}"
        if right == mant:
            continue
        shown_txt = (r.group(1) or "") + mant
        out.append(Wrong(el, calc, shown_txt, ("-" if got < 0 else "") + right, got))
    return out


def _elements(step: dict) -> list[tuple[dict, str]]:
    """(element, its key holding text) of the step: beats and the solution of its question,
    figures' children included."""
    beats = list(step.get("beats") or [])
    q = step.get("question")
    if isinstance(q, dict):
        beats += q.get("solution") or []
    out: list[tuple[dict, str]] = []

    def walk(el: Any) -> None:
        if not isinstance(el, dict):
            return
        kind = el.get("type")
        if kind == "math" and isinstance(el.get("tex"), str):
            out.append((el, "tex"))
        elif kind in ("text", "label") and isinstance(el.get("text"), str):
            out.append((el, "text"))
        for child in el.get("items") or [] if kind in ("figure", "group") else []:
            walk(child)

    for beat in beats:
        for act in (beat.get("do") or []) if isinstance(beat, dict) else []:
            if isinstance(act, dict) and act.get("do") == "draw":
                walk(act.get("el"))
    return out


def step_wrong(step: dict) -> list[Wrong]:
    """The wrong equalities written by a raw step."""
    out: list[Wrong] = []
    for el, key in _elements(step):
        out += wrong_equalities(el[key], str(el.get("id") or ""))
    return out


def calc_error(step: dict) -> str:
    """The refusal of a step with a wrong calculation ('' if none); two at most named."""
    found = step_wrong(step)
    sid = str(step.get("id") or "")
    return " ; ".join(w.message(sid) for w in found[:2])


def _forms(num: str) -> list[str]:
    """The ways a number may be written (« 0.22 »: « 0{,}22 », « 0,22 », « 0.22 »)."""
    if "." not in num:
        return [num]
    a, b = num.split(".")
    return [f"{a}{{,}}{b}", f"{a},{b}", f"{a}.{b}"]


_REL_SRC = r"(=|≈|≃|\\approx|\\simeq)"


def corrected(step: dict) -> tuple[dict, list[str]]:
    """The last resort (no call): each wrong result replaced by the right one at the same
    rounding, in the same writing (« 0{,}22 » → « 0{,}21 »); the lines for the journal."""
    found = step_wrong(step)
    if not found:
        return step, []
    out = copy.deepcopy(step)
    lines: list[str] = []
    for el, key in _elements(out):
        for w in wrong_equalities(el[key], str(el.get("id") or "")):
            text = el[key]
            pairs = zip(_forms(w.shown.lstrip("-")), _forms(w.right.lstrip("-")), strict=True)
            for form, new in pairs:
                pat = _rx(_REL_SRC + r"(\s*-?\s*)" + re.escape(form) + r"(?![\d])")
                if pat.search(text):
                    el[key] = pat.sub(lambda m, n=new: m.group(1) + m.group(2) + n, text, count=1)
                    lines.append(
                        f"calcul corrigé par le code (`{w.el}`) : « {w.calc} » ≈"
                        f" {w.right.replace('.', ',')} (écrit {w.shown.replace('.', ',')})"
                    )
                    break
    return out, lines


# --- the expected answer is never the struck error ---------------------------------------------


def answer_struck(step: dict) -> str:
    """The refusal of a question whose expected answer is the error its solution strikes (or
    one of its `erreurs`), '' if none."""
    q = step.get("question")
    if not isinstance(q, dict):
        return ""
    answer = q.get("answer") if isinstance(q.get("answer"), dict) else {}
    kind = answer.get("type")
    errors = [str(e.get("reponse") or "") for e in q.get("erreurs") or [] if isinstance(e, dict)]
    struck = [mistakes._struck_answer(t, kind or "") for t, _ in mistakes._struck(q)]
    texts = [t for t, _ in mistakes._struck(q)]
    sid = str(step.get("id") or "")
    if kind == "number" and isinstance(answer.get("value"), int | float):
        value = float(answer["value"])
        for cand in [*errors, *struck]:
            got = mistakes._number(cand) if cand else None
            if got is not None and abs(got - value) <= 1e-9 * max(1.0, abs(value)):
                return _struck_message(sid, cand)
    elif kind == "choice":
        choices = [c for c in q.get("choices") or [] if isinstance(c, str)]
        i = answer.get("index")
        if isinstance(i, int) and 0 <= i < len(choices):
            right = mistakes._plain(choices[i])
            want = keywords(right)
            for cand in errors:
                if cand and flat(mistakes._plain(cand)).strip() == flat(right).strip():
                    return _struck_message(sid, cand)
            for t in texts:
                if want and len(want) >= 2 and want <= keywords(t):
                    return _struck_message(sid, t)
    elif kind == "expr":
        right = str(answer.get("expr") or answer.get("value") or "")
        norm = re.sub(r"\s", "", flat(right))
        for cand in [*errors, *struck]:
            if norm and cand and re.sub(r"\s", "", flat(cand)) == norm:
                return _struck_message(sid, cand)
    return ""


def _struck_message(sid: str, what: str) -> str:
    return (
        f"answer_struck: step `{sid}`: the expected answer of the question is the error its"
        f" solution strikes (or one of its `erreurs`): « {what[:80]} ». Compute the answer from"
        " the data again: the right one is expected, the error is struck"
    )
