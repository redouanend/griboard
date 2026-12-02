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

import re
from typing import Any

from .layout import Rect
from .metrics import _MARKUP, BOLD, _token_width, bold_marks, plain_text, plain_width

# How far each mark goes beyond its pieces (x, y), in virtual pixels (web: board/marks.ts; an
# underline goes under the ink of a formula or a drawing).
PAD = {"circle": (10, 6), "box": (8, 8), "underline": (4, 8), "mark": (6, 0), "tick": (0, 0)}
TICK_GAP = 6  # between the end of the line and the tick
TICK_MAX = 40  # size of the tick (at most; 0.8 x the line height)
MARK_ROOM = 12  # slack around the frame a mark must stay in (column, figure, board)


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


def extent(kind: str, pieces: list[Rect]) -> Rect:
    """Box of the ink of a mark around its pieces."""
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
