"""Felt-pen emphasis (S08g): circle, underline, mark (fluo), box, tick.

A mark is traced while its sentence is said and stays on the board until its target is
erased, like on a teacher's copy. Its target: an element, an engine part (the union of its
pieces), or a piece of a text or of a list item (`text`, its `nth` occurrence).

The pieces of a mark are rectangles in notebook (or board) coordinates: one per written line
for a text or a list, the ink box of a drawing or of a part. A piece of a text is measured
here with the same rules as the text (widest font, bold); the player measures it again with
the chosen font from `spans` (line, first and last character of the plain line, bold marks
left out). A mark may go a little beyond its target (it never counts as an overlap) but must
stay in its figure or its column (MARK_ROOM px of slack).
"""

import math
import re
from typing import Any

from .layout import Rect
from .metrics import _MARKUP, BOLD, _token_width, bold_marks, plain_text, plain_width

# How far each mark goes beyond its pieces (x, y), in virtual pixels (web: board/marks.ts; an
# underline goes under the ink of a formula or a drawing).
PAD = {"circle": (10, 6), "box": (8, 8), "underline": (4, 8), "mark": (6, 0), "tick": (0, 0)}
PAD["cross"] = (3, 0)  # SN2: a stroke through the piece (terms that cancel out)
TICK_GAP = 6  # between the end of the line and the tick
TICK_MAX = 40  # size of the tick (at most; 0.8 x the line height)
MARK_ROOM = 12  # slack around the frame a mark must stay in (column, figure, board)
# S13f: a loop (circle) contains the corners of its box (web: board/marks.ts, LOOPS): a true
# ellipse with half-axes √2·w/2 and √2·h/2 when it goes LOOP_SIDE_MAX px beyond the box at
# most, else a rounder loop (superellipse, n = 4) with the same smallest gap on all sides; the
# player tightens two loops that would touch (n = 6, 24), so the first level is the largest.
# A loop may go a little further out of its column than the other marks (LOOP_ROOM).
LOOPS = ((2, 6.0), (4, 6.0), (6, 4.0), (24, 1.0))
LOOP_SIDE_MAX = 24
LOOP_GROW_IN, LOOP_GROW_OUT, LOOP_TILT = 2.5, 6.5, 0.012
MARK_WIDTH = 3.2
LOOP_ROOM = 24


def flat(text: str) -> str:
    """The plain text as the lines show it: no bold marks, single spaces."""
    return " ".join(plain_text(text).split())


def occurrences(texts: list[str], piece: str) -> list[tuple[int, int, int]]:
    """(text index, start, end) of every occurrence of `piece` in the flat texts, in order."""
    target = " ".join(piece.split())
    out = []
    for k, t in enumerate(texts):
        f = flat(t)
        start = 0
        while target and (i := f.find(target, start)) >= 0:
            out.append((k, i, i + len(target)))
            start = i + 1
    return out


_QUOTES = str.maketrans({"’": "'", "‘": "'", "ʼ": "'", "“": '"', "”": '"', "«": '"', "»": '"'})


def _loose(text: str) -> tuple[str, list[int]]:
    """The text without spaces, bold marks and with straight quotes, and for each character
    kept its position in `text` (S08p)."""
    out, pos = [], []
    for i, ch in enumerate(text.translate(_QUOTES)):
        if not ch.isspace():
            out.append(ch)
            pos.append(i)
    return "".join(out), pos


def loose_piece(texts: list[str], piece: str) -> str | None:
    """The piece as written in the flat texts when it is found only by a loose comparison
    (spaces, typographic quotes, `**`, S11c: the case of the first letter ignored); None if it
    is not found that way either."""
    target, _ = _loose(piece.replace(BOLD, ""))
    if not target:
        return None
    first = target[0]
    targets = [target] + [c + target[1:] for c in (first.lower(), first.upper()) if c != first]
    for wanted in targets:
        for t in texts:
            f = flat(t)
            loose, pos = _loose(f)
            i = loose.find(wanted)
            if i >= 0:
                return f[pos[i] : pos[i + len(wanted) - 1] + 1]
    return None


_rx_marks = re.compile  # patterns only
# Q6 (point 5): what a quoted piece may differ by from the text (simple LaTeX, spaces)
_TEX_DROP = _rx_marks(
    r"\\(?:text|mathrm|mathbf|operatorname|mbox)\s*(?=\{)|\\[,;:! ]|\\quad|[${}~]|\*\*"
)
_TEX_SAME = {
    "\\times": "×",
    "\\cdot": "·",
    "\\approx": "≈",
    "\\to": "→",
    "\\le": "≤",
    "\\ge": "≥",
    "\\leq": "≤",
    "\\geq": "≥",
    "\\neq": "≠",
    "−": "-",
}


def _tex_loose(text: str) -> tuple[str, list[int]]:
    """The text with simple LaTeX (`$`, braces, `\\,`, `\\text{}`, `{,}`), `**` and every
    space (thin, non-breaking) left out, straight quotes; and for each character
    kept its position in `text`."""
    out, pos, i = [], [], 0
    text = text.translate(_QUOTES)
    while i < len(text):
        m = _TEX_DROP.match(text, i)
        if m and m.end() > i:
            i = m.end()
            continue
        same = next((k for k in _TEX_SAME if text.startswith(k, i)), None)
        glued = text[i + len(same) : i + len(same) + 1].isalpha() if same else False
        if same is not None and not (same[0] == "\\" and glued):
            out.append(_TEX_SAME[same])
            pos.append(i)
            i += len(same)
            continue
        ch = text[i]
        if not ch.isspace():
            out.append(ch)
            pos.append(i)
        i += 1
    return "".join(out), pos


def tex_piece(texts: list[str], piece: str) -> str | None:
    """Q6 (point 5): the piece as written in the flat texts when it differs only by simple
    LaTeX, spaces (thin, non-breaking) or `**` (`'12 s'` in « $t = 12\\,\\text{s}$ »),
    widened to the formulas it cuts; None if it is not there either."""
    target, _ = _tex_loose(piece)
    if not target:
        return None
    for t in texts:
        f = flat(t)
        loose, pos = _tex_loose(f)
        i = loose.find(target)
        if i < 0:
            continue
        lo, hi = pos[i], pos[i + len(target) - 1] + 1
        for m in re.finditer(_MARKUP, f):
            if lo < m.end() and hi > m.start():
                lo, hi = min(lo, m.start()), max(hi, m.end())
        return f[lo:hi]
    return None


def whole_piece(texts: list[str], piece: str, nth: int) -> str | None:
    """S11d: the piece widened to the formulas or live values it cuts (`2x + 3 = 7` in
    `$2x + 3 = 7$`), as written in the flat text; None if it cuts nothing or is not found."""
    occ = occurrences(texts, piece)
    if nth > len(occ) or nth < 1:
        return None
    k, a, b = occ[nth - 1]
    f = flat(texts[k])
    lo, hi = a, b
    for m in re.finditer(_MARKUP, f):
        if a < m.end() and b > m.start():
            lo, hi = min(lo, m.start()), max(hi, m.end())
    return f[lo:hi] if (lo, hi) != (a, b) else None


_LIVE_IN_PIECE = r"\\{\\{([A-Za-z_][A-Za-z0-9_]*)[^}]*\\}\\}"  # a live value in re.escape(piece)


def live_piece(texts: list[str], piece: str) -> str | None:
    """S11d: a piece with a live value written with another format (`{{v:1}} m/min` for
    `{{v:2}} m/min`) or other spaces, as written in the flat texts; None if not found."""
    target = " ".join(piece.replace(BOLD, "").split())
    if "{{" not in target:
        return None
    pattern = re.escape(target)
    any_format = r"(?![A-Za-z0-9_])[^}]*\}\}"  # the same name, any format
    pattern = re.sub(_LIVE_IN_PIECE, lambda m: r"\{\{" + m.group(1) + any_format, pattern)
    pattern = pattern.replace(r"\ ", r"\s*")
    for t in texts:
        found = re.search(pattern, flat(t))
        if found:
            return found.group(0)
    return None


def piece_error(texts: list[str], piece: str, nth: int) -> str | None:
    """Why the `nth` occurrence of `piece` cannot be marked (None: it can)."""
    occ = occurrences(texts, piece)
    if not occ:
        return f"{piece!r} is not in the text (bold marks ** left out, spaces as written)"
    if nth > len(occ):
        return f"nth={nth} but {piece!r} appears {len(occ)} time(s)"
    k, a, b = occ[nth - 1]
    for m in re.finditer(_MARKUP, flat(texts[k])):
        if a < m.end() and b > m.start() and not (a <= m.start() and b >= m.end()):
            return f"{piece!r} cuts a formula $...$ or a live value {{{{...}}}}: take it whole"
    return None


def spans(lines: list[list[str]], k: int, a: int, b: int) -> list[tuple[int, int, int]]:
    """(line, from, to) of the characters a..b of text k, split by its wrapped lines (plain
    line texts, joined by one space as in `flat`)."""
    out, s = [], 0
    for j, line in enumerate(lines[k]):
        e = s + len(plain_text(line))
        lo, hi = max(a, s), min(b, e)
        if hi > lo:
            out.append((j, lo - s, hi - s))
        s = e + 1
    return out


def _split_spaces(s: str) -> list[str]:
    """Words of a line split at its spaces, never inside $...$ or {{...}} (S08n: a formula
    with spaces was measured piece by piece)."""
    out, cur, in_tex, depth, i = [], [], False, 0, 0
    while i < len(s):
        if s.startswith("{{", i):
            depth += 1
        elif s.startswith("}}", i) and depth:
            depth -= 1
        ch = s[i]
        if ch == "$" and not depth:
            in_tex = not in_tex
        if ch == " " and not in_tex and not depth:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur))
    return out


def prefix_width(raw: str, upto: int, px: float, live, bold: bool) -> float:
    """Width of the first `upto` plain characters of a wrapped line (measured like the line:
    words alone, regular spaces)."""
    marks = set(bold_marks(raw))
    ri = n = 0
    while n < upto and ri < len(raw):
        if ri in marks:
            ri += 2
            continue
        ri += 1
        n += 1
    w = 0.0
    for i, word in enumerate(_split_spaces(raw[:ri])):
        if i:
            w += plain_width(" ", px)
        if word:
            w += _token_width(live(word), px, bold)
    return w


def loop_start(box: Rect) -> int:
    return 0 if box.w / 2 * (math.sqrt(2) - 1) + LOOPS[0][1] <= LOOP_SIDE_MAX else 1


def loop_gap(half_w: float, half_h: float, n: int) -> float:
    """Smallest gap d with (W/(W+d))^n + (H/(H+d))^n <= 1 (marks.ts, loopGap)."""
    if n == 2:
        return 0.0
    lo, hi = 0.0, max(half_w, half_h, 1.0)
    for _ in range(40):
        mid = (lo + hi) / 2
        if (half_w / (half_w + mid)) ** n + (half_h / (half_h + mid)) ** n > 1:
            lo = mid
        else:
            hi = mid
    return hi


def loop_extent(box: Rect, level: int | None = None) -> Rect:
    """Box of the ink of a loop round `box` (marks.ts, loopExtent)."""
    n, pad = LOOPS[loop_start(box) if level is None else level]
    hw, hh = max(1.0, box.w / 2), max(1.0, box.h / 2)
    d = loop_gap(hw, hh, n)
    a0 = (hw * math.sqrt(2) if n == 2 else hw + d) + pad + LOOP_GROW_IN
    b0 = (hh * math.sqrt(2) if n == 2 else hh + d) + pad + LOOP_GROW_IN
    tilt = min(LOOP_TILT, 2 / (a0 + LOOP_GROW_OUT))
    a = a0 + tilt * (b0 + LOOP_GROW_OUT)
    b = b0 + tilt * (a0 + LOOP_GROW_OUT)
    ex = a + LOOP_GROW_OUT + tilt * (b + LOOP_GROW_OUT) + MARK_WIDTH / 2
    ey = b + LOOP_GROW_OUT + tilt * (a + LOOP_GROW_OUT) + MARK_WIDTH / 2
    cx, cy = box.x + box.w / 2, box.y + box.h / 2
    return Rect(cx - ex, cy - ey, 2 * ex, 2 * ey)


def _union(rects: list[Rect]) -> Rect:
    x0, y0 = min(r.x for r in rects), min(r.y for r in rects)
    x1, y1 = max(r.right for r in rects), max(r.bottom for r in rects)
    return Rect(x0, y0, x1 - x0, y1 - y0)


def extent(kind: str, pieces: list[Rect], per_line: bool = False) -> Rect:
    """Box of the ink of a mark around its pieces (`per_line`: one loop per piece, a piece of
    a text cut by a line break)."""
    if kind == "circle":
        # the player tightens a loop near the edge of the paper (fitLoops): the room check
        # takes the tightest loop that still contains the corners
        level = len(LOOPS) - 1
        return _union([loop_extent(p, level) for p in (pieces if per_line else [_union(pieces)])])
    if kind == "tick":
        last = pieces[-1]
        s = min(TICK_MAX, 0.8 * last.h)
        return Rect(last.right + TICK_GAP, last.y + (last.h - s) / 2, s, s)
    dx, dy = PAD[kind]
    x0 = min(p.x for p in pieces) - dx
    y0 = min(p.y for p in pieces) - dy
    x1 = max(p.right for p in pieces) + dx
    y1 = max(p.bottom for p in pieces) + dy
    return Rect(x0, y0, x1 - x0, y1 - y0)


def mark_key(act) -> str:
    """Key of a mark in the resolved layout (the player finds it from the action)."""
    return f"{act.do}|{act.id}|{act.text or ''}|{act.nth}"


def rect_list(r: Rect) -> list[float]:
    return [round(r.x, 2), round(r.y, 2), round(r.w, 2), round(r.h, 2)]


def as_json(kind: str, layout: dict[str, Any]) -> dict[str, Any]:
    """A mark of the resolved layout: pieces (local frame of its figure when `in`), spans."""
    ox, oy = layout["origin"]
    out: dict[str, Any] = {
        "kind": kind,
        "pieces": [rect_list(Rect(p.x - ox, p.y - oy, p.w, p.h)) for p in layout["pieces"]],
    }
    if layout["in"] is not None:
        out["in"] = layout["in"]
    if layout["spans"] is not None:
        out["spans"] = [
            {"item": k, "line": j, "from": a, "to": b} for k, j, a, b in layout["spans"]
        ]
    return out
