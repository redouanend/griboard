"""Expected answers: consistency checks (validator) and `check_answer` (for S12).

Validator (`answer_problems`):
- `number`: known unit (SI and common units, with prefixes, products, quotients and
  powers: "ft/min", "kN·m", "m/s^2", "cm²"); coherent `tol` (not more than half the value;
  0 only for an integer); `expr` (optional) recomputed like a `check`;
- `expr`: valid for the parser and convertible to SymPy;
- `choice`: all choices different (the index is checked by the schema).

`check_answer(expected, given)`: number (tolerance, decimal comma or point, fraction,
optional unit), expression (symbolic equivalence through the parser, never `sympify`),
choice
(index, letter, number or ordinal: `pick_choice`). Free text is judged by the model (S12):
`correct` is None.
"""

import random
import re
import unicodedata
from dataclasses import dataclass

import sympy as sp

from . import expr as ex
from .checks import Env, compare, numeric, symbolic
from .number_words import number_spans
from .report import Problem
from .rounding import asked_places, rounds_to
from .units import unit_known

# --- Units ---------------------------------------------------------------------------------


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
            # Q5 (point 6): the value rounded as the question asks (0,013 at 2 significant
            # figures for 0,01253) is the right one, never refused
            places = asked_places(question.ask, a.value)
            if msg is not None and computed is not None and rounds_to(computed, a.value, places):
                msg = None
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
# S13zg: a letter as the voice writes it (« bé » is B), a number said, an ordinal
_SPOKEN_LETTERS = {
    "a": 0, "ah": 0, "à": 0,
    "b": 1, "bé": 1, "bée": 1, "bê": 1,
    "c": 2, "cé": 2, "sé": 2,
    "d": 3, "dé": 3,
    "e": 4,
    "f": 5, "ef": 5, "effe": 5,
}  # fmt: skip
_NUMBER_WORDS = {"un": 1, "une": 1, "deux": 2, "trois": 3, "quatre": 4, "cinq": 5, "six": 6}
_ORDINALS = {
    "premier": 0, "première": 0, "premiere": 0,
    "deuxième": 1, "deuxieme": 1, "second": 1, "seconde": 1,
    "troisième": 2, "troisieme": 2,
    "quatrième": 3, "quatrieme": 3,
    "cinquième": 4, "cinquieme": 4,
    "sixième": 5, "sixieme": 5,
}  # fmt: skip
_ORDINAL_DIGIT = r"([1-6])(?:er|ere|ère|re|e|eme|ème|nd|nde)"
# words that name a choice by its place (« réponse B », « numéro 2 »)
_PLACE_WORDS = {
    "réponse", "reponse", "choix", "proposition", "option", "numéro", "numero", "lettre",
}  # fmt: skip
# words around the choice that say nothing (« je pense que c'est la B »)
_FILLERS = _PLACE_WORDS | {
    "c'est", "est", "ce", "serait", "la", "le", "l", "je", "j", "pense", "crois", "dis",
    "dirais", "choisis", "prends", "que", "qu", "pour", "moi", "euh", "alors", "ben", "bah",
    "donc", "oui", "bonne", "bon",
}  # fmt: skip


def pick_choice(given: str, choices: list[str] | None) -> int | None:
    """S13zg: the index of the choice a short answer names: its exact text, its letter (« B »,
    « la B », « réponse B », « bé » heard by the voice), its number (« 2 », « numéro 2 »,
    « deux »: the second) or its ordinal (« c'est la deuxième », « la dernière »). None when
    the answer is something else (a sentence: the model). A letter past the last choice is an
    index out of range (a wrong answer); a bare number that is also written in a choice
    (« 2 » among « 2 m », « 4 m ») names no place."""
    count = len(choices) if choices else len(_LETTERS)
    text = " ".join(str(given).casefold().replace("’", "'").split())
    bare = text.strip(' .!?…,;:()"«»')
    if choices:
        keys = [" ".join(c.casefold().replace("’", "'").split()).strip(" .!?…") for c in choices]
        if bare in keys:
            return keys.index(bare)
    words = re.findall(r"c'est|[^\W_]+", bare)
    placed = any(w in _PLACE_WORDS for w in words)
    rest = [w for w in words if w not in _FILLERS]
    if len(rest) != 1:
        return None
    word = rest[0]
    if word in ("dernier", "dernière", "derniere"):
        return count - 1 if choices else None
    if word in _ORDINALS:
        return _ORDINALS[word]
    ordinal = re.fullmatch(_ORDINAL_DIGIT, word)
    if ordinal:
        return int(ordinal.group(1)) - 1
    number = int(word) if word.isdigit() else _NUMBER_WORDS.get(word)
    if number is not None:
        if not 1 <= number <= count:
            return None
        written = {str(number), word}
        if not placed and choices and any(written & set(re.findall(r"[^\W_]+", k)) for k in keys):
            return None
        return number - 1
    return _SPOKEN_LETTERS.get(word)


def _clean(text: str) -> str:
    t = text.strip().replace("−", "-").replace("×", "*").replace("·", "*").replace("÷", "/")
    t = t.replace("π", "pi").replace("²", "^2").replace("³", "^3")
    t = re.sub(r"(\d)\s(?=\d{3}\b)", r"\1", t)  # 1 000 -> 1000
    return re.sub(r"(\d),(\d)", r"\1.\2", t)  # decimal comma


_rx = re.compile  # patterns only (no Python evaluation anywhere)

# --- R38: the maths of a student, written or said, translated for the restricted parser ---------

_W = r"(?<![A-Za-zÀ-ÿ])"  # a word starts here (no letter before)
_E = r"(?![A-Za-zÀ-ÿ])"  # a word ends here
# what may stand before / after a binary operation said in words: an operand
_LEFT = r"(?<=[\w)²³π])"
_RIGHT = r"(?=\s*(?:[\w(√π]|racine))"
_POWER = _rx(
    r"\s*" + _W + r"(?:(?:[àa]\s+la\s+)?puissance|exposant)\s+(?:(moins\s+|-\s*))?"
    r"(\d+(?:[.,]\d+)?|[A-Za-z]\b)",
    re.I,
)
_WORDS: list[tuple[re.Pattern[str], str]] = [
    (_rx(_W + r"(?:la\s+)?racine\s+cubique\s+(?:de\s+|d')?", re.I), "∛"),
    (_rx(_W + r"(?:la\s+)?racine(?:\s+carr[ée]e)?\s+(?:de\s+|d')", re.I), "√"),
    (_rx(_W + r"(?:la\s+)?racine(?:\s+carr[ée]e)?\s*(?=\()", re.I), "√"),
    (_rx(_W + r"(?:multipli[ée]e?s?\s+par|fois)" + _E, re.I), " * "),
    (_rx(_W + r"divis[ée]e?s?\s+par" + _E, re.I), " / "),
    (_rx(_LEFT + r"\s+sur\s+" + _RIGHT, re.I), " / "),
    (_rx(_LEFT + r"\s+plus\s+" + _RIGHT, re.I), " + "),
    (_rx(_LEFT + r"\s+moins\s+" + _RIGHT, re.I), " - "),
    (_rx(r"\s*" + _W + r"au\s+carr[ée]" + _E, re.I), "^2"),
    (_rx(r"\s*" + _W + r"au\s+cube" + _E, re.I), "^3"),
    (_POWER, ""),  # replaced by `_power`
    (_rx(_W + r"pi" + _E, re.I), "pi"),
    (_rx(r"(\d)\s+virgule\s+(\d)", re.I), r"\1,\2"),  # « 11 virgule 18 », said
]
_TIMES_X = _rx(r"(?<=[\d)])\s*[xX]\s*(?=[\d(√∛]|pi\b)")  # 5 x 5, √5 x 5, (2) x 3
_ROOT = _rx(r"([√∛])\s*")


def _power(m: re.Match[str]) -> str:
    exponent = m.group(2).replace(",", ".")
    return f"^(-{exponent})" if m.group(1) else f"^{exponent}"


def _operand_end(t: str, i: int) -> int:
    """End of the operand starting at `i` (after a root sign): a bracket group, a number, a
    name (with its call), or a nested root: never more (√5×5 is √(5)×5)."""
    if i >= len(t):
        return i
    if t[i] in "√∛":
        j = i + 1
        while j < len(t) and t[j] == " ":
            j += 1
        return _operand_end(t, j)
    if t[i] == "(":
        depth = 0
        for j in range(i, len(t)):
            depth += {"(": 1, ")": -1}.get(t[j], 0)
            if depth == 0:
                return j + 1
        return len(t)
    m = re.match(r"\d+(?:[.,]\d+)?|[A-Za-z_][A-Za-z0-9_]*", t[i:])
    if m is None:
        return i
    j = i + m.end()
    if m.group()[0].isalpha() and j < len(t) and t[j] == "(":
        return _operand_end(t, j)  # √sin(x): the call
    return j


def _roots(t: str) -> str:
    """√5 -> sqrt(5), √(x+1) -> sqrt(x+1), ∛8 -> cbrt(8); nested roots too."""
    while True:
        m = _ROOT.search(t)
        if m is None:
            return t
        start, j = m.start(), m.end()
        end = _operand_end(t, j)
        if end == j:
            return t[:start] + "sqrt" + t[j:] if m.group(1) == "√" else t  # « √ » alone
        inner = _roots(t[j:end])
        if inner.startswith("(") and _operand_end(inner, 0) == len(inner):
            inner = inner[1:-1]
        name = "sqrt" if m.group(1) == "√" else "cbrt"
        t = t[:start] + f"{name}({inner})" + t[end:]


# a product the student did not write: 5√5, 2π, 3(x+1), (a)(b), √5√5 (numbers only; letters
# are made explicit by `_implicit` for an expression)
_IMPLICIT_NUM = _rx(r"(?<=[\d)])\s*(?=(?:sqrt|cbrt|pi)(?![A-Za-z0-9_])|\()")
_IMPLICIT_PI = _rx(r"(?<=\bpi)\s*(?=\d|\(|sqrt|cbrt)")


# --- R40: numbers written or said in words, read by the code before `student_math` ---------

_LETTER_WORD = _rx(r"[^\W\d_]+")
_JOINED = _rx(r"[\s\-]*")  # what may stand between the words of one number
# fractions said after a number: « un demi », « trois quarts », « deux tiers »
_DENOMINATORS = {
    "demi": 2,
    "demie": 2,
    "demis": 2,
    "demies": 2,
    "tiers": 3,
    "quart": 4,
    "quarts": 4,
    "cinquieme": 5,
    "cinquiemes": 5,
    "sixieme": 6,
    "sixiemes": 6,
    "septieme": 7,
    "septiemes": 7,
    "huitieme": 8,
    "huitiemes": 8,
    "neuvieme": 9,
    "neuviemes": 9,
    "dixieme": 10,
    "dixiemes": 10,
    "centieme": 100,
    "centiemes": 100,
    "millieme": 1000,
    "milliemes": 1000,
}
# words of an operation next to « un » / « une » (then a number, not an article)
_OP_AFTER = frozenset(
    "plus moins fois sur divise divisee multiplie multipliee au puissance exposant".split()
)
_OP_BEFORE = frozenset("plus moins fois sur par".split())
_ROOT_WORDS = frozenset("racine carree carre cubique".split())
_OP_SIGN = _rx(r"[+\-*/×÷·^=²³√∛(]")


def _plain_word(word: str) -> str:
    t = unicodedata.normalize("NFKD", word.casefold())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def words_to_digits(text: str) -> str:
    """R40: the numbers a student writes or says in words, in digits (« vingt-cinq » -> 25,
    « onze virgule dix-huit » -> 11,18, « trois quarts » -> (3/4), « deux et demi » -> (2+1/2)).
    A word that is not a number is never touched; « un » / « une » stays an article (« un
    triangle ») unless it is the whole answer or stands next to an operation (« un plus deux »,
    « x plus un », « racine de un »). Reading by `number_words` (shared with Q8), never `eval`."""
    text = str(text)
    found = list(_LETTER_WORD.finditer(text))
    if not found:
        return text
    words = [_plain_word(m.group()) for m in found]
    # a gap that is not a space or a hyphen ends a number: a sentinel token stands in it
    tokens: list[str] = []
    where: list[int] = []  # index in `found` of each token (-1: sentinel)
    for k, m in enumerate(found):
        if k and not _JOINED.fullmatch(text[found[k - 1].end() : m.start()]):
            tokens.append("|")
            where.append(-1)
        tokens.append(words[k])
        where.append(k)

    def gap(a: int, b: int) -> str:  # the text between found words a and b (a < b)
        start = found[a].end() if a >= 0 else 0
        end = found[b].start() if b < len(found) else len(text)
        return text[start:end]

    out: list[tuple[int, int, str]] = []  # (char start, char end, replacement)
    for start, end, number in number_spans(tokens):
        first, last = where[start], where[end - 1]
        value = number.replace(",", ".")
        nxt = last + 1
        if nxt < len(found) and _JOINED.fullmatch(gap(last, nxt)) is not None:
            if words[nxt] in _DENOMINATORS:  # « un demi », « trois quarts »
                frac = f"({value}/{_DENOMINATORS[words[nxt]]})"
                out.append((found[first].start(), found[nxt].end(), frac))
                continue
            if (
                words[nxt] == "et"
                and nxt + 1 < len(found)
                and words[nxt + 1] in ("demi", "demie")
                and _JOINED.fullmatch(gap(nxt, nxt + 1)) is not None
            ):
                out.append((found[first].start(), found[nxt + 1].end(), f"({value}+1/2)"))
                continue
        if first == last and words[first] in ("un", "une"):
            before = words[first - 1] if first > 0 else ""
            after = words[nxt] if nxt < len(found) else ""
            alone = len(found) == 1
            op_next = after in _OP_AFTER or _OP_SIGN.search(gap(first, nxt)) is not None
            op_prev = (
                before in _OP_BEFORE
                or (before in ("de", "d") and first > 1 and words[first - 2] in _ROOT_WORDS)
                or _OP_SIGN.search(gap(first - 1, first)) is not None
            )
            if not (alone or op_next or op_prev):
                continue  # an article: « un triangle »
        if first == last and words[first] in ("cent", "cents") and first > 0:
            if words[first - 1] == "pour":
                continue  # « pour cent »
        if first == last and words[first] in ("cent", "cents"):
            # R46 (review V5): « 5 cents » is money, a unit after a number in digits: it was
            # read « 5 100 », then 5100
            if text[: found[first].start()].rstrip()[-1:].isdigit():
                continue
        if words[first] in _THOUSANDS:
            # R47: « 5 mille » is 5000 (it was read 5 with a unit « 1000 »), « 5 mille deux
            # cents » 5200, « 2,5 millions » 2500000: the digits before it multiply it
            unit = _THOUSANDS[words[first]]
            m = _DIGITS_BEFORE.search(text[: found[first].start()])
            if m is not None and value.isdigit() and int(value) >= unit:
                total = float(m.group(1).replace(",", ".")) * unit + (int(value) - unit)
                shown = str(int(total)) if total == int(total) else repr(round(total, 6))
                out.append((m.start(1), found[last].end(), shown))
                continue
        out.append((found[first].start(), found[last].end(), value))
    for start, end, repl in reversed(out):
        text = text[:start] + f" {repl} " + text[end:]
    return text


# R47: a number in digits right before « mille », « million(s) », « milliard(s) »
_THOUSANDS = {
    "mille": 1000,
    "million": 10**6,
    "millions": 10**6,
    "milliard": 10**9,
    "milliards": 10**9,
}
_DIGITS_BEFORE = _rx(r"(?<![\d,.])(?<!\d\s)(\d+(?:[.,]\d+)?)\s*$")  # never « 1 000 mille »


_LEADING_MINUS = _rx(r"(^|[(*/+\-^=]\s*)moins\s+(?=[\d(√∛.]|pi\b)", re.I)


def student_math(text: str, letters: set[str] | frozenset[str] = frozenset()) -> str:
    """R38: the maths of a student as he writes or says them, for the restricted parser (never
    `eval`): « racine (carrée) de 5 », √5, √(x+1) -> sqrt(…); « fois », ×, ·, an `x` between two
    numbers (unless `x` is a letter of the answer) -> *; « divisé par », « sur » -> /; « au
    carré », « au cube », « puissance n », ², ³ -> ^; « pi », π -> pi; 5√5, 2π, 3(x+1) -> explicit
    products; decimal comma. R40: numbers written in words first (`words_to_digits`: « racine
    de cinq fois cinq »), and a leading « moins » (« moins trois ») -> -."""
    t = words_to_digits(str(text))
    t = t.replace("−", "-").replace("×", "*").replace("·", "*").replace("⋅", "*")
    t = t.replace("÷", "/").replace("π", " pi ").replace("²", "^2").replace("³", "^3")
    t = t.replace("√", " √").replace("∛", " ∛")
    for pattern, repl in _WORDS:
        t = pattern.sub(_power if pattern is _POWER else repl, t)
    t = _LEADING_MINUS.sub(r"\1-", t.strip())
    t = re.sub(r"(\d),(\d)", r"\1.\2", t)  # decimal comma (before « x »: « 2,5 x 3 »)
    if "x" not in letters and "X" not in letters:
        t = _TIMES_X.sub("*", t)
    t = _roots(t)
    t = _IMPLICIT_NUM.sub("*", t)
    t = _IMPLICIT_PI.sub("*", t)
    return " ".join(t.split())


def read_number(text: str) -> tuple[float, str] | None:
    """(value, unit) of a typed number: "0,5", "1/2 ft", "2.5e-3 m/s"; None if unreadable.
    R38: the student's maths are translated first (`student_math`: « racine de 5 fois 5 »)."""
    t = _clean(student_math(text))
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


GREEK = {
    "α": "alpha", "β": "beta", "γ": "gamma", "δ": "delta", "ε": "epsilon", "ϵ": "epsilon",
    "ζ": "zeta", "η": "eta", "θ": "theta", "λ": "lambda_", "μ": "mu", "ν": "nu", "ξ": "xi",
    "ρ": "rho", "σ": "sigma", "τ": "tau", "φ": "phi", "ϕ": "phi", "χ": "chi", "ψ": "psi",
    "ω": "omega", "Δ": "Delta", "Σ": "Sigma", "Ω": "Omega", "Φ": "Phi",
}  # fmt: skip
_TEX_GREEK = _rx(
    r"\\(" + "|".join(sorted({v.rstrip("_") for v in GREEK.values()})) + r")(?![A-Za-z])"
)
_IDX = r"[A-Za-z0-9]{1,3}"
_SUB = rf"_(?:\{{\s*({_IDX})\s*\}}|({_IDX}))"
_SUP = rf"\^(?:\{{\s*\(\s*({_IDX})\s*\)\s*\}}|\(\s*({_IDX})\s*\))"


def indexed(text: str) -> str:
    """R4 (night test, point 43): an indexed quantity written in any usual way is one name for
    the restricted parser: `x_j^(i)`, `x_{j}^{(i)}`, `x^(i)_j`, `x(i)j` -> `x_ji`; `θ_j` ->
    `theta_j`; `x_j_i` -> `x_ji` (the expected answer gets the same treatment). A power stays a
    power: `x^2`, `x^(n)` without an index under it."""
    t = text
    for letter, name in GREEK.items():
        t = t.replace(letter, name)
    t = _TEX_GREEK.sub(lambda m: m.group(1), t)
    name = r"([A-Za-z][A-Za-z]*)"
    # x_j^(i) / x_{j}^{(i)}
    t = re.sub(
        name + _SUB + _SUP,
        lambda m: f"{m[1]}_{m[2] or m[3]}{m[4] or m[5]}",
        t,
    )
    # x^(i)_j
    t = re.sub(
        name + _SUP + _SUB,
        lambda m: f"{m[1]}_{m[4] or m[5]}{m[2] or m[3]}",
        t,
    )
    # x(i)j: a letter in brackets then the subscript glued to it (never a function call)
    t = re.sub(
        r"\b([A-Za-z])\(\s*([A-Za-z])\s*\)([A-Za-z0-9])\b",
        lambda m: f"{m[1]}_{m[3]}{m[2]}",
        t,
    )
    # y^(i): a letter in brackets as an exponent is an index (a power is written y^2, y^n)
    t = re.sub(r"\b([A-Za-z]+)\^\(\s*([A-Za-z])\s*\)", r"\1_\2", t)
    t = re.sub(rf"\b([A-Za-z]+)_\{{\s*({_IDX})\s*\}}", r"\1_\2", t)  # x_{j} -> x_j
    # x_j_i -> x_ji (the indices of one name, in the order written)
    return re.sub(
        r"\b([A-Za-z]+)((?:_[A-Za-z0-9]{1,3}){2,})\b",
        lambda m: m[1] + "_" + "".join(m[2].split("_")),
        t,
    )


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
            picked = pick_choice(str(given), choices)
            if picked is None:
                return Verdict(False, "unreadable")
            index = picked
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
    want = symbolic(indexed(expected.value))
    letters = {str(s) for s in want.free_symbols if len(str(s)) == 1}
    try:
        got = symbolic(_implicit(_clean(indexed(student_math(str(given), letters))), letters))
    except (ex.ExprError, TypeError, ValueError):
        return Verdict(False, "unreadable")
    ok = equivalent(want, got)
    return Verdict(ok, "ok" if ok else "wrong")
