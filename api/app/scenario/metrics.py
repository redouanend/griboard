"""Text measurement with the real fonts, and a prudent box estimate for LaTeX.

The student picks the board font (Shadows Into Light Two, Kalam, Caveat, Lexend): every
character is measured with the widest of the four (glyph advances read with fontTools), so
a text that fits here fits in any of them. The browser re-checks with the chosen font (S04).
LaTeX is estimated on the safe side (exact MathJax measurement comes in S03b and S04).
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont

FONTS_DIR = Path(__file__).parents[1] / "assets" / "fonts"
FONT_FILES = (
    "ShadowsIntoLightTwo-Regular.ttf",
    "Kalam-Regular.ttf",
    "Caveat-Variable.ttf",
    "Lexend-Variable.ttf",
)

# Font size in virtual pixels for each text size of the format (board: 1600 x 900).
SIZES_PX = {"s": 24, "m": 32, "l": 44, "xl": 60}
LINE_GAP = 0.0  # extra space between wrapped lines, in em (the font line is already tall)
FALLBACK_EM = 0.9  # width of a character missing from every font (browser fallback font)
TEX_MARGIN = 1.1  # LaTeX estimates are widened by 10 %


@dataclass(frozen=True)
class _Fonts:
    widths: dict[int, float]  # code point -> widest advance among the fonts, in em
    line: float  # tallest ascent - descent among the fonts, in em


@lru_cache(maxsize=1)
def _fonts() -> _Fonts:
    widths: dict[int, float] = {}
    line = 0.0
    for name in FONT_FILES:
        font = TTFont(FONTS_DIR / name, lazy=True)
        upem = font["head"].unitsPerEm
        hmtx = font["hmtx"]
        for cp, glyph in font.getBestCmap().items():
            w = hmtx[glyph][0] / upem
            if w > widths.get(cp, 0):
                widths[cp] = w
        hhea = font["hhea"]
        line = max(line, (hhea.ascent - hhea.descent) / upem)
        font.close()
    return _Fonts(widths, line)


def char_em(ch: str) -> float:
    return _fonts().widths.get(ord(ch), FALLBACK_EM)


@lru_cache(maxsize=8192)
def plain_width(text: str, px: float) -> float:
    """Width of plain text (no LaTeX) in virtual pixels, widest of the four fonts."""
    return sum(char_em(c) for c in text) * px


def line_height(px: float) -> float:
    return (_fonts().line + LINE_GAP) * px


# --- LaTeX estimate ---------------------------------------------------------------------------

_TEX_TOKEN = r"\\[A-Za-z]+|\\.|[{}^_]|\s+|."
_SPACES = {",": 0.17, ":": 0.22, ";": 0.28, "!": 0.0, " ": 0.25, "quad": 1.0, "qquad": 2.0}
_REL = {"Rightarrow", "Leftarrow", "rightarrow", "leftarrow", "to", "mapsto", "approx", "leq",
        "geq", "le", "ge", "neq", "ne", "equiv", "sim", "simeq", "propto", "Leftrightarrow",
        "iff", "implies", "in", "subset", "longrightarrow"}  # fmt: skip
_BIN = {"times", "cdot", "pm", "mp", "div", "cup", "cap", "circ", "ast"}
_BIG_OPS = {"int", "sum", "prod", "oint", "iint", "lim"}
_ACCENTS = {"hat", "vec", "bar", "overline", "tilde", "dot", "ddot", "widehat", "underline"}
_STYLE = {"mathrm", "mathbf", "mathit", "mathcal", "mathbb", "boldsymbol", "operatorname",
          "displaystyle", "textstyle", "left", "right", "mathsf"}  # fmt: skip
_DELIM_SCALE = {"big": 1.2, "Big": 1.8, "bigg": 2.4, "Bigg": 3.0}


@dataclass
class _Box:
    w: float = 0.0  # em
    asc: float = 0.75
    desc: float = 0.25

    def add(self, other: "_Box", scale: float = 1.0) -> None:
        self.w += other.w * scale
        self.asc = max(self.asc, other.asc * scale)
        self.desc = max(self.desc, other.desc * scale)


class _Tex:
    def __init__(self, tex: str, display: bool):
        self.tokens = re.findall(_TEX_TOKEN, tex, re.S)
        self.i = 0
        self.display = display

    def next(self) -> str | None:
        while self.i < len(self.tokens) and self.tokens[self.i].isspace():
            self.i += 1
        if self.i >= len(self.tokens):
            return None
        self.i += 1
        return self.tokens[self.i - 1]

    def group(self) -> _Box:
        """One argument: {...} or a single token."""
        tok = self.next()
        if tok is None:
            return _Box(0, 0, 0)
        if tok == "{":
            return self.seq(until="}")
        box = _Box()
        self.atom(tok, box)
        return box

    def raw_group(self) -> str:
        """Text of a {...} argument (for \\text)."""
        tok = self.next()
        if tok != "{":
            return tok or ""
        depth, out = 1, []
        while self.i < len(self.tokens):
            tok = self.tokens[self.i]
            self.i += 1
            depth += (tok == "{") - (tok == "}")
            if depth == 0:
                break
            out.append(tok)
        return "".join(out)

    def seq(self, until: str | None = None) -> _Box:
        box = _Box()
        while True:
            tok = self.next()
            if tok is None or tok == until:
                return box
            self.atom(tok, box)

    def atom(self, tok: str, box: _Box) -> None:
        if tok == "{":
            box.add(self.seq(until="}"))
        elif tok in ("^", "_"):
            sub = self.group()
            box.w += sub.w * 0.71
            if tok == "^":
                box.asc = max(box.asc, 0.45 + (sub.asc + sub.desc) * 0.71)
            else:
                box.desc = max(box.desc, 0.15 + (sub.asc + sub.desc) * 0.71)
        elif tok.startswith("\\"):
            self.command(tok[1:], box)
        elif tok in "+-*":
            box.w += 0.78 + 0.44
        elif tok in "=<>":
            box.w += 0.78 + 0.56
        elif tok in ",;.":
            box.w += 0.3
        elif tok in "()[]|":
            box.w += 0.4
            box.asc, box.desc = max(box.asc, 0.75), max(box.desc, 0.25)
        elif tok == "~":
            box.w += 0.33
        elif tok.isdigit():
            box.w += 0.5
        elif tok.isupper():
            box.w += 0.8
        else:
            box.w += max(0.6, char_em(tok))

    def command(self, name: str, box: _Box) -> None:
        if name in _SPACES:
            box.w += _SPACES[name]
        elif name in ("frac", "dfrac", "tfrac", "binom"):
            small = 1.0 if (self.display and name != "tfrac") or name == "dfrac" else 0.71
            num, den = self.group(), self.group()
            box.w += max(num.w, den.w) * small + 0.24
            box.asc = max(box.asc, 0.35 + (num.asc + num.desc) * small)
            box.desc = max(box.desc, 0.1 + (den.asc + den.desc) * small)
        elif name == "sqrt":
            if self.i < len(self.tokens) and self.tokens[self.i] == "[":
                while self.next() not in ("]", None):
                    pass
                box.w += 0.4
            inner = self.group()
            box.add(_Box(inner.w + 0.9, inner.asc + 0.2, inner.desc + 0.1))
        elif name in ("text", "textrm", "textbf", "textit", "mbox"):
            text = self.raw_group()
            box.w += plain_width(text, 1.0) * 1.0
        elif name in _ACCENTS:
            inner = self.group()
            box.add(_Box(inner.w, inner.asc + 0.3, inner.desc))
        elif name in _STYLE:
            pass  # the following group or token is measured as is
        elif name in _DELIM_SCALE:
            scale = _DELIM_SCALE[name]
            self.next()  # the delimiter itself
            box.w += 0.45
            box.asc = max(box.asc, 0.75 * scale)
            box.desc = max(box.desc, 0.25 * scale + 0.1 * (scale - 1))
        elif name in _REL:
            box.w += 1.0 + 0.56
        elif name in _BIN:
            box.w += 0.78 + 0.44
        elif name in _BIG_OPS:
            box.w += 1.1 if name != "lim" else 1.6
            if self.display:
                box.asc, box.desc = max(box.asc, 1.4), max(box.desc, 0.9)
        elif name in ("ldots", "cdots", "dots"):
            box.w += 1.2
        elif name in ("{", "}", "|", "%", "$", "&", "#", "_"):
            box.w += 0.5
        else:
            box.w += 1.0  # greek letters, symbols, unknown commands


@lru_cache(maxsize=4096)
def tex_box(tex: str, px: float, display: bool = True) -> tuple[float, float]:
    """Prudent (width, height) of a LaTeX formula in virtual pixels."""
    box = _Tex(tex, display).seq()
    w = box.w * TEX_MARGIN * px
    h = max((box.asc + box.desc) * px * 1.1, line_height(px))
    return w, h


# --- Texts with inline LaTeX, wrapping ---------------------------------------------------------

_INLINE = r"(\$[^$]*\$)"


def _segments(word: str) -> list[str]:
    """Plain and $...$ parts of a word."""
    return [p for p in re.split(_INLINE, word) if p]


def _is_tex(part: str) -> bool:
    return len(part) >= 2 and part.startswith("$") and part.endswith("$")


def _token_width(word: str, px: float) -> float:
    return sum(
        tex_box(p[1:-1], px, display=False)[0] if _is_tex(p) else plain_width(p, px)
        for p in _segments(word)
    )


def _token_height(word: str, px: float) -> float:
    tex = [tex_box(p[1:-1], px, display=False)[1] for p in _segments(word) if _is_tex(p)]
    return max([line_height(px), *tex])


def _words(text: str) -> list[str]:
    """Words split at spaces; an inline formula $...$ is never split."""
    words, cur, in_tex = [], [], False
    for ch in text:
        if ch == "$":
            in_tex = not in_tex
        if ch == " " and not in_tex:
            if cur:
                words.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    if cur:
        words.append("".join(cur))
    return words


@dataclass(frozen=True)
class TextBox:
    w: float
    h: float
    lines: int


def measure_text(text: str, px: float, max_w: float | None = None) -> TextBox:
    """Box of a text, wrapped at word boundaries to max_w when given."""
    words = _words(text) or [""]
    space = plain_width(" ", px)
    lines: list[list[str]] = [[]]
    line_w = 0.0
    widest = 0.0
    for word in words:
        ww = _token_width(word, px)
        extra = ww + (space if lines[-1] else 0)
        if max_w is not None and lines[-1] and line_w + extra > max_w:
            widest = max(widest, line_w)
            lines.append([word])
            line_w = ww
        else:
            lines[-1].append(word)
            line_w += extra
    widest = max(widest, line_w)
    h = sum(max([_token_height(w, px) for w in line] or [line_height(px)]) for line in lines)
    return TextBox(widest, h, len(lines))
