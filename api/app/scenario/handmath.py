"""Handwritten formulas (S08i): glyphs of the handwriting fonts for MathJax.

The board writes the letters, digits and common operators of a formula in the handwriting
font the student chose (Caveat by default; Lexend keeps the printed MathJax-Fira). The player
(web/src/lib/board/math.ts) puts these glyphs in place of MathJax-Fira's for those characters,
so MathJax lays the formula out with the true handwriting widths; every other symbol (Greek,
big operators, arrows, sets...) stays in MathJax-Fira, a thin sans-serif that matches.

This module is the single source of those glyphs:
- `hand_glyphs()` reads them from the font files (outline in thousandths of an em, y up, the
  way MathJax stores its own glyphs) and `write()` saves them to web/src/lib/board/handGlyphs.ts
  (`uv run python -m app.scenario.handmath --write`; a test checks the file is up to date);
- `char_box(ch, roman)` gives tex.py the widest (width, height, depth) of a character among the
  handwriting fonts and MathJax-Fira, so a formula box holds whatever font the student picks.
"""

import json
import sys
from functools import lru_cache
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# Board font key (web/src/lib/board/fonts.ts) -> (font file, digits file and scale or None).
# Digits follow the text (metrics.DIGIT_FONT_FILES): Handlee at 90 % for Shadows Into Light
# Two, Patrick Hand for Kalam.
HAND_FONTS = {
    "Caveat": ("Caveat-Variable.ttf", None),
    "Kalam": ("Kalam-Regular.ttf", ("PatrickHand-Digits.ttf", 1.0)),
    "ShadowsIntoLightTwo": ("ShadowsIntoLightTwo-Regular.ttf", ("Handlee-Regular.ttf", 0.9)),
}
# S08l: per font, the letters and digits of a formula enlarged (Caveat is small beside the
# text) and the weight of a variable font (Caveat 400 is thin next to the felt-pen strokes).
TUNE: dict[str, tuple[float, float | None]] = {"Caveat": (1.15, 560.0)}  # (scale, wght)
LETTERS = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ"
DIGITS = "0123456789"
# Operators and punctuation written by hand when the font has them (else MathJax-Fira).
SYMBOLS = "+=<>()[]{},.;:/'!?|×·±−≤≥′"
CHARS = LETTERS + DIGITS + SYMBOLS

FONTS_DIR = (
    Path(__file__).parents[1] / "assets" / "fonts"
)  # as metrics.FONTS_DIR (no import: tex.py uses this module)
OUT = Path(__file__).parents[3] / "web" / "src" / "lib" / "board" / "handGlyphs.ts"


def _glyph(font: TTFont, cp: int, scale: float) -> tuple[float, float, float, str] | None:
    """(height, depth, width in em, outline path)."""
    name = font.getBestCmap().get(cp)
    if name is None:
        return None
    gs = font.getGlyphSet()
    k = 1000 / font["head"].unitsPerEm * scale
    svg = SVGPathPen(gs, ntos=lambda v: str(round(v)))
    gs[name].draw(TransformPen(svg, (k, 0, 0, k, 0, 0)))
    bounds = BoundsPen(gs)
    gs[name].draw(bounds)
    w = round(font["hmtx"][name][0] * k) / 1000
    if bounds.bounds is None:
        return (0.0, 0.0, w, "")
    _, y0, _, y1 = bounds.bounds
    return (round(y1 * k) / 1000, round(-y0 * k) / 1000, w, svg.getCommands())


def _open(file: str, wght: float | None) -> TTFont:
    font = TTFont(FONTS_DIR / file)
    if wght is not None and "fvar" in font:
        from fontTools.varLib import instancer

        font = instancer.instantiateVariableFont(font, {"wght": wght})
    return font


@lru_cache(maxsize=1)
def hand_glyphs() -> dict[str, dict[str, tuple[float, float, float, str]]]:
    """Board font key -> character -> (height, depth, width in em, outline path)."""
    out: dict[str, dict[str, tuple[float, float, float, str]]] = {}
    for key, (file, digits) in HAND_FONTS.items():
        big, wght = TUNE.get(key, (1.0, None))
        font = _open(file, wght)
        dfont = TTFont(FONTS_DIR / digits[0]) if digits else None
        glyphs: dict[str, tuple[float, float, float, str]] = {}
        for ch in CHARS:
            k = big if ch in LETTERS or ch in DIGITS else 1.0
            g = (
                _glyph(dfont, ord(ch), digits[1] * k)
                if dfont and ch in DIGITS
                else _glyph(font, ord(ch), k)
            )
            if g is not None:
                glyphs[ch] = g
        out[key] = glyphs
    return out


@lru_cache(maxsize=512)
def char_box(ch: str) -> tuple[float, float, float] | None:
    """Widest (width, height, depth) of a handwritten character among the fonts, in em (None:
    no handwriting font writes it, MathJax-Fira alone)."""
    boxes = [g[ch] for g in hand_glyphs().values() if ch in g]
    if not boxes:
        return None
    return max(b[2] for b in boxes), max(b[0] for b in boxes), max(b[1] for b in boxes)


def render_ts() -> str:
    data = {
        key: {str(ord(ch)): list(g) for ch, g in glyphs.items()}
        for key, glyphs in hand_glyphs().items()
    }
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return (
        "// Generated by `uv run python -m app.scenario.handmath --write`"
        " (api/app/scenario/handmath.py):\n"
        "// glyphs of the handwriting fonts for formulas, [height, depth, width (em), path"
        " (1/1000 em,\n"
        "// y up)] by code point. Do not edit.\n"
        "/* eslint-disable */\n"
        "export const HAND_GLYPHS: Record<string, Record<string, [number, number, number, string]>>"
        f" = {body};\n"
    )


def main(argv: list[str]) -> int:
    text = render_ts()
    if "--write" in argv:
        OUT.write_text(text, encoding="utf-8", newline="\n")
        print(f"{OUT} ({len(text) // 1024} KiB)")
        return 0
    current = OUT.read_text(encoding="utf-8") if OUT.exists() else ""
    print("up to date" if current == text else "out of date: run with --write")
    return 0 if current == text else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
