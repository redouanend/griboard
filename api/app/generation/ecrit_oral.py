"""Q8 (DECISIONS 14/12 3 h 45, choice of 3 h 50): what is written follows what is said.

Two rules, in one beat (a `say` and its `do`):
- **written, announced**: each text, formula or label the beat writes on the board is said by
  its sentence, in meaning, not word for word (« r égale h sur deux » for $r = \\frac{h}{2}$,
  « le rayon vaut la moitié de la hauteur » too);
- **said, shown**: a sentence that gives a result (« le volume vaut pi sur douze h cube »,
  « environ trente-deux centimètres par minute ») shows it on the board in the same beat, or
  in the next one at the latest (or it is already there).

Refused once (the faulty beats asked again with a precise message: which beat, what is
written, what to say), then signalled only (`fil.py`, like `vars_unused`). The comparison is a
reading of the raw JSON: the meaningful words, the numbers (said in words or written in digits,
compared by their significant digits: « trente-deux centimètres » is « 0,32 m »), the letters
of a formula (or the usual name of the quantity: « la hauteur » for `h`) and its operations
(« au carré », « racine », « pi »). Never Python's evaluation.

Also: the number of a section title (« 5. Conclusion » at the 7th step of the plan) is the
number of the step in the programme of the board (`numbered`).
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.scenario.report import Problem

_rx = re.compile  # patterns only

# a beat is announced when its sentence shares this share of what it writes (at least one
# meaningful token); measured on the archived lessons and the hand-made examples (ETAT, Q8)
SHARE_MIN = 0.1
TOKENS_MIN = 2  # a written item with fewer meaningful tokens is never compared (« t₁ », « A »)
RESULT_WINDOW = 1  # a result said is shown in the same beat or in the next one

_STOP = frozenset(
    """le la les l un une des de du d au aux en et ou sur sous pour par avec sans dans ce cet
    cette ces ca cela ici on il elle ils elles nous vous tu te t je j me m se s y est sont etre
    a ai as avons ont qui que qu quoi dont plus moins tres bien tout toute tous toutes ne
    n ni si mais donc car puis alors comme aussi meme fait faire peut voir voici voila chaque
    entre vers chez leur leurs son sa ses mon ma mes ton ta tes notre votre lui eux non oui
    the of and to is are in on for with it this that be an or as by at from""".split()
)

# the usual names of a letter of a formula (stems of 5 letters, as `_stem`)
LETTER_NAMES: dict[str, tuple[str, ...]] = {
    "v": ("vites", "volum", "tensi"),
    "h": ("haute",),
    "r": ("rayon", "resis", "raiso"),
    "t": ("temps", "insta", "durée", "duree", "tempe", "perio"),
    "d": ("dista", "diame"),
    "x": ("posit", "absci", "incon"),
    "y": ("ordon", "sorti"),
    "m": ("masse",),
    "f": ("force", "frequ", "fonct"),
    "p": ("puiss", "poids", "press", "proba", "pente"),
    "e": ("energ", "champ"),
    "u": ("tensi", "suite", "terme"),
    "i": ("inten", "coura"),
    "k": ("raide", "const"),
    "g": ("pesan", "gravi"),
    "a": ("accel", "aire"),
    "n": ("nombr", "quant"),
    "s": ("aire", "surfa", "somme"),
    "q": ("charg", "debit", "chale"),
    "l": ("longu", "perte"),
    "c": ("capac", "celer", "conce"),
    "w": ("trava", "energ", "poids"),
    "omega": ("pulsa", "vites"),
    "theta": ("angle",),
    "alpha": ("angle",),
    "lambda": ("longu", "onde"),
    "rho": ("masse", "densi"),
    "sigma": ("ecart",),
    "mu": ("moyen",),
    "delta": ("varia", "ecart", "diffe"),
    "eta": ("learn", "taux", "pas"),
}
# a few words of a sentence that name what the board writes with another word (stems)
_GROUPS = (
    ("chanc", "proba"),
    ("lent", "rampe"),
    ("reten", "garde", "memoi"),
    ("seuil", "nivea"),
    ("large", "longu"),
)
SYNONYMS = {w: set(g) - {w} for g in _GROUPS for w in g}
# a sentence that names a formula, a list, a method announces the one written in its beat
# (« c'est l'équation bilan », « Retenons la méthode », « en remplaçant par son expression »)
FORMULA_WORDS = frozenset(
    "formu equat relat expre loi defin regle theor propr calcu ecrit egal egale reagi react".split()
)
# a sentence that reads a text (a verse, an example, a quotation) announces it
READ_WORDS = frozenset("relis lisons lire exemp citat vers".split())
LIST_WORDS = frozenset(
    "metho etape geste reten resum point regle liste ordre recet cause conse avant incon".split()
)
# operations: written (LaTeX) → token; said (stems) → the same token
_TEX_OPS = {
    "pi": "pi",
    "sqrt": "racine",
    "int": "integ",
    "sum": "somme",
    "lim": "limit",
    "sin": "sin",
    "cos": "cos",
    "tan": "tan",
    "ln": "ln",
    "log": "ln",
    "exp": "exp",
    "infty": "infin",
    "infin": "infin",
    "to": "tend",
    "rightarrow": "tend",
    "rightleftharpoons": "equil",
    "longrightarrow": "tend",
    "partial": "prime",
    "det": "deter",
    "cdot": "fois",
    "times": "fois",
}


def _ops(text: str) -> set[str]:
    """The sum and the product a formula writes with a sign (« + », « · », « × »)."""
    out = set()
    if "+" in text:
        out.add("op:somme")
    if re.search(r"[·×]|\\cdot|\\times", text):
        out.add("op:fois")
    return out


_SAID_OPS = {
    "pi": "pi",
    "carre": "carre",
    "carres": "carre",
    "cube": "cube",
    "cubes": "cube",
    "racin": "racine",
    "integ": "integ",
    "somme": "somme",
    "limit": "limit",
    "sinus": "sin",
    "sin": "sin",
    "cosin": "cos",
    "cos": "cos",
    "tange": "tan",
    "logar": "ln",
    "ln": "ln",
    "expon": "exp",
    "exp": "exp",
    "infin": "infin",
    "tend": "tend",
    "tendr": "tend",
    "prime": "prime",
    "deriv": "prime",
    "equil": "equil",
    "gradi": "prime",
    "combi": "somme",
    "ajout": "somme",
    "addit": "somme",
    "fois": "fois",
    "produ": "fois",
    "multi": "fois",
}
_GREEK = (
    "alpha beta gamma delta epsilon theta lambda mu nu rho sigma tau phi omega psi chi eta "
    "zeta kappa xi"
).split()

# --- numbers said in words ------------------------------------------------------------------

_UNITS = {
    "zero": 0,
    "un": 1,
    "une": 1,
    "deux": 2,
    "trois": 3,
    "quatre": 4,
    "cinq": 5,
    "six": 6,
    "sept": 7,
    "huit": 8,
    "neuf": 9,
    "dix": 10,
    "onze": 11,
    "douze": 12,
    "treize": 13,
    "quatorze": 14,
    "quinze": 15,
    "seize": 16,
    "vingt": 20,
    "vingts": 20,
    "trente": 30,
    "quarante": 40,
    "cinquante": 50,
    "soixante": 60,
}
_SCALES = {"cent": 100, "cents": 100, "mille": 1000, "million": 10**6, "millions": 10**6}
# fractions and multiples said as words: the number they bring
_FRACTIONS = {
    "moitie": ("2", "5"),
    "demi": ("2", "5"),
    "demie": ("2", "5"),
    "double": ("2",),
    "tiers": ("3", "33"),
    "triple": ("3",),
    "quart": ("4", "25"),
    "quarts": ("4", "25"),
    "cinquieme": ("5", "2"),
    "cinquiemes": ("5", "2"),
    "dixieme": ("1",),
    "dixiemes": ("1",),
    "centieme": ("1",),
    "centiemes": ("1",),
}


def _plain(text: str) -> str:
    text = str(text).replace("ℓ", "l").replace("’", "'")
    t = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _stem(word: str) -> str:
    return word[:5] if len(word) > 5 and not word.isdigit() else word


def digits(value: str) -> str:
    """The significant digits of a number (« 0,32 », « 32 », « 3 200 » → « 32 »): a value said
    in another unit (« trente-deux centimètres » for « 0,32 m ») is the same."""
    only = re.sub(r"\D", "", str(value)).lstrip("0").rstrip("0")
    return only or "0"


def _said_numbers(tokens: list[str]) -> tuple[list[str], set[int]]:
    """The numbers said in words (« trente-deux », « quatre-vingt-douze », « zéro virgule
    vingt-cinq ») as digit strings, and the indexes of the tokens they used."""
    out: list[str] = []
    used: set[int] = set()
    i = 0
    while i < len(tokens):
        if tokens[i] not in _UNITS and tokens[i] not in _SCALES:
            i += 1
            continue
        start, total, current = i, 0, 0
        while i < len(tokens):
            w = tokens[i]
            if w in _UNITS:
                value = _UNITS[w]
                if w in ("vingt", "vingts") and current % 100 == 4:  # quatre-vingt(s)
                    current = current - 4 + 80
                elif current % 100 == 60 and 10 <= value < 20:  # soixante-dix…
                    current += value
                elif current % 100 == 80 and value < 20:  # quatre-vingt-douze
                    current += value
                else:
                    current += value
            elif w in _SCALES:
                scale = _SCALES[w]
                if scale == 100:
                    current = max(current, 1) * 100
                else:
                    total += max(current, 1) * scale
                    current = 0
            elif w == "et" and i + 1 < len(tokens) and tokens[i + 1] in _UNITS:
                pass  # « vingt et un »
            else:
                break
            i += 1
        number = str(total + current)
        if i + 1 < len(tokens) and tokens[i] == "virgule" and tokens[i + 1] in _UNITS:
            # « zéro virgule vingt-cinq »: the decimals as said
            j, dec, part = i + 1, "", 0
            while j < len(tokens) and tokens[j] in _UNITS:
                part += _UNITS[tokens[j]]
                j += 1
            dec = str(part)
            number = f"{number},{dec}"
            i = j
        out.append(number)
        used.update(range(start, i))
    return out, used


# --- the tokens of what is said and of what is written -----------------------------------------

_WORD = _rx(r"[a-z0-9]+(?:'[a-z0-9]+)?")
_ELIDED = _rx(r"^(?:l|d|j|m|n|s|t|c|qu|jusqu|lorsqu|puisqu)'")


def said_tokens(text: str) -> set[str]:
    """The meaningful tokens of a sentence: word stems, numbers (`n:` significant digits),
    letters (`x:` a letter said alone: « r égale h sur deux ») and operations (`op:`)."""
    plain = _plain(str(text).replace("**", " "))
    plain = re.sub(
        r"\$[^$]*\$", lambda m: " " + " ".join(tex_reading_tokens(m.group(0))) + " ", plain
    )
    raw = [_ELIDED.sub("", w) for w in _WORD.findall(plain.replace("-", " "))]
    numbers, used = _said_numbers(raw)
    out = {f"n:{digits(n)}" for n in numbers}
    for k, w in enumerate(raw):
        if k in used and w not in ("un", "une"):
            continue
        if w.isdigit():
            out.add(f"n:{digits(w)}")
        elif w in _FRACTIONS:
            out.update(f"n:{n}" for n in _FRACTIONS[w])
        elif _stem(w) in _SAID_OPS:
            out.add(f"op:{_SAID_OPS[_stem(w)]}")
            if w in ("carre", "carres"):
                out.add("n:2")
            elif w in ("cube", "cubes"):
                out.add("n:3")
        elif w in _GREEK:
            out.add(f"x:{w}")
        elif len(w) == 1 and w not in ("a", "y", "o"):
            out.add(f"x:{w}")
        elif len(w) == 2 and w[0] == "d" and w[1] in "abcfghklmnpqrstvwxyz":  # « dh sur dt »
            out.add(f"x:{w[1]}")
        if len(w) > 2 and w not in _STOP and not w.isdigit() or _CHEM.fullmatch(w):
            out.add(_stem(w))
    out |= {w for t in list(out) for w in SYNONYMS.get(t, ())}
    return out


_TEX_TEXT = _rx(r"\\(?:text|mathrm|textbf|mathbf|operatorname)\s*\{([^{}]*)\}")
_TEX_CMD = _rx(r"\\([a-zA-Z]+)")
_TEX_NUM = _rx(r"\d+(?:\s*\{?[,.]\}?\s*\d+)?")
_TEX_POWER = _rx(r"\^\s*\{?\s*(\d+)\s*\}?")


def tex_tokens(tex: str) -> set[str]:
    """The meaningful tokens of a formula: numbers, letters, operations (`\\frac` and `=` aside:
    they hold no meaning of their own), the words of its `\\text{…}`."""
    out: set[str] = set()
    tex = str(tex)
    for m in _TEX_POWER.finditer(tex):
        if m.group(1) == "2":
            out.add("op:carre")
        elif m.group(1) == "3":
            out.add("op:cube")
    for m in _TEX_TEXT.finditer(tex):
        for w in _WORD.findall(_plain(m.group(1))):
            if len(w) > 2 and w not in _STOP:
                out.add(_stem(w))
    rest = _TEX_TEXT.sub(" ", tex)
    out |= _ops(rest)
    for m in _TEX_CMD.finditer(rest):
        cmd = m.group(1).lower()
        if cmd in _TEX_OPS:
            out.add(f"op:{_TEX_OPS[cmd]}")
        elif cmd in _GREEK:
            out.add(f"x:{cmd}")
    rest = _TEX_CMD.sub(" ", rest)
    if "'" in rest:
        out.add("op:prime")
    for m in _TEX_NUM.finditer(rest):
        out.add(f"n:{digits(m.group(0))}")
    rest = _TEX_NUM.sub(" ", _TEX_POWER.sub(" ", rest))
    for w in re.findall(r"[A-Za-z]+", rest):
        if len(w) == 1:
            out.add(f"x:{w.lower()}")
        elif len(w) <= 3:  # `dh`, `dt`, `moy`: letters side by side
            out.update(f"x:{c.lower()}" for c in w if c.lower() != "d" or len(w) == 1)
        else:
            out.add(_stem(_plain(w)))
    return out


def tex_reading_tokens(tex: str) -> list[str]:
    """A formula in a sentence (« $h$ ») read as words, for `said_tokens`."""
    return [t.split(":", 1)[1] for t in tex_tokens(tex.strip("$"))]


_MATH = _rx(r"\$\$?([^$]*)\$?\$|\{\{([^}]*)\}\}")
_DECIMAL = _rx(r"\d+(?:[,.]\d+|\s\d{3}(?!\d))+")
_INDEXED = _rx(r"[a-z]\d{1,2}")
_CHEM = _rx(r"(?:[a-z]{1,2}\d)+[a-z]?\d?")  # « o2 », « h2o », « co2 » (from O₂, CO₂)


def text_tokens(text: str) -> set[str]:
    """The meaningful tokens of a text of the board, its `$…$` formulas and live values read as
    formulas (`{{hh:2}}` is the number 2)."""
    out: set[str] = set()
    text = str(text).replace("**", " ")
    for m in _MATH.finditer(text):
        if m.group(1) is not None:
            out |= tex_tokens(m.group(1))
        elif m.group(2):
            value = m.group(2).split(":")[-1]
            if re.fullmatch(r"[\d.,\s]+", value):
                out.add(f"n:{digits(value)}")
    plain = _plain(_MATH.sub(" ", text))
    for m in _DECIMAL.finditer(plain):  # « 0,32 », « 1 592 » in a plain text
        out.add(f"n:{digits(m.group(0))}")
    plain = _DECIMAL.sub(" ", plain)
    out |= _ops(plain)
    for w in _WORD.findall(plain.replace("-", " ")):
        w = _ELIDED.sub("", w)
        if w.isdigit():
            out.add(f"n:{digits(w)}")
        elif _INDEXED.fullmatch(w):  # « R1 »: the letter R, its index 1
            out |= {f"x:{w[0]}", f"n:{digits(w[1:])}"}
        elif len(w) > 2 and w not in _STOP or _CHEM.fullmatch(w):
            out.add(_stem(w))
    for m in re.finditer(r"(?<![a-z0-9])([a-z])(?![a-z0-9'])", plain):  # a letter alone: « h »
        if m.group(1) not in ("a", "y", "o", "l", "d", "s", "t", "n", "m", "c", "j"):
            out.add(f"x:{m.group(1)}")
    return out


def shared(written: set[str], said: set[str]) -> set[str]:
    """The tokens of `written` that the sentence says: the same token, or for a letter of a
    formula, the usual name of its quantity (« la hauteur » for `h`)."""
    out = written & said
    words = [t for t in said if ":" not in t]
    numbers = [t[2:] for t in said if t.startswith("n:")]
    for token in written - said:
        if token.startswith("x:"):
            names = LETTER_NAMES.get(token[2:], ())
            if any(n in said for n in names):
                out.add(token)
        elif token.startswith("n:"):
            if any(same_number(token[2:], n) for n in numbers):
                out.add(token)
        elif ":" not in token and len(token) >= 3:
            # « sim » written, « similarité » said; « min » and « minute »
            if any(w.startswith(token) or token.startswith(w) for w in words if len(w) >= 3):
                out.add(token)
    return out


def same_number(written: str, said: str) -> bool:
    """Two significant digit strings, the written one rounded as said (« 27,8 » written,
    « vingt-huit » said)."""
    if written == said:
        return True
    if not (written.isdigit() and said.isdigit()) or len(said) >= len(written):
        return False
    cut = len(written) - len(said)
    return (int(written) + 5 * 10 ** (cut - 1)) // 10**cut == int(said)


def announced(written: set[str], said: set[str]) -> bool:
    if len(written) < TOKENS_MIN:
        return True
    hits = shared(written, said)
    return bool(hits) and len(hits) >= SHARE_MIN * len(written)


# --- what a beat writes ------------------------------------------------------------------------


def _heading(el: dict) -> bool:
    text = str(el.get("text") or "").strip()
    whole_bold = text.startswith("**") and text.endswith("**") and text.count("**") == 2
    return bool(el.get("bold")) or el.get("size") in ("l", "xl") or whole_bold


def written(el: Any, labels: bool = False) -> list[tuple[str, str, set[str]]]:
    """What an element writes, as (id, what is written, tokens): a text, a formula, a list,
    the boxes of a flow; headings aside. A label of a drawing (`in`, `at`, `points_to`) names
    what is drawn (« $R_A$ », « 15 billes », « sol : z = 0 »): it is never asked to be said
    (`labels`: counted as shown on the board, for a result said)."""
    if not isinstance(el, dict):
        return []
    eid = str(el.get("id") or "")
    kind = el.get("type")
    out: list[tuple[str, str, set[str]]] = []
    text = str(el.get("text") or "")
    # placed by hand (`at`: next to a drawing, in a zone of a scene), in a figure, pointing
    label = isinstance(el.get("in"), str) or el.get("at") is not None or bool(el.get("points_to"))
    if label and not labels:
        return []
    if "{{" in text and not labels:  # a live value of the scene (« h = {{h:1}} ft »)
        return []
    if kind in ("text", "note"):
        # a text that opens what follows (« … : ») is announced by it
        if text and not _heading(el) and (labels or not text.rstrip().endswith(":")):
            out.append((eid, text, text_tokens(text)))
        lines = [str(x) for x in el.get("lines") or [] if isinstance(x, str)]
        if kind == "note" and any(lines):  # a note: its lines as a whole, like a list
            tokens = set().union(*(text_tokens(t) for t in lines))
            out.append((eid, "• " + " ; ".join(lines), tokens))
    elif kind == "math":
        tex = str(el.get("tex") or el.get("text") or "")
        if tex:
            out.append((eid, f"${tex}$", tex_tokens(tex)))
    elif kind == "list":  # one list, announced as a whole (« Trois causes. », « À retenir : »)
        items = [
            str(i.get("text", "") if isinstance(i, dict) else i) for i in el.get("items") or []
        ]
        if any(items):
            tokens = set().union(*(text_tokens(t) for t in items))
            out.append((eid, "• " + " ; ".join(items), tokens))
    elif kind == "flow":  # its boxes as a whole, like a list
        boxes = [str(b.get("text") or "") for b in el.get("boxes") or [] if isinstance(b, dict)]
        if any(boxes):
            tokens = set().union(*(text_tokens(t) for t in boxes))
            out.append((eid, "• " + " ; ".join(boxes), tokens))
    elif kind == "figure":
        for child in el.get("items") or []:
            out += written(child, labels)
    elif labels:  # any other drawing: the numbers and words it shows (a tick, a value)
        for key in ("label", "title", "xlabel", "ylabel"):
            if isinstance(el.get(key), str):
                out.append((eid, el[key], text_tokens(el[key])))
    return out


def _drawn(beat: dict, labels: bool = False) -> list[tuple[str, str, set[str]]]:
    out: list[tuple[str, str, set[str]]] = []
    for act in beat.get("do") or []:
        if isinstance(act, dict) and act.get("do") == "draw":
            out += written(act.get("el"), labels)
    return out


# « J'écris le résultat. », « je note la formule » (the code's echoes too): the sentence says
# that it writes, and what
_WRITES = _rx(r"(?:\bj'|\bje (?:l'|le |la |les )?)(?:ecris|note|recopie|reecris|ajoute|resume)\b")


def _dump(step: Any) -> dict:
    if isinstance(step, dict):
        return step
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def unannounced(beat: dict, before: dict | None = None) -> list[tuple[str, str]]:
    """The items a beat writes that its sentence does not say: (id, what is written). A result
    said by the beat `before` may be written in this one (« in the next one at the latest »)."""
    say = str(beat.get("say") or "")
    if not say.strip() or _WRITES.search(_plain(say)):
        return []
    said = said_tokens(say)
    if before is not None:
        for clause, _ in results(str(before.get("say") or "")):
            said |= said_tokens(clause)
    lists = ":" in say or any(t.startswith("n:") for t in said) or bool(said & LIST_WORDS)
    formulas = bool(said & FORMULA_WORDS)
    reads = bool(said & READ_WORDS)
    out = []
    for eid, what, tokens in _drawn(beat):
        if announced(tokens, said):
            continue
        if lists and (what.startswith("• ") or re.match(r"\s*\d+\s*[.)]\s", what)):
            continue  # a list, a line of a numbered list: announced as a whole
        if formulas and (what.startswith("$") or re.search(r"[=~≈]", what)):
            continue
        if reads and not what.startswith("$"):
            continue
        if lists and re.match(r"[^:$]{2,40}\s:\s", what.replace("**", "")):
            continue  # « Trop haut : insuline… » announced by « deux hormones » or a « : »
        out.append((eid, what))
    return out


# --- a result said is shown ---------------------------------------------------------------------

_RESULT = _rx(
    r"\b(?:vaut|valent|vaudra|egale|egal a|est egal a|sont egaux a|on trouve|on obtient|"
    r"environ|ca donne|cela donne|soit|est de|vaut donc|monte de|descend de)\b"
)
_CLAUSE_END = _rx(r"[.;:!?]|\bmais\b|\bcar\b|\bpuis\b")
# Q11: the ways of bringing a typical error the prompt now gives (`questions.ERROR_WAYS`)
_TYPICAL = _rx(
    r"pourrait (?:penser|croire)|\bpiege\b|beaucoup d'eleves|beaucoup ecrivent|"
    r"si on oublie|qu'est-ce qui cloche|erreur (?:classique|frequente)"
)


def results(say: str) -> list[tuple[str, set[str]]]:
    """The results a sentence gives: (the words after « vaut », « on trouve », « environ »…,
    their numbers). A question (« ? ») and a typical error (« on pourrait penser ») aside."""
    out: list[tuple[str, set[str]]] = []
    plain = _plain(say)
    for sentence in re.split(r"(?<=[.!?])\s+", plain):
        if sentence.rstrip().endswith("?") or _TYPICAL.search(sentence):
            continue
        for m in _RESULT.finditer(sentence):
            tail = sentence[m.end() :]
            end = _CLAUSE_END.search(tail)
            clause = tail[: end.start()] if end else tail
            numbers = {t for t in said_tokens(clause) if t.startswith("n:")}
            words = clause.split()
            # a value said right after the verb (a few words at most)
            if numbers and len(words) <= 12:
                out.append((clause.strip(), numbers))
    return out


_POINTS = frozenset({"point", "highlight", "circle", "underline", "mark", "box", "pulse"})


def unshown(beats: list[dict], before: set[str] | None = None) -> list[tuple[int, str]]:
    """The beats (index, what is said) that give a result the board never shows: not in this
    beat, nor the next one, nor before (`before`: the numbers already on the board)."""
    board = set(before or ())
    out: list[tuple[int, str]] = []
    numbers = [_numbers(b) for b in beats]
    for i, beat in enumerate(beats):
        board |= numbers[i]
        window = set(board)
        for k in range(i + 1, min(len(beats), i + 1 + RESULT_WINDOW)):
            window |= numbers[k]
        if any(isinstance(a, dict) and a.get("do") in _POINTS for a in beat.get("do") or []):
            continue  # the beat points at what it says on the board (a value, a point)
        for clause, said in results(str(beat.get("say") or "")):
            values = said - {"n:1"}  # « un » is an article as often as a number
            shown = any(same_number(w[2:], v[2:]) for v in values for w in window)
            if values and not shown:
                out.append((i, clause))
                break
    return out


def _numbers(beat: dict) -> set[str]:
    """The numbers a beat shows on the board: texts, formulas, labels, values of a drawing."""
    out = {t for _, _, ts in _drawn(beat, labels=True) for t in ts if t.startswith("n:")}
    for act in beat.get("do") or []:  # a number in any field of a drawing (a tick, a point)
        if isinstance(act, dict) and act.get("do") == "draw":
            out |= {f"n:{digits(v)}" for v in _values(act.get("el"))}
    return out


def _values(node: Any) -> list[str]:
    if isinstance(node, dict):
        return [v for key, val in node.items() if key not in _GEOMETRY for v in _values(val)]
    if isinstance(node, list):
        return [v for val in node for v in _values(val)]
    if isinstance(node, (int, float)) and not isinstance(node, bool):
        return [str(node)]
    return []


# the fields of a drawing that place it (never a value said to the student)
_GEOMETRY = frozenset(
    "x y x1 y1 x2 y2 cx cy r rx ry w h width size dur at in id color dash".split()
)


def board_numbers(steps: list[Any]) -> set[str]:
    """The numbers written on the board by earlier steps."""
    out: set[str] = set()
    for step in steps:
        for beat in _dump(step).get("beats") or []:
            if isinstance(beat, dict):
                out |= _numbers(beat)
    return out


# --- the control --------------------------------------------------------------------------------


def _mini(step_id: str) -> bool:
    return re.fullmatch(r"q\d+t?", str(step_id)) is not None


def reading(what: str) -> str:
    """A way to say a formula aloud (« r égale h sur 2 »), for the message: a hint only."""
    text = what.strip()
    if not text.startswith("$"):
        return ""
    tex = text.strip("$")
    for _ in range(4):
        tex = re.sub(r"\\d?frac\s*\{([^{}]*)\}\s*\{([^{}]*)\}", r"(\1) sur (\2)", tex)
    tex = re.sub(r"\(([A-Za-z0-9\\]+)\)", r" \1 ", tex)
    tex = re.sub(r"\^\s*\{?2\}?", " au carré", tex)
    tex = re.sub(r"\^\s*\{?3\}?", " au cube", tex)
    tex = re.sub(r"\^\s*\{?([^{}\s]+)\}?", r" puissance \1", tex)
    tex = re.sub(r"\\sqrt\s*\{([^{}]*)\}", r"racine de \1", tex)
    tex = re.sub(r"\\(?:text|mathrm)\s*\{([^{}]*)\}", r" \1", tex)
    words = {
        "=": " égale ",
        r"\approx": " environ ",
        r"\cdot": " fois ",
        r"\times": " fois ",
        r"\pi": " pi ",
        "{,}": ",",
        r"\left": "",
        r"\right": "",
        r"\,": " ",
        r"\ ": " ",
    }
    for k, v in words.items():
        tex = tex.replace(k, v)
    tex = re.sub(r"\\([a-zA-Z]+)", r"\1", tex)
    tex = re.sub(r"[{}_]", " ", tex)
    return " ".join(tex.split())[:120]


def _short(what: str) -> str:
    return what if len(what) <= 90 else what[:87] + "…"


def beat_problems(
    step: Any, played: int = 0, before: list[Any] | None = None, complete: bool = True
) -> list[tuple]:
    """(beat index, messages) for each beat at fault, the beats already played aside. A result
    said by the last beat played is asked to the beat after it (« in the next one at the
    latest »). `complete` False (F1: the step still comes beat by beat): a result said by the
    last beat may still be shown by the next one, not asked yet."""
    raw = _dump(step)
    beats = [b if isinstance(b, dict) else {} for b in raw.get("beats") or []]
    found: dict[int, list[str]] = {}
    for i, beat in enumerate(beats):
        for eid, what in unannounced(beat, beats[i - 1] if i else None):
            hint = reading(what)
            say = f" (par exemple « {hint} »)" if hint else ""
            found.setdefault(i, []).append(
                f"writes « {_short(what)} » (`{eid}`) but its sentence does not say it: say"
                f" it in the sentence of this beat, in its meaning, not word for word{say};"
                " or write it in the beat whose sentence says it"
            )
    for i, clause in unshown(beats, board_numbers(before or [])):
        if not complete and i == len(beats) - 1:
            continue
        if i < played <= i + 1 < len(beats):  # said and played: shown by the next beat
            found.setdefault(i + 1, []).append(
                f"comes after beats[{i}] that says the result « {_short(clause)} » without"
                " showing it: write it on the board in this beat (formula or value with its"
                " unit)"
            )
            continue
        found.setdefault(i, []).append(
            f"says the result « {_short(clause)} » but the board never shows it: write it"
            " (formula or value with its unit) in this beat, or in the next one at the latest"
        )
    return [(i, msgs) for i, msgs in sorted(found.items()) if i >= played]


def problems(
    step: Any, played: int = 0, before: list[Any] | None = None, complete: bool = True
) -> list[Problem]:
    """The beats asked again: what is written and not said, a result said and not shown."""
    sid = str(_dump(step).get("id"))
    if _mini(sid):
        return []
    return [
        Problem("said", sid, f"beats[{i}]", (), f"ecrit_oral: beats[{i}] " + " ; ".join(msgs))
        for i, msgs in beat_problems(step, played, before, complete)
    ]


def warning(step: Any, played: int = 0, before: list[Any] | None = None) -> str:
    """The signal left once the repair is spent: the beats still at fault."""
    found = [i for i, _ in beat_problems(step, played, before)]
    if not found:
        return ""
    return f"ecrit_oral: step `{_dump(step).get('id')}` writes off its speech in beat(s) {found}"


# --- 2. the number of a section title ------------------------------------------------------------

_NUMBER = _rx(r"^\s*(\d+)\s*\.\s+")


def numbered(step: Any, number: int) -> Any:
    """A section title « N. … » of the step carries `number`, the rank of the step in the
    programme of the board (« 5. Conclusion » at the 7th step → « 7. Conclusion »); a number of
    the statement (« 1) … ») and a title without number are left as they are; a 2nd numbered
    section of the same step loses its number (one step, one number)."""
    beats = []
    changed = False
    first = True
    for beat in step.beats:
        acts = []
        for act in beat.do:
            title = getattr(act, "title", None)
            if getattr(act, "do", "") == "section" and isinstance(title, str):
                m = _NUMBER.match(title)
                if m:
                    rest = title[m.end() :]
                    new = f"{number}. {rest}"[:80] if first else rest
                    first = False
                    if new != title:
                        act = act.model_copy(update={"title": new})
                        changed = True
            acts.append(act)
        beats.append(beat.model_copy(update={"do": acts}))
    return step.model_copy(update={"beats": beats}) if changed else step
