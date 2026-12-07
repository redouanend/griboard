"""Text to say and word timings of a lesson beat (S11c). Pure functions, no I/O.

- `spoken_text(say)`: the `say` of a beat as the voice should read it: Markdown marks left
  out, common symbols and units read in French (π, ≈, ×, %, m³/min…). What it cannot read is
  left as written (it never invents a reading). S13z2: minus signs are always said
  (« −3x » -> « moins 3x », « a - b » -> « a moins b ») and subscripts are spelled the
  French way (« U_p » -> « u pé », never the English « up »).
- `align_words(say, timings)`: the word timings of the voice (words of the spoken text) put
  back on the words of the `say` as written (the subtitle shows the `say`). None when the
  alignment fails (the player then estimates the timings over the audio duration).
"""

import re
import unicodedata
from dataclasses import dataclass

from app.providers.tts import WordTiming

_rx = re.compile  # regular expressions only (no Python evaluation anywhere)

# --- spoken text --------------------------------------------------------------------------

_MARKDOWN = [
    (_rx(r"\[([^\]]+)\]\([^)]*\)"), r"\1"),  # [text](url) -> text
    (_rx(r"\*\*|__|`"), ""),  # bold, code
    (_rx(r"(?<![\w*])\*(?=\S)([^*]+?)(?<=\S)\*(?![\w*])"), r"\1"),  # *italic*
    (_rx(r"^#{1,6}\s+", re.M), ""),  # headings
    (_rx(r"\$([^$]*)\$"), r"\1"),  # $formula$ -> formula
]

# unit after a number: (singular, plural); longest first
_UNITS: list[tuple[str, str, str]] = [
    ("m³/min", "mètre cube par minute", "mètres cubes par minute"),
    ("m³/s", "mètre cube par seconde", "mètres cubes par seconde"),
    ("m³/h", "mètre cube par heure", "mètres cubes par heure"),
    ("L/min", "litre par minute", "litres par minute"),
    ("km/h", "kilomètre par heure", "kilomètres par heure"),
    ("m/s²", "mètre par seconde carrée", "mètres par seconde carrée"),
    ("m/s", "mètre par seconde", "mètres par seconde"),
    ("m/min", "mètre par minute", "mètres par minute"),
    ("cm³", "centimètre cube", "centimètres cubes"),
    ("cm²", "centimètre carré", "centimètres carrés"),
    ("m³", "mètre cube", "mètres cubes"),
    ("m²", "mètre carré", "mètres carrés"),
    ("km", "kilomètre", "kilomètres"),
    ("cm", "centimètre", "centimètres"),
    ("mm", "millimètre", "millimètres"),
    ("kg", "kilogramme", "kilogrammes"),
    ("mL", "millilitre", "millilitres"),
    ("kN", "kilonewton", "kilonewtons"),
    ("kW", "kilowatt", "kilowatts"),
    ("kJ", "kilojoule", "kilojoules"),
    ("Hz", "hertz", "hertz"),
    ("°C", "degré Celsius", "degrés Celsius"),
    ("min", "minute", "minutes"),
    ("°", "degré", "degrés"),
    ("Ω", "ohm", "ohms"),
    ("€", "euro", "euros"),
    ("m", "mètre", "mètres"),
    ("g", "gramme", "grammes"),
    ("L", "litre", "litres"),
    ("s", "seconde", "secondes"),
    ("h", "heure", "heures"),
    ("N", "newton", "newtons"),
    ("V", "volt", "volts"),
    ("W", "watt", "watts"),
    ("J", "joule", "joules"),
]
_NUMBER = r"(?<![\w.,])(\d+(?:[.,]\d+)?)"
_UNIT_RE = _rx(
    _NUMBER + r"\s?(" + "|".join(re.escape(u) for u, _, _ in _UNITS) + r")(?![\wÀ-ÿ²³/])"
)
_UNIT_NAMES = {u: (one, many) for u, one, many in _UNITS}

# symbols read anywhere (with spaces around: the voice reads words)
_SYMBOLS = [
    ("≈", "environ"),
    ("≃", "environ"),
    ("×", "fois"),
    ("÷", "divisé par"),
    ("≤", "inférieur ou égal à"),
    ("≥", "supérieur ou égal à"),
    ("≠", "différent de"),
    ("±", "plus ou moins"),
    ("π", "pi"),
    ("Δ", "delta"),
    ("√", "racine de"),
    ("∞", "l'infini"),
    ("%", "pour cent"),
]
_POWERS = [("²", "au carré"), ("³", "au cube")]


# --- formulas: minus signs and subscripts (S13z2) ---------------------------------------

# French names of the letters, spelled so that the voice reads them the French way
LETTER_NAMES = {
    "a": "a", "b": "bé", "c": "cé", "d": "dé", "e": "e", "f": "effe", "g": "gé",
    "h": "hache", "i": "i", "j": "ji", "k": "ka", "l": "elle", "m": "emme", "n": "enne",
    "o": "o", "p": "pé", "q": "ku", "r": "erre", "s": "esse", "t": "té", "u": "u", "v": "vé",
    "w": "double vé", "x": "ix", "y": "i grec", "z": "zède",
}  # fmt: skip
_SUBSCRIPT_CHARS = str.maketrans("₀₁₂₃₄₅₆₇₈₉ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼ₊₋", "0123456789aeoxhklmnpstij+-")
_SUBSCRIPT_RUN = _rx(r"(?<![A-Za-zÀ-ÿ])([A-Za-z])([₀-₉ₐₑₒₓₕₖₗₘₙₚₛₜᵢⱼ₊₋]+)")
# a single-letter base and its subscript: U_p, U_{n+1}, x_0, R_A (CH_4 is left alone)
_SUBSCRIPT = _rx(r"(?<![A-Za-zÀ-ÿ\\])([A-Za-z])_(?:\{([^{}]{1,24})\}|([A-Za-z0-9]))")
_LONE_LETTER = _rx(r"(?<![A-Za-zÀ-ÿ'’])([A-Za-z])(?![A-Za-zÀ-ÿ'’])")
_MINUS_SIGN = "−"  # U+2212, the minus sign of formulas


def _letter(char: str) -> str:
    return LETTER_NAMES.get(char.lower(), char)


def _subscript(base: str, sub: str) -> str:
    sub = sub.strip()
    if re.fullmatch(r"[A-Za-z]|\d+", sub):
        return f" {_letter(base)} {_letter(sub) if sub.isalpha() else sub} "
    inner = minus_spoken(sub).replace("+", " plus ")
    inner = _LONE_LETTER.sub(lambda m: _letter(m[1]), inner)
    return f" {_letter(base)} indice {inner} "


def subscripts_spoken(text: str) -> str:
    """« U_p » -> « u pé », « U_{n+1} » -> « u indice enne plus 1 », « k₁ » -> « ka 1 »."""
    text = _SUBSCRIPT_RUN.sub(lambda m: f"{m[1]}_{{{m[2].translate(_SUBSCRIPT_CHARS)}}}", text)
    return _SUBSCRIPT.sub(lambda m: _subscript(m[1], m[2] or m[3]), text)


def minus_spoken(text: str, *, formula: bool = False) -> str:
    """Every minus sign of a formula said « moins ». In a formula (`formula`: inside $…$)
    every « - » is a minus; in plain text only those that cannot be a hyphen: « − », « a - b »,
    « -3x » after a space or a bracket, « x-3 », « 2x-y » (never « peut-être », « a-t-il »)."""
    text = text.replace(_MINUS_SIGN, " moins ")
    if formula:
        return text.replace("-", " moins ")
    text = re.sub(r"(?<=\S)\s+-\s+(?=\S)", " moins ", text)  # a - b
    text = re.sub(r"(^|[\s(\[=+×*/:;,])-(?=[\d(]|[A-Za-z](?![A-Za-zÀ-ÿ'’-]))", r"\1moins ", text)
    # x-3, 2x-y, (a+b)-c: a minus between two operands written without spaces
    operand = r"(?:(?<![A-Za-zÀ-ÿ])[A-Za-z]|\d|\))"
    return re.sub(rf"({operand})-(?=\d|[A-Za-z](?![A-Za-zÀ-ÿ'’-]))", r"\1 moins ", text)


def _formula(match: re.Match) -> str:
    return minus_spoken(match.group(1), formula=True)


def _unit(match: re.Match) -> str:
    number, unit = match.group(1), match.group(2)
    one, many = _UNIT_NAMES[unit]
    try:
        value = abs(float(number.replace(",", ".")))
    except ValueError:  # pragma: no cover - the pattern only takes numbers
        value = 2.0
    return f"{number} {one if value < 2 else many}"


def spoken_text(say: str) -> str:
    """The text the voice reads for `say` (see the module docstring)."""
    text = unicodedata.normalize("NFC", say)
    text = re.sub(r"^\s*[-*]\s+", "", text, flags=re.M)  # a Markdown list bullet, not a minus
    text = re.sub(r"\$([^$]*)\$", lambda m: f"${_formula(m)}$", text)  # S13z2
    text = subscripts_spoken(minus_spoken(text))
    for pattern, repl in _MARKDOWN:
        text = pattern.sub(repl, text)
    text = _UNIT_RE.sub(_unit, text)
    for sym, word in _SYMBOLS:
        text = text.replace(sym, f" {word} ")
    for sym, word in _POWERS:
        text = re.sub(rf"(?<=[\w)]){sym}", f" {word}", text)
    text = re.sub(r"(?<=\S)\s\*\s(?=\S)", " fois ", text)  # a * b
    text = re.sub(r"\s+([,.;:!?…)])", r"\1", text)  # no space added before punctuation
    text = re.sub(r"\s+", " ", text).strip()
    return text if re.search(r"\w", text) else ""  # S13o: "…" (a silent beat): nothing to read


def normalized(text: str) -> str:
    """The text as cached: spaces collapsed, Unicode composed."""
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", text)).strip()


# --- word timings ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Timed:
    word: str
    start: float
    end: float

    def as_dict(self) -> dict:
        return {"word": self.word, "start": round(self.start, 3), "end": round(self.end, 3)}


def _key(word: str) -> str:
    base = unicodedata.normalize("NFKD", word.lower().replace("**", ""))
    return "".join(c for c in base if c.isalnum())


# a match must be found among the next few spoken words (a symbol read in words adds some)
_WINDOW = 8
MIN_MATCHED = 0.6  # below this share of words matched, the alignment is refused


def align_words(say: str, timings: list[WordTiming]) -> list[Timed] | None:
    """Timings of the words of `say` (split on spaces, as the subtitle does) from the voice's
    timings of the spoken text. Words of `say` the voice read otherwise (a symbol, a unit) take
    the time between their matched neighbours. None when too few words match."""
    words = say.split()
    if not words or not timings:
        return None
    spoken = [(_key(t.word), t) for t in timings]
    found: list[WordTiming | None] = []
    j = 0
    for w in words:
        key = _key(w)
        hit = None
        if key:
            for k in range(j, min(j + _WINDOW, len(spoken))):
                if spoken[k][0] == key:
                    hit = k
                    break
        if hit is None:
            found.append(None)
        else:
            found.append(spoken[hit][1])
            j = hit + 1
    keyed = [i for i, w in enumerate(words) if _key(w)]
    matched = sum(1 for i in keyed if found[i] is not None)
    if not keyed or matched / len(keyed) < MIN_MATCHED:
        return None
    end_all = max(t.end_s for t in timings)
    out: list[Timed] = []
    i = 0
    while i < len(words):
        hit = found[i]
        if hit is not None:
            out.append(Timed(words[i], hit.start_s, hit.end_s))
            i += 1
            continue
        # a run of unmatched words: shared between the previous end and the next start
        k = i
        while k < len(words) and found[k] is None:
            k += 1
        lo = out[-1].end if out else 0.0
        nxt = found[k] if k < len(words) else None
        hi = nxt.start_s if nxt is not None else end_all
        hi = max(hi, lo)
        n = k - i
        for m in range(n):
            a = lo + (hi - lo) * m / n
            b = lo + (hi - lo) * (m + 1) / n
            out.append(Timed(words[i + m], a, b))
        i = k
    return out
