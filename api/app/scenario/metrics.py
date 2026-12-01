"""Text measurement with the real fonts, and a prudent box estimate for LaTeX.

The student picks the board font (Shadows Into Light Two, Kalam, Caveat, Lexend): every
character is measured with the widest of the four (glyph advances read with fontTools), so
a text that fits here fits in any of them (digits also with the digit fonts that replace an
ambiguous "1"). The browser re-checks with the chosen font (S04).
LaTeX boxes come from tex.py (a TeX-like estimate calibrated against MathJax, never smaller).
"""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from fontTools.ttLib import TTFont

from .tex import tex_extent
from .units import unit_known

FONTS_DIR = Path(__file__).parents[1] / "assets" / "fonts"
FONT_FILES = (
    "ShadowsIntoLightTwo-Regular.ttf",
    "Kalam-Regular.ttf",
    "Caveat-Variable.ttf",
    "Lexend-Variable.ttf",
)
# Digits drawn with another handwriting font where the board font's "1" looks like "l"
# (web/src/lib/board/fonts.css: same family, unicode-range limited to 0-9, size-adjust).
# (file, scale): Handlee for Shadows Into Light Two at 90 %, Patrick Hand for Kalam.
DIGITS = range(0x30, 0x3A)
DIGIT_FONT_FILES = (
    ("Handlee-Regular.ttf", 0.9),
    ("PatrickHand-Digits.ttf", 1.0),
)

# Font size in virtual pixels for each text size of the format (board: 1600 x 900).
SIZES_PX = {"s": 24, "m": 32, "l": 44, "xl": 60}
# S08n: the blocks of the notebook's zones (not the texts inside figures) are written ~10 %
# larger: the notebook is read from further away than a figure's labels.
CAHIER_SIZES_PX = {"s": 26, "m": 35, "l": 48, "xl": 66}
LINE_GAP = 0.0  # extra space between wrapped lines, in em (the font line is already tall)
FALLBACK_EM = 0.9  # width of a character missing from every font (browser fallback font)


# Bold (S08g): a variable font with a weight axis is measured at 700 (Caveat, Lexend); a font
# without bold is drawn with a simulated bold, measured 4 % wider (the player stretches it to
# that width: web/src/lib/board/fonts.ts, BOLD_FAKE).
BOLD_WEIGHT = 700
BOLD_FAKE = 1.04


@dataclass(frozen=True)
class _Fonts:
    widths: dict[int, float]  # code point -> widest advance among the fonts, in em
    line: float  # tallest ascent - descent among the fonts, in em


def _bold_face(font: TTFont) -> tuple[TTFont, float]:
    """The bold instance of a font and the factor its advances get (1 for a real bold)."""
    axes = {a.axisTag: a for a in font["fvar"].axes} if "fvar" in font else {}
    if "wght" not in axes:
        return font, BOLD_FAKE
    from fontTools.varLib.instancer import instantiateVariableFont

    weight = min(BOLD_WEIGHT, axes["wght"].maxValue)
    return instantiateVariableFont(font, {"wght": weight}, updateFontNames=False), 1.0


# S08n: the student's font (key = file name before "-", as the player names it). The blocks of
# the notebook's columns never overlap (the code lays them out), so they are wrapped with it;
# everything that may overlap (inside figures) and formula widths stay measured with the widest.
FONT_KEYS = {name.split("-")[0]: name for name in FONT_FILES}
DEFAULT_FONT = "Caveat"
_DIGITS_OF = {"ShadowsIntoLightTwo": DIGIT_FONT_FILES[0], "Kalam": DIGIT_FONT_FILES[1]}
_FONT: ContextVar[str | None] = ContextVar("board_font", default=None)


@contextmanager
def board_font(key: str | None) -> Iterator[None]:
    """Measure with one font (`key` of FONT_KEYS) inside the block; None: the widest (prudent)."""
    token = _FONT.set(key if key in FONT_KEYS else None)
    try:
        yield
    finally:
        _FONT.reset(token)


def current_font() -> str | None:
    return _FONT.get()


# The font the student reads the lesson in (`/scenario/preparer?police=`): the code applies it
# with `board_font` to the blocks of the notebook only. None (validation): prudent everywhere.
_STUDENT: ContextVar[str | None] = ContextVar("student_font", default=None)


@contextmanager
def student_font(key: str | None) -> Iterator[None]:
    token = _STUDENT.set(key if key in FONT_KEYS else None)
    try:
        yield
    finally:
        _STUDENT.reset(token)


def the_student_font() -> str | None:
    return _STUDENT.get()


@lru_cache(maxsize=16)  # (bold, font): the widest of the four and each font, regular and bold
def _fonts(bold: bool = False, key: str | None = None) -> _Fonts:
    widths: dict[int, float] = {}
    line = 0.0
    if key is None:
        faces = [(name, 1.0, None) for name in FONT_FILES]
        faces += [(name, scale, DIGITS) for name, scale in DIGIT_FONT_FILES]
    else:
        faces = [(FONT_KEYS[key], 1.0, None)]
        if key in _DIGITS_OF:  # its digits come from the digit font (drawn over the font's own)
            faces.append((_DIGITS_OF[key][0], _DIGITS_OF[key][1], DIGITS))
    for name, scale, only in faces:
        font = TTFont(FONTS_DIR / name, lazy=not bold)
        if bold:
            font, k = _bold_face(font)
            scale *= k
        upem = font["head"].unitsPerEm
        hmtx = font["hmtx"]
        for cp, glyph in font.getBestCmap().items():
            if only is not None and cp not in only:
                continue
            w = hmtx[glyph][0] / upem * scale
            if w > widths.get(cp, 0) or (key is not None and only is not None):
                widths[cp] = w
        if key is None or only is None:  # one font: its own line, not its digit font's
            hhea = font["hhea"]
            line = max(line, (hhea.ascent - hhea.descent) / upem * scale)
        font.close()
    if bold:
        line = _fonts(False, key).line  # same line height as the regular text
    return _Fonts(widths, line)


def char_em(ch: str, bold: bool = False) -> float:
    return _fonts(bold, _FONT.get()).widths.get(ord(ch), FALLBACK_EM * (BOLD_FAKE if bold else 1.0))


def plain_width(text: str, px: float, bold: bool = False) -> float:
    """Width of plain text (no LaTeX) in virtual pixels: widest of the four fonts, or the font
    set by `board_font`."""
    return _plain_width(text, px, bold, _FONT.get())


@lru_cache(maxsize=8192)
def _plain_width(text: str, px: float, bold: bool, key: str | None) -> float:
    return sum(char_em(c, bold) for c in text) * px


def line_height(px: float) -> float:
    return (_fonts(False, _FONT.get()).line + LINE_GAP) * px


# --- LaTeX ------------------------------------------------------------------------------------


def tex_box(tex: str, px: float, display: bool = True) -> tuple[float, float]:
    """Prudent (width, height) of a LaTeX formula in virtual pixels (at least one line high).

    The formula box itself comes from tex.tex_extent, calibrated against MathJax (the same for
    every board font: always prudent); only the line it is at least as high as follows the font.
    """
    w, h = tex_extent(tex, display)
    return w * px, max(h * px, line_height(px))


# --- Texts with inline LaTeX, wrapping ---------------------------------------------------------

_INLINE = r"(\$[^$]*\$)"


def _segments(word: str) -> list[str]:
    """Plain and $...$ parts of a word."""
    return [p for p in re.split(_INLINE, word) if p]


def _is_tex(part: str) -> bool:
    return len(part) >= 2 and part.startswith("$") and part.endswith("$")


BOLD = "**"  # a few words in bold: "le **volume** du cône" (S08g)
_MARKUP = r"(\$[^$]*\$|\{\{.*?\}\})"  # formulas and live values: no bold marks


def bold_marks(text: str) -> list[int]:
    """Positions of the bold marks of a text (never inside $...$ or {{...}})."""
    out, last = [], 0
    for m in re.finditer(_MARKUP, text + "$$"):  # (the sentinel closes nothing)
        out += [last + i.start() for i in re.finditer(re.escape(BOLD), text[last : m.start()])]
        last = m.end()
    return out


def plain_text(text: str) -> str:
    """The text without its bold marks."""
    marks = set(bold_marks(text))
    out, i = [], 0
    while i < len(text):
        if i in marks:
            i += len(BOLD)
            continue
        out.append(text[i])
        i += 1
    return "".join(out)


def bold_words(words: list[str]) -> list[str]:
    """Each word closes the bold it opens and reopens a bold run that goes on ("**le volume**"
    -> "**le**", "**volume**"): a word is measured alone and the spaces stay regular."""
    out, open_ = [], False
    for w in words:
        n = len(bold_marks(w))
        word = BOLD + w if open_ else w
        open_ ^= n % 2 == 1
        out.append(word + BOLD if open_ else word)
    return out


def _runs(word: str, bold: bool = False) -> list[tuple[str, bool, bool]]:
    """(part, is a formula, in bold) of a word whose bold marks are balanced."""
    out, state = [], False
    for seg in _segments(word):
        if _is_tex(seg):
            out.append((seg, True, bold or state))
            continue
        cut = [m for m in bold_marks(seg)]
        start = 0
        for m in cut + [len(seg)]:
            if seg[start:m]:
                out.append((seg[start:m], False, bold or state))
            if m < len(seg):
                state = not state
            start = m + len(BOLD)
    return out


def _token_width(word: str, px: float, bold: bool = False) -> float:
    return sum(
        tex_box(p[1:-1], px, display=False)[0] if tex else plain_width(p, px, b)
        for p, tex, b in _runs(word, bold)
    )


def _token_height(word: str, px: float) -> float:
    tex = [tex_box(p[1:-1], px, display=False)[1] for p in _segments(word) if _is_tex(p)]
    return max([line_height(px), *tex])


# French high punctuation after a space ("x ?") and opening quote ("« mot") stay with their word
GLUE_AFTER = ("?", "!", ":", ";", "»")
GLUE_BEFORE = ("«",)


_THOUSANDS = r"\d{3}(?:[.,]\d+)?[.,;:)]?"  # "1 000", "12 500,5"
_TRAILING = ".,;:!?)»"


def _is_unit_after_number(prev: str, word: str) -> bool:
    """`word` is a unit, a symbol or a thousands group after the number or live value `prev`."""
    if not (prev[-1:].isdigit() or prev.endswith("}}")):  # a number or a live value
        return False
    if re.fullmatch(_THOUSANDS, word):
        return True
    core = word.rstrip(_TRAILING)
    return bool(core) and len(core) <= 8 and unit_known(core)


def glue(words: list[str]) -> list[str]:
    """Words of a line break: high punctuation never starts a line, "«" never ends one, a
    unit or symbol never leaves its number ("20 €", "1,1 g/L", "5 V", "1 000")."""
    out: list[str] = []
    for w in words:
        if out and (w in GLUE_AFTER or out[-1] in GLUE_BEFORE or _is_unit_after_number(out[-1], w)):
            out[-1] += " " + w
        else:
            out.append(w)
    return out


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
    return bold_words(glue(words))


@dataclass(frozen=True)
class TextBox:
    w: float
    h: float
    lines: int


def measure_text(text: str, px: float, max_w: float | None = None, bold: bool = False) -> TextBox:
    """Box of a text, wrapped at word boundaries to max_w when given (`bold`: all in bold)."""
    words = _words(text) or [""]
    space = plain_width(" ", px)
    lines: list[list[str]] = [[]]
    line_w = 0.0
    widest = 0.0
    for word in words:
        ww = _token_width(word, px, bold)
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
