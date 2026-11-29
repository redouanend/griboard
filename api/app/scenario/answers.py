"""Expected answers: consistency checks (validator) and `check_answer` (for S12).

Validator (`answer_problems`):
- `number`: known unit (SI and common units, with prefixes, products, quotients and
  powers: "ft/min", "kN·m", "m/s^2", "cm²"); coherent `tol` (not more than half the value;
  0 only for an integer); `expr` (optional) recomputed like a `check`;
- `expr`: valid for the parser and convertible to SymPy;
- `choice`: all choices different (the index is checked by the schema).

`check_answer(expected, given)`: number (tolerance, decimal comma or point, fraction,
optional unit), expression (symbolic equivalence through the parser, never `sympify`),
choice (index or letter). Free text is judged by the model (S12): `correct` is None.
"""

import random
import re
from dataclasses import dataclass

import sympy as sp

from . import expr as ex
from .checks import Env, compare, numeric, symbolic
from .report import Problem

# --- Units ---------------------------------------------------------------------------------

_PREFIXES = ("da", "Y", "Z", "E", "P", "T", "G", "M", "k", "h", "d", "c", "m", "µ", "μ", "u",
             "n", "p", "f")  # fmt: skip
_PREFIXABLE = frozenset({
    "m", "g", "s", "L", "l", "mol", "K", "N", "J", "W", "Pa", "V", "A", "Ω", "Hz", "C", "F",
    "T", "Wb", "H", "lx", "cd", "Bq", "Gy", "Sv", "eV", "Wh", "bar", "o", "B", "bit", "cal",
    "t",
})  # fmt: skip
_UNITS = _PREFIXABLE | frozenset({
    "min", "h", "j", "jour", "jours", "an", "ans", "année", "années", "mois", "semaine",
    "semaines", "day", "days", "week", "weeks", "year", "years", "month", "months", "hr", "sec",
    "°", "°C", "°F", "rad", "sr", "tr", "rpm", "ohm", "ha", "a", "atm", "mmHg", "psi", "ft",
    "in", "mi", "yd", "lb", "oz", "gal", "mph", "kn", "kt", "nmi", "%", "‰", "€", "$", "£",
    "dB", "px", "pt", "pts", "point", "points", "octet", "octets", "bits", "kWh", "cv",
    "ch", "HP", "hp", "km/h",
})  # fmt: skip
_POWER = r"(\^-?\d+|[²³⁴]|⁻[¹²³])?"
_SEP = r"\s*[/*·⋅.]\s*|\s+"


def _base_known(base: str) -> bool:
    if base in _UNITS:
        return True
    return any(base.startswith(p) and base[len(p) :] in _PREFIXABLE for p in _PREFIXES)


def unit_known(unit: str) -> bool:
    """A unit built from known units, prefixes, products (· * . space), quotients, powers."""
    unit = unit.strip()
    if not unit:
        return False
    for factor in re.split(_SEP, unit):
        if not factor:
            return False
        m = re.fullmatch(r"(.+?)" + _POWER, factor)
        if m is None or not _base_known(m.group(1)):
            return False
    return True


def normalize_unit(unit: str) -> str:
    u = unit.strip().replace("μ", "µ").replace("²", "^2").replace("³", "^3")
    u = re.sub(r"\s*[*·⋅.]\s*|\s+", "*", u)
    return re.sub(r"\s*/\s*", "/", u)


# --- Validator ---------------------------------------------------------------------------------


def answer_problems(question, step_id: str, header, values) -> list[Problem]:
    """Problems of a question's expected answer (`values`: variables at the question)."""
    a = question.answer
    out: list[str] = []
    suggest = ""
    if a.type == "number":
        if a.unit is not None and not unit_known(a.unit):
            out.append(f"unknown unit {a.unit!r}")
            suggest = "use a standard unit (m, s, km/h, kN·m, €...) or omit `unit` for a count"
        if a.tol is not None:
            if a.value != 0 and a.tol > abs(a.value) / 2:
                out.append(f"tol {a.tol:g} is more than half of the value {a.value:g}")
                suggest = suggest or f"use a tol near {abs(a.value) * 0.01:.3g} (1 %)"
            if a.tol == 0 and not float(a.value).is_integer():
                out.append(f"tol 0 for {a.value:g}: a student cannot type it exactly")
                suggest = suggest or "give a tol, or leave it out (1 % relative)"
        if a.expr is not None:
            tol = a.tol if a.tol is not None else 0.01 * abs(a.value)
            msg, computed = compare(a.expr, a.value, tol, Env(header, values))
            if msg is not None:
                out.append(f"answer {msg} ({a.expr})")
                if computed is not None:
                    suggest = suggest or f"set value to {computed:.6g}"
    elif a.type == "expr":
        try:
            symbolic(a.value)
        except (ex.ExprError, TypeError, ValueError) as err:
            out.append(f"expected expression {a.value!r} cannot be compared: {err}")
    elif a.type == "choice":
        seen: dict[str, int] = {}
        for i, choice in enumerate(question.choices or ()):
            key = " ".join(choice.casefold().split())
            if key in seen:
                out.append(f"choices {seen[key]} and {i} are the same ({choice!r})")
                suggest = "make every choice different"
            seen.setdefault(key, i)
    return [Problem("answer", step_id, "question", (f"ask:{step_id}",), m, suggest) for m in out]


def answers_in(scenario, timeline, scope: int) -> list[Problem]:
    problems = []
    for step in scenario.steps[scope:]:
        if step.question is None:
            continue
        d = timeline.drawn.get(f"ask:{step.id}")
        values = d.values if d is not None else {}
        problems += answer_problems(step.question, step.id, scenario.header, values)
    return problems


# --- Checking a student's answer (S12) ------------------------------------------------------------


@dataclass(frozen=True)
class Verdict:
    correct: bool | None  # None: free text, judged by the model
    reason: str  # "ok", "wrong", "unit", "unreadable", "model"


_LETTERS = "ABCDEF"


def _clean(text: str) -> str:
    t = text.strip().replace("−", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
    t = t.replace("π", "pi").replace("²", "^2").replace("³", "^3")
    t = re.sub(r"(\d)\s(?=\d{3}\b)", r"\1", t)  # 1 000 -> 1000
    return re.sub(r"(\d),(\d)", r"\1.\2", t)  # decimal comma


def read_number(text: str) -> tuple[float, str] | None:
    """(value, unit) of a typed number: "0,5", "1/2 ft", "2.5e-3 m/s"; None if unreadable."""
    t = _clean(text)
    for end in range(len(t), 0, -1):
        head, unit = t[:end].strip(), t[end:].strip()
        if not head or head[-1] in "+-*/^(":
            continue
        try:
            tree = ex.parse(head)
        except ex.ExprError:
            continue
        if ex.names(tree):
            continue
        try:
            return ex.evaluate(head, {}), unit
        except ex.ExprError:
            return None
    return None


_TOKEN = r"\d+(?:\.\d+)?(?:[eE]-?\d+)?|[A-Za-z_][A-Za-z0-9_]*|\S"


def _implicit(text: str, letters: set[str]) -> str:
    """Explicit products: 2x -> 2*x, (x-1)(x+1) -> (x-1)*(x+1), xy -> x*y (known letters)."""
    out: list[str] = []
    prev = None  # kind of the previous token: "value" (number, name, ")") or other
    for tok in re.findall(_TOKEN, text):
        is_name = tok[0].isalpha() or tok[0] == "_"
        if is_name and tok not in ex.FUNCTIONS and tok not in ex.CONSTANTS and tok not in letters:
            if len(tok) > 1 and all(c in letters for c in tok):
                tok = "*".join(tok)
        starts_value = tok[0].isalnum() or tok[0] == "_" or tok == "("
        if prev == "value" and starts_value:
            out.append("*")
        out.append(tok)
        if tok[0].isdigit() or tok == ")":
            prev = "value"
        elif is_name:
            prev = "call" if tok in ex.FUNCTIONS else "value"
        else:
            prev = None
    return "".join(out)


def equivalent(a: sp.Expr, b: sp.Expr) -> bool:
    """Symbolic equivalence (simplify), then 8 random points as a fallback."""
    diff = a - b
    try:
        if sp.simplify(diff) == 0:
            return True
    except (TypeError, ValueError, RecursionError):
        pass
    symbols = sorted(diff.free_symbols, key=str)
    rng = random.Random(0)
    tested = 0
    for _ in range(16):
        point = {s: sp.Rational(rng.randint(3, 40), 7) for s in symbols}
        try:
            x = numeric(a.subs(point), "a")
            y = numeric(b.subs(point), "b")
        except ex.ExprError:
            continue
        if abs(x - y) > 1e-9 * max(1.0, abs(x)):
            return False
        tested += 1
        if tested >= 8:
            break
    return tested > 0


def check_answer(expected, given, choices: list[str] | None = None) -> Verdict:
    """Is the student's answer right? `expected` is a scenario Answer."""
    if expected.type == "text":
        return Verdict(None, "model")
    if expected.type == "choice":
        if isinstance(given, int):
            index = given
        else:
            g = str(given).strip().rstrip(".)").strip()
            if len(g) == 1 and g.upper() in _LETTERS:
                index = _LETTERS.index(g.upper())
            elif g.isdigit():
                index = int(g)
            elif choices:
                keys = [" ".join(c.casefold().split()) for c in choices]
                key = " ".join(g.casefold().split())
                index = keys.index(key) if key in keys else -1
            else:
                return Verdict(False, "unreadable")
        return Verdict(index == expected.index, "ok" if index == expected.index else "wrong")
    if expected.type == "number":
        read = read_number(str(given))
        if read is None:
            return Verdict(False, "unreadable")
        value, unit = read
        if unit and (
            expected.unit is None or normalize_unit(unit) != normalize_unit(expected.unit)
        ):
            return Verdict(False, "unit")
        tol = expected.tol if expected.tol is not None else 0.01 * abs(expected.value)
        ok = abs(value - expected.value) <= tol + 1e-12
        return Verdict(ok, "ok" if ok else "wrong")
    # expression
    want = symbolic(expected.value)
    letters = {str(s) for s in want.free_symbols if len(str(s)) == 1}
    try:
        got = symbolic(_implicit(_clean(str(given)), letters))
    except (ex.ExprError, TypeError, ValueError):
        return Verdict(False, "unreadable")
    ok = equivalent(want, got)
    return Verdict(ok, "ok" if ok else "wrong")
