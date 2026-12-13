"""P3 (trial of 11/12, 17 h 20): three controls of pedagogy on a step written au fil, by the
code, never by a call.

1. `given`: the right answer of the « À toi » question (its choice, or the word to complete)
   is already written or said earlier in the same step (« f(x) augmente de plus en plus
   vite. », then « … monte-t-elle A. de plus en plus vite ? »): the student must search first.
2. `claim`: a sentence says that a function of the step's figure increases (or decreases)
   while it does not on the whole domain drawn (« f(x) augmente » for x² on [−2 ; 2]). The
   function is read by the restricted parser (SymPy for a polynomial, sampled otherwise),
   never evaluated by Python; a sentence that restricts the domain (« pour x positif »,
   « sur [0 ; 2] ») is checked there, and one whose restriction cannot be read is skipped.
3. `said`: a sentence said that tells what the tutor does not write or draw (« je ne trace
   aucune droite : on regarde seulement la courbe »): an instruction read aloud.

Each problem names its beat: the model is asked that beat again once (targeted repair, like
the other refusals); then, as a last resort, the code cuts the faulty sentence (never the
question) and the step is validated again (`without_faults`).
"""

from __future__ import annotations

import copy
import math
import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from app.scenario import expr as ex
from app.scenario.report import Problem

_rx = re.compile  # patterns only (no Python evaluation anywhere)

# --- words ---------------------------------------------------------------------------------

_STOP = frozenset(
    """le la les l un une des du de d et ou en a au aux est sont etait ce cet cette ces ca
    qui que quoi qu dont on il elle ils elles je tu nous vous se s sa son ses ta ton tes ma
    mon mes leur leurs y ne n pas t quand si pour par sur dans avec sans comme mais donc
    alors aussi tres bien tout tous toute toutes fait faire etre avoir va vont peut quel
    quelle quels quelles combien comment pourquoi est-ce lorsque puis cela ici voila voici
    reponse question choix vrai faux toi moi oui non""".split()
)
_CLAUSE = _rx(r"(?<=[.!?…;:])\s+|\n+")
_SENTENCE = _rx(r"(?<=[.!?…])\s+|\n+")
_LABEL = _rx(r"^\s*(?:[A-Da-d]|[1-4])\s*[.)–-]\s+")


def flat(text: str) -> str:
    """Lower case, no accents, plain apostrophes, math marks out (`$`, braces, `\\`)."""
    text = text.replace("’", "'").replace("−", "-").replace("⩾", ">=").replace("≥", ">=")
    text = text.replace("⩽", "<=").replace("≤", "<=")
    text = re.sub(r"\\(?:geq|ge)\b", ">=", text)
    text = re.sub(r"\\(?:leq|le)\b", "<=", text)
    text = re.sub(r"[${}\\]", " ", text)
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _stem(word: str) -> str:
    if len(word) > 3 and word.endswith("s"):
        word = word[:-1]
    return word[:5]


def keywords(text: str) -> set[str]:
    """The content words of a text (stems of 5 letters), numbers kept."""
    text = re.sub(r"\{\{.*?\}\}", " ", text)  # a value computed by the code
    words = re.findall(r"[a-z0-9]+", flat(text))
    return {_stem(w) for w in words if w not in _STOP and (len(w) >= 3 or w.isdigit())}


def sentences(text: str, clauses: bool = True) -> list[str]:
    """The sentences of a text; `clauses`: cut at « : » and « ; » too."""
    split = _CLAUSE if clauses else _SENTENCE
    return [p.strip() for p in split.split(text.strip()) if p.strip()]


# --- what a beat writes and says -------------------------------------------------------------


@dataclass(frozen=True)
class Piece:
    """A sentence of the step: said in beat `beat`, or written by an element of it."""

    beat: int
    text: str
    where: str  # "say", "text", "item", "line", "annotate"
    el: str = ""  # the element written (or "" for what is said)
    index: int = -1  # the list item or note line, the action of an annotation
    clauses: bool = True  # cut at « : » and « ; » (a whole sentence otherwise)


def _written(el: Any, beat: int, out: list[Piece], maths: bool = False) -> None:
    if not isinstance(el, dict):
        return
    kind, el_id = el.get("type"), str(el.get("id") or "")
    if kind == "math" and maths and isinstance(el.get("tex"), str):  # Q3: the number check
        out.append(Piece(beat, el["tex"], "math", el_id))
    elif kind == "text" and isinstance(el.get("text"), str):
        out += [Piece(beat, s, "text", el_id) for s in sentences(el["text"])]
    elif kind == "list":
        for i, item in enumerate(el.get("items") or []):
            if isinstance(item, str):
                out.append(Piece(beat, item, "item", el_id, i))
    elif kind == "note":
        for i, line in enumerate(el.get("lines") or []):
            if isinstance(line, str):
                out.append(Piece(beat, line, "line", el_id, i))
    for child in el.get("items") or [] if kind in ("figure", "group") else []:
        _written(child, beat, out, maths)


def pieces(
    step: dict,
    said: bool = True,
    written: bool = True,
    clauses: bool = True,
    maths: bool = False,
) -> list[Piece]:
    """The sentences said and written by the beats of a raw step, in order (`maths`: the
    formulas too, a piece each)."""
    out: list[Piece] = []
    for b, beat in enumerate(step.get("beats") or []):
        if not isinstance(beat, dict):
            continue
        if said and isinstance(beat.get("say"), str):
            out += [Piece(b, s, "say", clauses=clauses) for s in sentences(beat["say"], clauses)]
        if not written:
            continue
        for a, act in enumerate(beat.get("do") or []):
            if not isinstance(act, dict):
                continue
            if act.get("do") == "draw":
                _written(act.get("el"), b, out, maths)
            elif act.get("do") == "annotate" and isinstance(act.get("text"), str):
                out.append(Piece(b, act["text"], "annotate", str(act.get("id") or ""), a))
    return out


def _quote(text: str, n: int = 90) -> str:
    text = " ".join(text.split())
    return f"« {text[:n]}{'…' if len(text) > n else ''} »"


# --- 1. the answer given before its question -------------------------------------------------


def _answer_texts(question: dict) -> tuple[str, list[str]] | None:
    """The right answer of a question as words (a choice, the word to complete), and the
    wrong choices; None when the answer is a number or an expression (not compared)."""
    answer = question.get("answer")
    if not isinstance(answer, dict):
        return None
    if answer.get("type") == "choice":
        choices = [c for c in question.get("choices") or [] if isinstance(c, str)]
        i = answer.get("index")
        if not isinstance(i, int) or not 0 <= i < len(choices):
            return None
        plain = [_LABEL.sub("", c) for c in choices]
        return plain[i], [c for j, c in enumerate(plain) if j != i]
    if answer.get("type") == "text":
        criteria = [c for c in answer.get("criteria") or [] if isinstance(c, str)]
        return (criteria[0], []) if len(criteria) == 1 else None
    return None


def gives_answer(sentence: str, right: set[str], wrong: list[set[str]], ask: set[str]) -> bool:
    """A sentence (not a question) that holds every key word of the right answer, none of a
    wrong choice whole, and the idea of the question (key words of `ask` besides the answer:
    one with an answer of 2 key words or more, two with a single key word)."""
    if sentence.rstrip().endswith("?") or not right or all(w.isdigit() for w in right):
        return False  # a number is not compared by its words
    words = keywords(sentence)
    if not right <= words:
        return False
    if any(w and not w <= right and w <= words for w in wrong):
        return False  # the alternatives listed, not the answer given
    shared = (ask - right) & words
    return len(shared) >= (1 if len(right) >= 2 else 2)


def given_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """1: the right answer of the step's question written or said earlier in the step."""
    q = step.get("question")
    if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
        return []
    found = _answer_texts(q)
    if found is None:
        return []
    right = keywords(found[0])
    wrong = [keywords(w) for w in found[1]]
    wrong = [w for w in wrong if w != right]
    ask = keywords(q["ask"])
    out = []
    for p in pieces(step):
        if p.beat < int(skip_first):  # F1+P3: the beats already played (a count)
            continue
        if gives_answer(p.text, right, wrong, ask):
            how = "said" if p.where == "say" else f"written (`{p.el}`)"
            out.append(
                Problem(
                    "given",
                    str(step.get("id") or ""),
                    f"beats[{p.beat}]",
                    (p.el,) if p.el else (),
                    f"answer_given: the answer of the « À toi » question ({_quote(found[0], 60)})"
                    f" is already {how} before it: {_quote(p.text)}. Make the student search"
                    " first: this beat prepares the question without its answer; the answer"
                    " comes in the solution, after the student's try",
                )
            )
    return out


# a question that asks which one is the thing it names (« Lequel est un atome ? »)
_WHICH = _rx(r"\b(?:lequel|laquelle|lesquel(?:le)?s|quel(?:le)?s?)\b")


def choice_problems(step: dict) -> list[Problem]:
    """Q5 (point 4): the right choice of a QCM repeats a content word of the question that no
    wrong choice holds (« Lequel est un atome ? » with « un atome de carbone (C) »): the
    answer is read in the choices themselves."""
    q = step.get("question")
    if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
        return []
    found = _answer_texts(q)
    answer = q.get("answer")
    if found is None or not isinstance(answer, dict) or answer.get("type") != "choice":
        return []
    if not _WHICH.search(flat(q["ask"])):
        return []  # « Que manque-t-il ? » may name what the answer is about
    right = keywords(found[0])
    others = set().union(*(keywords(w) for w in found[1])) if found[1] else set()
    shared = {w for w in (right & keywords(q["ask"])) - others if not w.isdigit()}
    if not shared:
        return []
    return [
        Problem(
            "choice_given",
            str(step.get("id") or ""),
            "question",
            (),
            f"answer_given: the right choice {_quote(found[0], 60)} repeats « "
            f"{', '.join(sorted(shared))} » of the question, which no other choice holds: the"
            " answer is read in the choices; word the choices alike (each with that word, or"
            " none)",
        )
    ]


CHOICE_SHARE = 0.6  # Q6: share of the right choice's key words that a sentence gives it by


def said_choice_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """Q6 (point 6, bench Q5 of 13/12): a sentence said before a question with choices that
    gives the right choice: its value (a number of the choice said or written), or its exact
    approach (most of the words that set it apart from the wrong choices, and of its words:
    « On isole U_R en retirant la tension de la LED » before « on fait quoi ? »). Refused
    once, then signalled (`choice_given`, as Q5)."""
    q = step.get("question")
    if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
        return []
    answer = q.get("answer")
    found = _answer_texts(q)
    if found is None or not isinstance(answer, dict) or answer.get("type") != "choice":
        return []
    right = keywords(found[0])
    wrongs = [keywords(w) for w in found[1]]
    others = set().union(*wrongs) if wrongs else set()
    own = right - others
    numbers = {w for w in own if w.isdigit() and len(w) >= 2}
    words = {w for w in own if not w.isdigit()}
    out = []
    for p in pieces(step):
        if p.beat < int(skip_first) or p.text.rstrip().endswith("?"):
            continue
        said = keywords(p.text)
        why = ""
        if numbers and numbers <= said:
            why = "its value"
        elif (
            words
            and len(right) >= 2
            and len(words & said) >= math.ceil(CHOICE_SHARE * len(words))
            and len(right & said) >= max(2, math.ceil(CHOICE_SHARE * len(right)))
            and not any(w and (w - right) and (w - right) <= said for w in wrongs)
        ):
            why = "its approach"
        if why:
            how = "said" if p.where == "say" else f"written (`{p.el}`)"
            out.append(
                Problem(
                    "choice_given",
                    str(step.get("id") or ""),
                    f"beats[{p.beat}]",
                    (p.el,) if p.el else (),
                    f"answer_given: the right choice {_quote(found[0], 60)} is already {how}"
                    f" before the question ({why}): {_quote(p.text)}. Set the situation and"
                    " the data only; the student picks the approach, the solution gives it",
                )
            )
            break  # one sentence is enough to ask again
    return out


# --- 1 bis. Q3: the value of a number answer given before its question ---------------------

# a number as written on the board or said (« 0,5 », « 0{,}5 », « 18 000 », « 2.5 »)
_NUMBER = r"[-−]?\d+(?:[.,]\d+)?"
_OPS = r"[-+*/^]"
# a calculation with numbers only (two numbers at least): « 0.5 * 2 + 3 », « (12 - 2) / 4 »
_ARITH = _rx(rf"[(\s]*{_NUMBER}[)\s]*(?:{_OPS}[(\s]*{_NUMBER}[)\s]*)+")
# « = 4 », « vaut 4 », « on trouve 4 »: the value stated
_STATED = _rx(
    rf"(?:=|\bvaut\b|\begale?\b|\begal a\b|\bdonne\b|\bon trouve\b|\bon obtient\b|"
    rf"\bsoit\b|\bresultat\s*:?)(?:\s+(?:donc|alors|bien|ici|exactement|environ))?"
    rf"\s*({_NUMBER})"
)
# words of a question that say nothing of what it asks about
_ASKING = frozenset({"vaut", "valeu", "calcu", "trouv", "donne", "obtie", "resul", "egal"})
_FRAC = _rx(r"\\[dt]?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}")


def _plain_numbers(text: str) -> str:
    """A text or a formula with its numbers and operators in the restricted grammar's terms:
    « $u_1 = 0{,}5 \\times 2 + 3$ » → « u_1 = 0.5 * 2 + 3 » (letters kept, never run)."""
    text = text.replace("{,}", ",").replace("\\,", "").replace("\u202f", "").replace("~", " ")
    text = re.sub(r"(?<=\d) (?=\d{3}\b)", "", text)  # « 18 000 »
    for _ in range(3):
        text = _FRAC.sub(r"((\1)/(\2))", text)
    text = re.sub(r"\\(?:times|cdot)|[×·]", "*", text)
    text = re.sub(r"\\div|÷", "/", text)
    text = re.sub(r"\\left|\\right", "", text)
    text = text.replace("−", "-").replace("{", "(").replace("}", ")")
    return re.sub(r"(?<=\d),(?=\d)", ".", text)


def _close(a: float, b: float, tol: float) -> bool:
    return abs(a - b) <= max(tol, 1e-9 * max(1.0, abs(b)))


def _computed(chunk: str) -> float | None:
    """The value of a calculation with numbers only, by the restricted evaluator (never
    Python's), None when it cannot be read."""
    chunk = chunk.strip()
    if chunk.count("(") != chunk.count(")"):
        chunk = chunk.strip("()").strip()
    if not re.search(rf"\d\s*\)?\s*{_OPS}", chunk):
        return None
    try:
        value = ex.evaluate(chunk.replace("^", "^"), {})
    except Exception:  # noqa: BLE001 - not a calculation the parser reads: no claim
        return None
    return value if math.isfinite(value) else None


def _symbols(ask: str) -> set[str]:
    """The symbols a question asks about (« $u_1$ », « $f(-2)$ », « R_{eq} »), flattened."""
    out = set()
    for chunk in re.findall(r"\$([^$]+)\$", ask):
        out.add(_flat_symbol(chunk))
    return {s for s in out if s and not re.fullmatch(r"[\d.,-]+", s)}


def _flat_symbol(text: str) -> str:
    text = _plain_numbers(text)
    return re.sub(r"[\s(){}\\]", "", text).replace("mathrm", "").replace("text", "")


# Q5 (point 4): an operation said between two numbers (« 9 moins 2,1 », « 6,9 divisé par 220 »)
_SAID_OP = _rx(r"(\d)\s+(fois|multiplie par|plus|moins|divise par|sur)\s+(?=[(\s]*-?\d)")
_SAID_SQUARE = _rx(r"(\d)\s+au carre\b")
_OPS_WORDS = {
    "fois": "*",
    "multiplie par": "*",
    "plus": "+",
    "moins": "-",
    "divise par": "/",
    "sur": "/",
}


def spoken_ops(text: str) -> str:
    """A sentence said with its operations between numbers written as symbols (« 9 moins
    2.1 » → « 9 - 2.1 »), for the same reading as the board; '' when it says none."""
    text = _SAID_SQUARE.sub(r"\1^2", text)
    out = _SAID_OP.sub(lambda m: f"{m.group(1)} {_OPS_WORDS[m.group(2)]} ", text)
    return out if out != text or "^2" in out else ""


def value_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """Q3 (DECISIONS 12/12 20 h 30): the value of a `number` answer written or said before its
    question in the step: stated (« $u_1 = 4$ », « u un vaut quatre » with its symbol), or one
    operation away (a calculation with numbers only whose value is the answer: « $u_1 = 0{,}5
    \\times 2 + 3$ » then « Combien vaut $u_1$ ? »: the student only does the last operation).
    A value stated about another symbol (« f(2) = 4 » before « Que vaut f(−2) ? ») is not one."""
    q = step.get("question")
    if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
        return []
    answer = q.get("answer")
    if not isinstance(answer, dict) or answer.get("type") != "number":
        return []
    value = answer.get("value")
    if not isinstance(value, int | float) or isinstance(value, bool):
        return []
    tol = answer.get("tol") if isinstance(answer.get("tol"), int | float) else 0.0
    symbols = _symbols(q["ask"])
    ask_words = keywords(q["ask"])
    out = []
    for p in pieces(step, maths=True):
        if p.beat < int(skip_first) or p.text.rstrip().endswith("?"):
            continue
        plain = _plain_numbers(p.text if p.where == "say" else p.text)
        why = ""
        # Q5 (point 4): the voice too, its operations said in words (« 9 moins 2,1 »)
        arith = plain if p.where != "say" else spoken_ops(flat(plain))
        if arith:
            for m in _ARITH.finditer(arith):
                got = _computed(m.group(0))
                if got is not None and _close(got, float(value), tol):
                    why = "one operation away (a calculation with numbers only)"
                    break
        if not why:
            low = flat(plain) if p.where == "say" else plain
            for m in _STATED.finditer(low):
                try:
                    got = float(m.group(1).replace(",", ".").replace("−", "-"))
                except ValueError:
                    continue
                if not _close(got, float(value), tol):
                    continue
                before = low[: m.start()]
                left = before.split("=")[-1] if "=" in before else before
                tail = _flat_symbol(left)
                named = bool(symbols) and any(sym in tail[-len(sym) - 2 :] for sym in symbols)
                if p.where == "say":
                    shared = {w for w in ask_words & keywords(p.text) if not w.isdigit()}
                    named = named or bool(shared - _ASKING)
                if named:
                    why = "stated"
                if why:
                    break
        if why:
            how = "said" if p.where == "say" else f"written (`{p.el}`)"
            out.append(
                Problem(
                    "given",
                    str(step.get("id") or ""),
                    f"beats[{p.beat}]",
                    (p.el,) if p.el else (),
                    f"answer_given: the value of the « À toi » question ({_fmt(float(value))})"
                    f" is already {how} before it, {why}: {_quote(p.text)}. Give the premises"
                    " (data, rule), never their application to the case asked: the student"
                    " does the step that resists; the value comes in the solution",
                )
            )
    return out


# --- 2. a monotony that the figure contradicts ----------------------------------------------

_NUM = r"(-?\s*\d+(?:[.,]\d+)?)"
_SUBJ = r"(?:f\s*\(\s*x\s*\)|\bf\b|\by\b|la courbe|la fonction(?:\s+f)?|le graphe|la parabole)"
_UP = r"(?:augmente|croit|grandit|monte|est (?:strictement )?croissante)"
_DOWN = r"(?:diminue|decroit|descend|baisse|est (?:strictement )?decroissante)"
_ADV = r"(?:(?:est|reste)\s+)?(?:(?:toujours|bien|donc|aussi|alors|partout)\s+)?"
_CLAIM_UP = _rx(rf"{_SUBJ}\s+{_ADV}{_UP}\b")
_CLAIM_DOWN = _rx(rf"{_SUBJ}\s+{_ADV}{_DOWN}\b")
# « quand x augmente » is the condition, not the claim
_COND = _rx(
    r"\b(?:quand|lorsque|si|a mesure que|au fur et a mesure que)\s+x\s+(?:augmente|grandit|croit)\b"
)
_NEG = _rx(r"\b(?:ne|n'|pas|jamais|ni)\b|\bn'")
_TURN = _rx(r"\b(?:puis|ensuite|d'abord|avant de|apres avoir|jusqu|change|sauf)\b")
# restrictions read: positive, negative, x > a, a < x, on [a ; b], between a and b, from a
_RESTRICT = [
    (_rx(r"\b(?:pour |avec |si |quand |lorsque )?(?:les? )?x (?:strictement )?positifs?\b"), "pos"),
    (_rx(r"\b(?:pour |avec |si |quand |lorsque )?(?:les? )?x (?:strictement )?negatifs?\b"), "neg"),
    (_rx(rf"\b(?:pour |avec |si |quand |lorsque )?x\s*(>=|>)\s*{_NUM}"), "lo"),
    (_rx(rf"\b(?:pour |avec |si |quand |lorsque )?x\s*(<=|<)\s*{_NUM}"), "hi"),
    (
        _rx(rf"\b(?:sur |dans |pour x dans |pour x de )?[\[\]]\s*{_NUM}\s*[;,]\s*{_NUM}\s*[\[\]]"),
        "ab",
    ),
    (_rx(rf"\b(?:pour x |quand x est |x )?(?:compris )?entre {_NUM} et {_NUM}"), "ab"),
    (_rx(rf"\b(?:a droite de|a partir de|apres)\s+(?:x\s*=\s*)?{_NUM}"), "from"),
    (_rx(rf"\b(?:a gauche de|avant|jusqu'a)\s+(?:x\s*=\s*)?{_NUM}"), "to"),
]
# a restriction the code cannot read: the sentence is skipped
_UNREAD = _rx(
    r"\b(?:pour|sur|entre|a partir|a droite|a gauche|apres|avant|jusqu|ici|partie|branche|"
    r"cote|moitie|zone|intervalle|region|debut|fin|morceau|portion|quand|lorsque|si|tant)\b"
    r"|[<>\[\]]"
)


def _number(text: str) -> float:
    return float(text.replace(" ", "").replace(",", "."))


def claim_of(sentence: str) -> tuple[str, float, float] | None:
    """A sentence that says a function increases (`up`) or decreases (`down`), with the
    interval it is said on (±inf: the whole domain drawn); None when there is no such claim,
    or when it cannot be read for sure (negation, change of direction, an unread
    restriction)."""
    text = " " + flat(sentence) + " "
    text = re.sub(r"\s+", " ", text)
    text = _COND.sub(" ", text)
    up, down = _CLAIM_UP.search(text), _CLAIM_DOWN.search(text)
    if bool(up) == bool(down) or _NEG.search(text) or _TURN.search(text):
        return None
    if re.search(rf"{_UP}|{_DOWN}", text[(up or down).end() :]):
        return None  # another direction said after: « … augmente puis diminue »
    lo, hi = -math.inf, math.inf
    rest = text.replace((up or down).group(0), " ")
    for pattern, kind in _RESTRICT:
        for m in list(pattern.finditer(rest)):
            try:
                if kind == "pos":
                    lo = max(lo, 0.0)
                elif kind == "neg":
                    hi = min(hi, 0.0)
                elif kind == "lo":
                    lo = max(lo, _number(m.group(2)))
                elif kind == "hi":
                    hi = min(hi, _number(m.group(2)))
                elif kind == "ab":
                    a, b = sorted((_number(m.group(1)), _number(m.group(2))))
                    lo, hi = max(lo, a), min(hi, b)
                elif kind == "from":
                    lo = max(lo, _number(m.group(1)))
                else:
                    hi = min(hi, _number(m.group(1)))
            except ValueError:
                return None
        rest = pattern.sub(" ", rest)
    if _UNREAD.search(rest):
        return None
    return ("up" if up else "down"), lo, hi


def _curves(step: dict) -> list[dict]:
    """The curves `y = fn(x)` drawn by the step (in a figure or alone)."""
    out: list[dict] = []

    def walk(el: Any) -> None:
        if not isinstance(el, dict):
            return
        if el.get("type") == "curve" and isinstance(el.get("fn"), str):
            out.append(el)
        if el.get("type") in ("figure", "group"):
            for child in el.get("items") or []:
                walk(child)

    for beat in step.get("beats") or []:
        for act in beat.get("do") or [] if isinstance(beat, dict) else []:
            if isinstance(act, dict) and act.get("do") == "draw":
                walk(act.get("el"))
    return out


SAMPLES = 400


def monotone(fn: str, var: str, lo: float, hi: float, way: str) -> bool | None:
    """Whether `fn` increases (`up`) or decreases (`down`) on [lo, hi]; None when the code
    cannot say. A polynomial is decided by SymPy, the rest sampled by the restricted
    evaluator (never Python's eval)."""
    if not (math.isfinite(lo) and math.isfinite(hi)) or hi - lo <= 1e-9:
        return None
    try:
        tree = ex.parse(fn)
        if ex.names(tree) - {var}:
            return None  # a constant or a variable of the lesson: not decided here
    except ex.ExprError:
        return None
    try:
        import sympy as sp

        from app.scenario.checks import symbolic

        f = symbolic(fn)
        x = sp.Symbol(var, real=True)
        if f.is_polynomial(x):
            test = sp.is_increasing if way == "up" else sp.is_decreasing
            found = test(f, sp.Interval(lo, hi), x)
            if found is not None:
                return bool(found)
    except Exception:  # noqa: BLE001 - SymPy cannot say: the samples decide
        pass
    values = []
    for i in range(SAMPLES + 1):
        t = lo + (hi - lo) * i / SAMPLES
        try:
            v = ex._eval(tree, {var: t}, fn)
        except (ex.ExprError, ArithmeticError, ValueError):
            continue
        if math.isfinite(v):
            values.append(v)
    if len(values) < SAMPLES * 0.8:
        return None
    tol = 1e-9 * (max(values) - min(values) + 1.0)
    steps = [b - a for a, b in zip(values, values[1:], strict=False)]
    if way == "up":
        return all(d >= -tol for d in steps)
    return all(d <= tol for d in steps)


def _domain(curve: dict) -> tuple[float, float] | None:
    dom = curve.get("domain")
    if not isinstance(dom, list | tuple) or len(dom) != 2:
        return None
    out = []
    for v in dom:
        if isinstance(v, int | float):
            out.append(float(v))
        elif isinstance(v, str):
            try:
                out.append(ex.evaluate(v, {}))
            except (ex.ExprError, ArithmeticError, ValueError):
                return None
        else:
            return None
    return (out[0], out[1]) if out[0] < out[1] else None


def _fmt(v: float) -> str:
    return f"{v:g}".replace(".", ",").replace("-", "−")


def claim_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """2: a sentence (said or written) that says the function of the step's figure increases
    or decreases where it does not (one curve `fn` drawn by the step; else nothing said)."""
    curves = _curves(step)
    if len({(c.get("fn"), c.get("var") or "x") for c in curves}) != 1:
        return []
    curve = curves[0]
    dom = _domain(curve)
    if dom is None:
        return []
    fn, var = str(curve["fn"]), str(curve.get("var") or "x")
    out = []
    for p in pieces(step):
        if p.beat < int(skip_first):  # F1+P3: the beats already played (a count)
            continue
        claim = claim_of(p.text)
        if claim is None:
            continue
        way, lo, hi = claim
        lo, hi = max(lo, dom[0]), min(hi, dom[1])
        if monotone(fn, var, lo, hi, way) is not False:
            continue
        verb = "increases" if way == "up" else "decreases"
        out.append(
            Problem(
                "claim",
                str(step.get("id") or ""),
                f"beats[{p.beat}]",
                (p.el,) if p.el else (),
                f"false_claim: {_quote(p.text)} says the function {verb}, but y = {fn} does not"
                f" on [{_fmt(lo)} ; {_fmt(hi)}] (the domain drawn or said): say where it holds"
                " (« pour x positif », « sur [0 ; 2] »), every sentence true on what the figure"
                " shows",
            )
        )
    return out


# --- 3. an instruction read aloud -------------------------------------------------------------

_BOARD_VERB = r"(?:trac|dessin|ecri|not|met|ajout|rajout|represent|montr|place|fai)\w*"
_SAID_RULES = [
    # « je ne trace aucune droite », « je n'écris pas la formule », « je ne vais pas dessiner »
    _rx(rf"\bje (?:ne |n')(?:\w+ ){{0,2}}?{_BOARD_VERB}"),
    _rx(r"\bon (?:ne |n')(?:\w+ ){0,2}?(?:trac|dessin|ecri|ajout)\w*"),
    # « aucune droite » with a verb of the board in the same sentence
    _rx(
        r"\baucun(?:e)? (?:droite|trait|fleche|dessin|figure|schema|tangente|segment|ligne|"
        rf"texte|formule|calcul|repere|axe)s?\b.*\b{_BOARD_VERB}"
    ),
    _rx(
        rf"\b{_BOARD_VERB} aucun(?:e)? (?:droite|trait|fleche|dessin|figure|schema|tangente|"
        r"segment|ligne|texte|formule|calcul|repere|axe)s?\b"
    ),
]


def said_rule(sentence: str) -> bool:
    text = re.sub(r"\s+", " ", flat(sentence))
    return any(rule.search(text) for rule in _SAID_RULES)


def said_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """3: a sentence said that tells what the tutor does not write or draw."""
    out = []
    for p in pieces(step, written=False, clauses=False):
        if p.beat < int(skip_first):  # F1+P3: the beats already played (a count)
            continue
        if said_rule(p.text):
            out.append(
                Problem(
                    "said",
                    str(step.get("id") or ""),
                    f"beats[{p.beat}]",
                    (),
                    f"said_instruction: {_quote(p.text)} reads an instruction aloud (what you"
                    " do not draw or write): say only what the student sees and does",
                )
            )
    return out


# --- Q4. the answer one operation away from the numbers written before it ------------------

# a number written on the board (not a subscript « u_1 », an exponent « x^2 », a label « 1) »)
_WRITTEN_NUMBER = _rx(r"(?<![_^\w.,{])(\d+(?:[.,]\d+)?)(?![\w}]|[.,]\d|\s*\))")
ONE_OP_MAX_NUMBERS = 12  # more numbers before the question: not compared (too many pairs)


def _board_numbers(
    step: dict, skip_first: int, before_question: bool = True, said: bool = False
) -> list[float]:
    """The numbers written on the board by the beats of the step (Q5: `said`, and said by
    its voice), in order."""
    out: list[float] = []
    for p in pieces(step, said=said, maths=True):
        if p.beat < skip_first:
            continue
        for m in _WRITTEN_NUMBER.finditer(_plain_numbers(p.text)):
            try:
                value = float(m.group(1).replace(",", "."))
            except ValueError:
                continue
            if value not in out:
                out.append(value)
    return out


def one_operation(
    numbers: list[float], value: float, tol: float
) -> tuple[float, str, float] | None:
    """Two numbers of `numbers` that give `value` in one operation (+, −, ×, ÷), trivial ones
    apart (0 and 1, a result equal to one of them); None if none."""
    usable = [n for n in numbers if n not in (0.0, 1.0)][:ONE_OP_MAX_NUMBERS]
    for i, a in enumerate(usable):
        for b in usable[i + 1 :]:
            for x, y in ((a, b), (b, a)):
                for sign, got in (
                    ("+", x + y),
                    ("−", x - y),
                    ("×", x * y),
                    ("÷", x / y if y else math.inf),
                ):
                    if math.isfinite(got) and got not in (x, y) and _close(got, value, tol):
                        return x, sign, y
    return None


def one_op_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """Q4 (DECISIONS 12/12 22 h, point 2): the value of a `number` answer one operation away
    from two numbers written on the board before the question in the step (« U_G = 9,0 V »,
    « U_LED = 2,1 V », then « Combien vaut U_R ? »): the student only does the last operation.
    Refused once (the beats asked again), then let through and signalled (`one_op`): never cut
    (a datum would go)."""
    q = step.get("question")
    if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
        return []
    answer = q.get("answer")
    if not isinstance(answer, dict) or answer.get("type") != "number":
        return []
    value = answer.get("value")
    if not isinstance(value, int | float) or isinstance(value, bool) or value in (0, 1):
        return []
    tol = answer.get("tol") if isinstance(answer.get("tol"), int | float) else 0.0
    tol = max(float(tol), 1e-9)
    found = one_operation(_board_numbers(step, int(skip_first), said=True), float(value), tol)
    if found is None:
        return []
    a, sign, b = found
    return [
        Problem(
            "one_op",
            str(step.get("id") or ""),
            "",
            (),
            f"answer_given: the value of the « À toi » question ({_fmt(float(value))}) is one"
            f" operation away from numbers already written in the step ({_fmt(a)} {sign}"
            f" {_fmt(b)}): the student must do the step that resists (choose the relation, put"
            " the data in it), not only the last operation; write the data and the rule, never"
            " the relation applied to the case asked",
        )
    ]


def bare_value_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """Q4: the value of a `number` answer written bare on the board before its question (a
    label « 6,9 V » on the schema, a cell): with its unit, or of 3 digits or more."""
    q = step.get("question")
    if not isinstance(q, dict) or not isinstance(q.get("ask"), str):
        return []
    answer = q.get("answer")
    if not isinstance(answer, dict) or answer.get("type") != "number":
        return []
    value = answer.get("value")
    if not isinstance(value, int | float) or isinstance(value, bool):
        return []
    tol = answer.get("tol") if isinstance(answer.get("tol"), int | float) else 0.0
    unit = str(answer.get("unit") or "").strip()
    asked = {m for m in _WRITTEN_NUMBER.findall(_plain_numbers(q["ask"]))}
    out = []
    for p in pieces(step, said=False, maths=True):
        if p.beat < int(skip_first):
            continue
        plain = _plain_numbers(p.text)
        for m in _WRITTEN_NUMBER.finditer(plain):
            text = m.group(1)
            if text in asked:
                continue
            try:
                got = float(text.replace(",", "."))
            except ValueError:
                continue
            if not _close(got, float(value), max(float(tol), 1e-9)):
                continue
            after = plain[m.end() : m.end() + len(unit) + 3]
            digits = len(re.sub(r"\D", "", text))
            if (unit and unit in after) or digits >= 3:
                out.append(
                    Problem(
                        "given",
                        str(step.get("id") or ""),
                        f"beats[{p.beat}]",
                        (p.el,) if p.el else (),
                        f"answer_given: the value of the « À toi » question ({_fmt(float(value))})"
                        f" is already written (`{p.el}`) before it: {_quote(p.text)}. Write it"
                        " only in the solution, after the student's try",
                    )
                )
                break
    return out


# --- Q4. `strike` only on the text of the error written in the same block --------------------


def _drawn_ids(beats: list) -> dict[str, str]:
    out: dict[str, str] = {}

    def walk(el: Any) -> None:
        if isinstance(el, dict) and isinstance(el.get("id"), str):
            out[el["id"]] = str(el.get("type") or "")
            for child in el.get("items") or [] if el.get("type") in ("figure", "group") else []:
                walk(child)

    for b in beats:
        for a in (b.get("do") or []) if isinstance(b, dict) else []:
            if isinstance(a, dict) and a.get("do") == "draw":
                walk(a.get("el"))
    return out


_ERROR_TYPES = ("text", "math", "list", "note")


_GUESS = _rx(r"\?\s*$|pourrait penser|erreur|\bfaux\b|≠|\\neq|piege|on croit|a tort")


def earlier_texts(steps: list[dict]) -> dict[str, str]:
    """The texts written by earlier steps, by element id (what a `strike` may aim at)."""
    out: dict[str, str] = {}
    for st in steps:
        q = st.get("question") if isinstance(st.get("question"), dict) else {}
        for b in [*(st.get("beats") or []), *(q.get("solution") or [])]:
            for a in (b.get("do") or []) if isinstance(b, dict) else []:
                el = a.get("el") if isinstance(a, dict) and a.get("do") == "draw" else None
                if isinstance(el, dict) and el.get("id"):
                    out[str(el["id"])] = str(
                        el.get("text") or el.get("tex") or el.get("items") or ""
                    )
    return out


def strike_problems(
    step: dict, skip_first: bool | int = False, earlier: dict[str, str] | None = None
) -> list[Problem]:
    """Q4 (point 2): a `strike` crosses out only the text of an error written in the same step
    before it (in its beats, or in the solution of its question: the wrong guess written before
    the question is struck in the solution, as in the examples of the base prompt): never a
    sentence of an earlier step (often right), never a curve."""
    out = []
    q = step.get("question")
    own = step.get("beats") or []
    blocks = [("beats", own)]
    if isinstance(q, dict):
        blocks.append(("solution", q.get("solution") or []))
    for name, beats in blocks:
        for b, beat in enumerate(beats):
            if not isinstance(beat, dict) or (name == "beats" and b < int(skip_first)):
                continue
            seen = _drawn_ids((own if name == "solution" else []) + beats[: b + 1])
            for act in beat.get("do") or []:
                if not isinstance(act, dict) or act.get("do") != "strike" or act.get("items"):
                    continue
                bad = [
                    i
                    for i in act.get("ids") or []
                    if seen.get(i) not in _ERROR_TYPES
                    and (i in seen or (earlier is not None and not _GUESS.search(
                        flat(earlier.get(i, "")))))
                ]  # fmt: skip
                if bad:
                    out.append(
                        Problem(
                            "strike",
                            str(step.get("id") or ""),
                            f"{name}[{b}]" if name == "solution" else f"beats[{b}]",
                            tuple(bad),
                            f"strike_right: `strike` on {', '.join(f'`{i}`' for i in bad)}, not"
                            " written in this step: cross out only the text of an error written"
                            " just before in the same step (« On pourrait penser… »), never a"
                            " sentence of an earlier step",
                        )
                    )
    return out


def without_strikes(step: dict, found: list[Problem]) -> dict:
    """The last resort: the faulty `strike` actions left out (a copy)."""
    out = copy.deepcopy(step)
    bad = {i for p in found if p.type == "strike" for i in p.ids}
    q = out.get("question")
    lists = [out.get("beats") or []] + ([q.get("solution") or []] if isinstance(q, dict) else [])
    for beats in lists:
        for beat in beats:
            if not isinstance(beat, dict):
                continue
            kept = []
            for act in beat.get("do") or []:
                if isinstance(act, dict) and act.get("do") == "strike" and not act.get("items"):
                    ids = [i for i in act.get("ids") or [] if i not in bad]
                    if not ids:
                        continue
                    act = act | {"ids": ids}
                kept.append(act)
            beat["do"] = kept
    return out


# --- Q4. two beats that say the same --------------------------------------------------------


def repeat_problems(step: dict, skip_first: bool | int = False) -> list[Problem]:
    """Q4: a beat that says word for word what an earlier beat of the step said (seen after
    a repair of step 1): checked on a repaired answer only, cut by the code (`fil._controls`)."""
    out = []
    said: set[str] = set()
    for b, beat in enumerate(step.get("beats") or []):
        text = beat.get("say") if isinstance(beat, dict) else None
        if not isinstance(text, str) or not text.strip():
            continue
        key = " ".join(re.findall(r"[a-z0-9]+", flat(text)))
        if key in said and b >= int(skip_first):
            for sentence in sentences(text, False):
                out.append(
                    Problem(
                        "repeat",
                        str(step.get("id") or ""),
                        f"beats[{b}]",
                        (),
                        f"repeated_beat: this beat says again what an earlier beat said:"
                        f" {_quote(sentence)}. Each beat says something new",
                    )
                )
        said.add(key)
    return out


def problems(
    step: dict, skip_first: bool | int = False, earlier: dict[str, str] | None = None
) -> list[Problem]:
    """The controls on a raw step (P3, Q3, Q4; `earlier`: the texts of the earlier steps by
    id, for `strike`, unknown when None). `skip_first`: the first beat was already played
    (C4, R11: never written again), its sentences are not checked."""
    found = [
        *given_problems(step, skip_first),
        *value_problems(step, skip_first),
        *choice_problems(step),  # Q5
    ]
    if not found:  # Q6: the right choice said (its value, its approach) before the question
        found += said_choice_problems(step, skip_first)
    seen = {(p.beat, p.ids) for p in found}
    bare = [p for p in bare_value_problems(step, skip_first) if (p.beat, p.ids) not in seen]
    return [
        *found,
        *bare,  # Q4
        *claim_problems(step, skip_first),
        *said_problems(step, skip_first),
        *([] if found or bare else one_op_problems(step, skip_first)),  # one reason enough
        *strike_problems(step, skip_first, earlier),
    ]


# --- the last resort: the faulty sentences cut ------------------------------------------------


def _faulty(step: dict, found: list[Problem]) -> list[Piece]:
    """The pieces at fault (found again from the problems' beats and quotes)."""
    beats = {int(m.group(1)) for p in found if (m := re.match(r"beats\[(\d+)\]", p.beat))}
    out = []
    for piece in [*pieces(step, maths=True), *pieces(step, written=False, clauses=False)]:
        if piece.beat not in beats:
            continue
        if any(_quote(piece.text) in p.msg for p in found) and piece not in out:
            out.append(piece)
    return out


def _cut_say(beats: list, b: int, text: str, clauses: bool) -> bool:
    if not 0 <= b < len(beats):
        return False
    beat = beats[b]
    parts = sentences(beat.get("say") or "", clauses)
    keep = [s for s in parts if s != text]
    if len(keep) == len(parts):
        return False
    if keep:
        beat["say"] = " ".join(keep)
        return True
    # the only sentence of its beat: the beat goes, its actions joined to a neighbour
    if len(beats) < 2:
        return False
    acts = beat.get("do") or []
    del beats[b]
    if acts:
        other = beats[b - 1] if b > 0 else beats[0]
        other.setdefault("do", [])
        if b > 0:
            other["do"] = [*other["do"], *acts]
        else:
            other["do"] = [*acts, *other["do"]]
    return True


def _find_el(step: dict, el_id: str) -> dict | None:
    found: list[dict] = []

    def walk(el: Any) -> None:
        if isinstance(el, dict):
            if el.get("id") == el_id and el.get("type") not in (None, "figure", "group"):
                found.append(el)
            for child in el.get("items") or [] if el.get("type") in ("figure", "group") else []:
                walk(child)

    for beat in step.get("beats") or []:
        for act in beat.get("do") or []:
            if isinstance(act, dict) and act.get("do") == "draw":
                walk(act.get("el"))
    return found[0] if found else None


def cut(step: dict, found: list[Problem]) -> tuple[dict, list[str], set[str]] | None:
    """The raw step without the faulty sentences (a copy), the sentences cut and the elements
    to leave out whole (a text, list or note emptied); None when nothing can be cut."""
    out = copy.deepcopy(step)
    faulty = _faulty(out, found)
    if not faulty:
        return None
    lines: list[str] = []
    whole: set[str] = set()
    # from the last beat to the first: removing a beat never shifts the next ones to cut
    for piece in sorted(faulty, key=lambda p: (p.beat, p.index), reverse=True):
        beats = out.get("beats") or []
        if piece.where == "say":
            if _cut_say(beats, piece.beat, piece.text, piece.clauses):
                lines.append(piece.text)
            continue
        if piece.where == "annotate":
            acts = beats[piece.beat].get("do") or []
            if 0 <= piece.index < len(acts):
                del acts[piece.index]
                lines.append(piece.text)
            continue
        el = _find_el(out, piece.el)
        if el is None:
            continue
        if piece.where == "math":  # Q3: a formula is never cut in half
            whole.add(piece.el)
        elif piece.where == "text":
            keep = [s for s in sentences(el.get("text") or "") if s != piece.text]
            if keep:
                el["text"] = " ".join(keep)
            else:
                whole.add(piece.el)
        else:
            key = "items" if piece.where == "item" else "lines"
            items = list(el.get(key) or [])
            if 0 <= piece.index < len(items):
                del items[piece.index]
            if items or (piece.where == "line" and el.get("sketch")):
                el[key] = items
            else:
                whole.add(piece.el)
        lines.append(piece.text)
    if not lines:
        return None
    return out, lines, whole


# --- Q6 (point 4): the same text written twice under two ids -----------------------------------

DUPLICATE_MIN = 4  # characters of a normalised text below which two texts are never compared
_TARGETS = ("id", "target", "el")


def _norm_text(el: dict) -> str:
    text = el.get("tex") if el.get("type") == "math" else el.get("text")
    if not isinstance(text, str):
        return ""
    text = flat(text.replace("**", " ").replace("{,}", ","))
    text = re.sub(r"\\[,;! ]|[\s  ~]+", " ", text)
    return " ".join(text.split()).strip(" .;:!")


def _top_draws(step: dict, solution: bool = True) -> list[tuple[dict, dict, list]]:
    """(element, its beat, the beat's actions) of each element drawn at the top of a step."""
    beats = list(step.get("beats") or [])
    q = step.get("question")
    if solution and isinstance(q, dict):
        beats += q.get("solution") or []
    out = []
    for beat in beats:
        acts = beat.get("do") if isinstance(beat, dict) else None
        for act in acts or []:
            el = act.get("el") if isinstance(act, dict) and act.get("do") == "draw" else None
            if not isinstance(el, dict) or el.get("type") not in ("text", "math"):
                continue
            # a text of a column only: never a label of a figure, a cell, an engine's part
            if el.get("id") and not any(el.get(k) for k in ("in", "of", "at", "near")):
                out.append((el, beat, acts))
    return out


def _aims(act: dict, el_id: str) -> bool:
    if act.get("do") == "draw":
        return False
    if any(str(act.get(k) or "").split(".")[0] == el_id for k in _TARGETS):
        return True
    return el_id in [str(i).split(".")[0] for i in act.get("ids") or []]


def _redirect(node: Any, old: str, new: str) -> Any:
    if isinstance(node, dict):
        return {k: _redirect(v, old, new) for k, v in node.items()}
    if isinstance(node, list):
        return [_redirect(v, old, new) for v in node]
    if node == old:
        return new
    if isinstance(node, str) and node.startswith(old + "."):
        return new + node[len(old) :]
    return node


def without_duplicates(step: dict, earlier: list[dict]) -> tuple[dict, list[str]]:
    """Q6 (point 4): a text (or formula) of the step whose normalised text is already on the
    board under another id (earlier steps, or earlier in this step) is left out by the code
    with its gestures; what was placed by it is placed by the first one. Never a refusal."""
    seen: dict[str, str] = {}
    for st in earlier:
        for el, _, _ in _top_draws(st, solution=False):
            key = _norm_text(el)
            if len(key) >= DUPLICATE_MIN:
                seen.setdefault(key, str(el["id"]))
    out = copy.deepcopy(step)
    lines: list[str] = []
    gone: dict[str, str] = {}
    every = list(out.get("beats") or [])
    if isinstance(out.get("question"), dict):
        every += out["question"].get("solution") or []
    boxed = {
        str(a.get("id") or "").split(".")[0]
        for beat in every
        if isinstance(beat, dict)
        for a in beat.get("do") or []
        if isinstance(a, dict) and a.get("do") == "box"
    }
    for el, _, _acts in _top_draws(out):
        key = _norm_text(el)
        if len(key) < DUPLICATE_MIN or el["id"] in boxed:  # a result boxed: kept (Q4)
            continue
        first = seen.get(key)
        if first is None:
            seen[key] = str(el["id"])
            continue
        if first == el["id"]:
            continue
        gone[str(el["id"])] = first
    if not gone:
        return step, []
    beats = list(out.get("beats") or [])
    q = out.get("question")
    if isinstance(q, dict):
        beats += q.get("solution") or []
    for old, new in gone.items():
        for beat in beats:
            if not isinstance(beat, dict):
                continue
            beat["do"] = [
                a
                for a in beat.get("do") or []
                if not (
                    isinstance(a, dict)
                    and (
                        (
                            a.get("do") == "draw"
                            and isinstance(a.get("el"), dict)
                            and a["el"].get("id") == old
                        )
                        or _aims(a, old)
                    )
                )
            ]
        lines.append(f"texte en double retiré : `{old}` (déjà écrit sous `{new}`)")
    for old, new in gone.items():
        out = _redirect(out, old, new)
    return out, lines
