"""Engines: tables, trees, flows, timelines, crowds and icon arrays laid out by the code.

The scenario describes an engine with data only. Before validation (like `use`, see
library.py) each engine becomes pieces of the existing format: texts centered in their cell
(`at.center`), groups of lines, arrows, `use` of symbols. Every piece has the id
`<engine>_<suffix>` and belongs to one or more named parts (a table row, a tree node with
the edge from its parent...). A draw of an engine draws the requested parts (all by
default); `reveal` draws more parts later in the same step; `highlight`, `point`, `erase` and
`near` accept `"<engine>.<part>"`.

Widths come from the same text measure as the validator (layout.content_size), so cells fit
their texts; the validator then checks every piece like any element (inside the board, no
overlap between pieces or with the rest).
"""

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass, field
from fractions import Fraction
from types import SimpleNamespace
from typing import Any

from pydantic import TypeAdapter, ValidationError

from . import expr as ex
from .layout import FIGURE_ITEMS_MAX, content_size
from .library import SymbolError
from .models import (
    ACTIONS_MAX,
    ENGINE_TYPES,
    MARK_KINDS,
    Crowd,
    Flow,
    IconArray,
    Table,
    Timeline,
    Tree,
)

PAD_X = 12  # between a cell's text box and its lines
PAD_Y = 6
LINE_W = 2
PALETTE = ("#2B6CB0", "#B7521C", "#2F7D4F", "#7B4BB7")  # strokes: 4.5:1 on the light board
PASTEL = ("#A9C8F0", "#F3C29B", "#A8DDB9", "#D3BDF0")  # decorative fills
ICON_COLORS = ("#C2185B", "#B9BEC5", "#2B6CB0", "#2F7D4F")  # fills of the silhouettes
ICON_STROKES = ("#C2185B", "#6B7280", "#2B6CB0", "#2F7D4F")  # strokes of the stick figures
_MODELS = {
    "table": Table,
    "tree": Tree,
    "flow": Flow,
    "timeline": Timeline,
    "crowd": Crowd,
    "icon_array": IconArray,
}


def _live(text: str) -> str:
    return re.sub(ex.PLACEHOLDER, "00,00", text)


def measure(text: str, size: str = "s", max_w: float = 480) -> tuple[float, float]:
    """(w, h) of the box of a text, padding included (same as the validator)."""
    el = SimpleNamespace(type="text", text=text, size=size)
    return content_size(el, max_w, _live)


def number(text: str | None) -> float | None:
    """A number written in a cell or on a branch ("0,3", "1/4", "$\\frac{1}{4}$", "30 %")."""
    if text is None:
        return None
    t = text.strip().strip("$").replace("\u2212", "-").replace(",", ".").replace(" ", "")
    m = re.fullmatch(r"\\[dt]?frac\{(-?\d+(?:\.\d+)?)\}\{(\d+(?:\.\d+)?)\}", t)
    if m:
        t = f"{m.group(1)}/{m.group(2)}"
    pct = t.endswith("%")
    t = t.rstrip("%").replace("\\%", "")
    try:
        v = float(Fraction(t)) if "/" in t else float(t)
    except (ValueError, ZeroDivisionError):
        return None
    return v / 100 if pct else v


def fmt(v: float) -> str:
    """French number: decimal comma, no useless zeros."""
    if abs(v - round(v)) < 1e-9:
        return str(int(round(v)))
    return f"{v:.4f}".rstrip("0").rstrip(".").replace(".", ",")


# --- Building pieces -----------------------------------------------------------------------


@dataclass
class Built:
    """The pieces of an engine, its parts and the boxes of the parts."""

    eid: str
    els: list[dict] = field(default_factory=list)
    path: str = ""
    parts: dict[str, list[str]] = field(default_factory=dict)
    needs: dict[str, list[str]] = field(default_factory=dict)  # pieces drawn first (frame)
    order: list[str] = field(default_factory=list)  # parts, in the default drawing order
    boxes: dict[str, list[float]] = field(default_factory=dict)  # piece id -> x0 y0 x1 y1
    color: str | None = None

    def pid(self, suffix: str) -> str:
        return f"{self.eid}_{suffix}"

    def add(self, el: dict, box: tuple[float, float, float, float], *parts: str) -> str:
        if el["id"] in self.boxes:
            local = el["id"][len(self.eid) + 1 :].split("_")[0]
            raise SymbolError(
                self.path, f"the id {local!r} is also a part name of {self.eid!r}: rename it"
            )
        if self.color and "color" not in el and el["type"] != "group":
            el["color"] = self.color
        el["of"] = self.eid  # S13o: a `use` too (its group keeps it, see library.expand)
        self.els.append(el)
        self.boxes[el["id"]] = list(box)
        for p in parts:
            if p not in self.parts:
                self.parts[p] = []
                self.order.append(p)
            self.parts[p].append(el["id"])
        return el["id"]

    def part(self, name: str) -> None:
        """Declare a part (possibly empty: an empty cell)."""
        if name not in self.parts:
            self.parts[name] = []
            self.order.append(name)

    def text(self, suffix, text, cx, cy, size="s", w=480, *parts, color=None) -> str:
        tw, th = measure(text, size, w)
        el = {"type": "text", "id": self.pid(suffix), "text": text, "size": size}
        el["at"] = {"center": [round(cx, 2), round(cy, 2)], "w": w}
        if color:
            el["color"] = color
        return self.add(el, (cx - tw / 2, cy - th / 2, cx + tw / 2, cy + th / 2), *parts)

    def group(self, suffix: str, items: list[dict], *parts: str) -> str | None:
        if not items:
            return None
        gid = self.pid(suffix)
        out = []
        for k, it in enumerate(items):
            it = dict(it)
            it["id"] = f"{gid}__{k}"
            if self.color and "color" not in it:
                it["color"] = self.color
            out.append(it)
        xs, ys = [], []
        for it in out:
            xs += [it.get(k) for k in ("x1", "x2", "cx", "x") if isinstance(it.get(k), float | int)]
            ys += [it.get(k) for k in ("y1", "y2", "cy", "y") if isinstance(it.get(k), float | int)]
            for px, py in it.get("points", []):
                xs.append(px)
                ys.append(py)
            if it["type"] == "rect":
                xs.append(it["x"] + it["w"])
                ys.append(it["y"] + it["h"])
            if "r" in it and "cx" in it:
                xs += [it["cx"] - it["r"], it["cx"] + it["r"]]
                ys += [it["cy"] - it["r"], it["cy"] + it["r"]]
        el = {"type": "group", "id": gid, "items": out}
        return self.add(el, (min(xs), min(ys), max(xs), max(ys)), *parts)

    def bbox(self, ids: list[str] | None = None) -> list[float]:
        bs = [self.boxes[i] for i in (ids if ids is not None else self.boxes)]
        x0, y0 = min(b[0] for b in bs), min(b[1] for b in bs)
        return [x0, y0, max(b[2] for b in bs) - x0, max(b[3] for b in bs) - y0]


def line(x1, y1, x2, y2, width=LINE_W, **kw) -> dict:
    return {
        "type": "line",
        "x1": round(x1, 2),
        "y1": round(y1, 2),
        "x2": round(x2, 2),
        "y2": round(y2, 2),
        "width": width,
        **kw,
    }


def _chunks(items: list[dict], n: int = 32):
    return [items[i : i + n] for i in range(0, len(items), n)]


def label_offset(w: float, h: float, ux: float, uy: float, margin: float = 14) -> float:
    """Distance from a segment (unit direction u) to the center of a w x h label so that the
    label does not touch it."""
    nx, ny = -uy, ux
    return w / 2 * abs(nx) + h / 2 * abs(ny) + margin


# --- Tables --------------------------------------------------------------------------------


def _signs_err(path: str, msg: str):
    return SymbolError(path, msg)


def build_table(t: Table, path: str) -> Built:
    b = Built(t.id, color=t.color, path=path)
    if t.kind == "grid":
        return _grid(b, t, path)
    n = len(t.xs)
    if n < 2:
        raise SymbolError(f"{path}.xs", "give at least two values of x")
    slots = 2 * n - 1
    for i, row in enumerate(t.signs):
        if len(row.signs) != slots:
            raise SymbolError(
                f"{path}.signs[{i}].signs",
                f"{slots} marks expected (one per x and per interval), got {len(row.signs)}",
            )
        for j, mark in enumerate(row.signs):
            if j % 2 and mark not in ("+", "-"):
                raise SymbolError(f"{path}.signs[{i}].signs[{j}]", "an interval needs + or -")
            if not j % 2 and mark in ("+", "-"):
                raise SymbolError(f"{path}.signs[{i}].signs[{j}]", "a value of x takes 0, || or ''")
    if not t.signs:
        raise SymbolError(f"{path}.signs", "give at least one sign row")
    trend: list[str] = []
    if t.kind == "variation":
        if t.var is None:
            raise SymbolError(f"{path}.var", "a variation table needs the row of f (`var`)")
        if len(t.signs) != 1:
            raise SymbolError(f"{path}.signs", "a variation table has one sign row (f')")
        if len(t.var.values) != n:
            raise SymbolError(f"{path}.var.values", f"{n} values expected (one per value of x)")
        trend = ["up" if t.signs[0].signs[2 * k + 1] == "+" else "down" for k in range(n - 1)]
        if t.var.trend is not None and list(t.var.trend) != trend:
            bad = next(k for k, (a, c) in enumerate(zip(t.var.trend, trend, strict=True)) if a != c)
            raise SymbolError(
                f"{path}.var.trend[{bad}]",
                f"the arrow says {t.var.trend[bad]} but f' is {t.signs[0].signs[2 * bad + 1]} "
                "on this interval",
            )
        for k in range(n - 1):
            left = t.var.values[k].split("||")[-1]
            right = t.var.values[k + 1].split("||")[0]
            a, c = number(left), number(right)
            if a is not None and c is not None and (c > a) != (trend[k] == "up") and a != c:
                raise SymbolError(
                    f"{path}.var.values[{k + 1}]",
                    f"f goes {trend[k]} on interval {k + 1} (sign of f') but its values "
                    f"go from {left} to {right}",
                )
    else:
        if len(t.signs) >= 2:
            prod = t.signs[-1].signs
            for j in range(slots):
                col = [r.signs[j] for r in t.signs[:-1]]
                if j % 2:
                    want = "+" if col.count("-") % 2 == 0 else "-"
                elif "||" in col:
                    want = "||"
                elif "0" in col:
                    want = "0"
                else:
                    want = ""
                if prod[j] != want:
                    raise SymbolError(
                        f"{path}.signs[{len(t.signs) - 1}].signs[{j}]",
                        f"the product row says {prod[j]!r}, the factors give {want!r}",
                    )
    size = t.size
    sign_txt = {"+": "+", "-": "\u2212", "0": "0", "": ""}
    # widths of the columns: labels, then slots
    labels = [t.xlabel] + [r.label for r in t.signs] + ([t.var.label] if t.var else [])
    col0 = max(measure(s, size)[0] for s in labels) + 2 * PAD_X
    widths = [0.0] * slots
    line_h = measure("0", size)[1]
    for j in range(slots):
        cands = [measure("0", size)[0]]
        if j % 2 == 0:
            cands.append(measure(t.xs[j // 2], size)[0])
            if t.var:
                v = t.var.values[j // 2]
                if "||" in v:
                    a, c = v.split("||", 1)
                    cands.append(measure(a or "0", size)[0] + measure(c or "0", size)[0] + 24)
                elif v:
                    cands.append(measure(v, size)[0])
        else:
            cands.append(70 if t.var else 40)
        widths[j] = max(cands) + 2 * PAD_X
    xs = [t.x + col0]
    for w in widths:
        xs.append(xs[-1] + w)
    right = xs[-1]
    rows_h = [line_h + 2 * PAD_Y] * (1 + len(t.signs))
    if t.var:
        rows_h.append(2 * line_h + 4 * PAD_Y + 10)
    ys = [t.y]
    for h in rows_h:
        ys.append(ys[-1] + h)

    def cx(j):  # center of slot j
        return (xs[j] + xs[j + 1]) / 2

    for i in range(len(rows_h)):
        top, bot = ys[i], ys[i + 1]
        r = f"r{i}"
        items = [
            line(t.x, bot, right, bot),
            line(t.x, top, t.x, bot),
            line(right, top, right, bot),
            line(xs[0], top, xs[0], bot),
        ]
        if i == 0:
            items.append(line(t.x, top, right, top))
        else:  # double bars of forbidden values
            for j in range(0, slots, 2):
                marks = [row.signs[j] for row in t.signs]
                if "||" in marks or (t.var and "||" in t.var.values[j // 2]):
                    items += [
                        line(cx(j) - 3, top, cx(j) - 3, bot),
                        line(cx(j) + 3, top, cx(j) + 3, bot),
                    ]
        gid = b.group(r, items, r)
        b.needs[r] = [gid]
        label = labels[i]
        b.text(f"{r}c0", label, (t.x + xs[0]) / 2, (top + bot) / 2, size, 480, r, f"{r}c0")
        b.needs[f"{r}c0"] = [gid]
        for j in range(slots):
            c = f"{r}c{j + 1}"
            b.part(c)
            b.needs[c] = [gid]
            if i == 0:
                if j % 2 == 0:
                    b.text(c, t.xs[j // 2], cx(j), (top + bot) / 2, size, 480, r, c)
            elif i <= len(t.signs):
                mark = t.signs[i - 1].signs[j]
                if mark in sign_txt and sign_txt[mark]:
                    b.text(c, sign_txt[mark], cx(j), (top + bot) / 2, size, 480, r, c)
            else:
                _var_cell(b, t, j, trend, cx, xs, top, bot, line_h, size, r, c)
    return b


def _var_cell(b, t, j, trend, cx, xs, top, bot, line_h, size, r, c) -> None:
    n = len(t.xs)
    hi_y, lo_y = top + PAD_Y + line_h / 2, bot - PAD_Y - line_h / 2
    if j % 2:  # arrow on the interval
        k = j // 2
        up = trend[k] == "up"
        x1, x2 = xs[j] + 8, xs[j + 1] - 8
        y_lo, y_hi = bot - PAD_Y - 6, top + PAD_Y + 6
        y1, y2 = (y_lo, y_hi) if up else (y_hi, y_lo)
        el = {
            "type": "arrow",
            "id": b.pid(c),
            "x1": round(x1, 2),
            "y1": round(y1, 2),
            "x2": round(x2, 2),
            "y2": round(y2, 2),
            "width": 2.5,
        }
        b.add(el, (x1, min(y1, y2), x2, max(y1, y2)), r, c)
        return
    k = j // 2
    v = t.var.values[k]
    if not v:
        return
    inc = trend[k - 1] if k > 0 else None
    out = trend[k] if k < n - 1 else None

    def high(i_, o_):
        return i_ == "up" or (i_ is None and o_ == "down")

    if "||" in v:
        a, cc = v.split("||", 1)
        if a:
            ya = hi_y if inc == "up" else lo_y
            b.text(c + "l", a, xs[j] + (cx(j) - 3 - xs[j]) / 2, ya, size, 480, r, c)
        if cc:
            yc = hi_y if out == "down" else lo_y
            b.text(c, cc, cx(j) + 3 + (xs[j + 1] - cx(j) - 3) / 2, yc, size, 480, r, c)
        return
    y = hi_y if high(inc, out) else lo_y
    b.text(c, v, cx(j), y, size, 480, r, c)


def _grid(b: Built, t: Table, path: str) -> Built:
    if not t.rows:
        raise SymbolError(f"{path}.rows", "a grid needs rows")
    ncols = len(t.rows[0].cells)
    for i, row in enumerate(t.rows):
        if len(row.cells) != ncols:
            raise SymbolError(f"{path}.rows[{i}].cells", f"{ncols} cells expected")
    if t.head and len(t.head) != ncols + 1:
        raise SymbolError(f"{path}.head", f"{ncols + 1} headers expected (corner + columns)")
    table = [[r.label, *r.cells] for r in t.rows]
    head = list(t.head) if t.head else None
    if t.total:
        nums = []
        for i, row in enumerate(t.rows):
            vals = [number(c) for c in row.cells]
            if any(v is None for v in vals):
                bad = vals.index(None)
                raise SymbolError(f"{path}.rows[{i}].cells[{bad}]", "Total needs numbers only")
            nums.append(vals)
        for i, row in enumerate(table):
            row.append(fmt(sum(nums[i])))
        table.append(
            [
                "Total",
                *[fmt(sum(r[j] for r in nums)) for j in range(ncols)],
                fmt(sum(map(sum, nums))),
            ]
        )
        if head:
            head.append("Total")
    grid = ([head] if head else []) + table
    size = t.size
    cols = len(grid[0])
    widths = [
        max(measure(row[j], size)[0] for row in grid if row[j]) + 2 * PAD_X for j in range(cols)
    ]
    heights = [max(measure(c, size)[1] for c in row if c) + 2 * PAD_Y for row in grid]
    xs = [t.x]
    for w in widths:
        xs.append(xs[-1] + w)
    ys = [t.y]
    for h in heights:
        ys.append(ys[-1] + h)
    for i, row in enumerate(grid):
        top, bot = ys[i], ys[i + 1]
        r = f"r{i}"
        items = [line(t.x, bot, xs[-1], bot)] + [line(x, top, x, bot) for x in xs]
        if i == 0:
            items.append(line(t.x, top, xs[-1], top))
        gid = b.group(r, items, r)
        b.needs[r] = [gid]
        for j, cell in enumerate(row):
            c = f"{r}c{j}"
            b.part(c)
            b.needs[c] = [gid]
            if cell:
                b.text(c, cell, (xs[j] + xs[j + 1]) / 2, (top + bot) / 2, size, 480, r, c)
    return b


# --- Trees and graphs ----------------------------------------------------------------------

SYMBOL_SLOT = (64.0, 84.0)


def _node_size(node, kind: str, size: str) -> tuple[float, float]:
    if node.symbol:
        w, h = SYMBOL_SLOT
        if node.label:
            lw, lh = measure(node.label, size, 200)
            return max(w, lw), h + lh
        return w, h
    if node.label is None:
        return 12.0, 12.0
    w, h = measure(node.label, size, 220)
    if kind == "hierarchy":
        return w + 2 * PAD_X, h + 2 * PAD_Y
    return w, h


def _draw_node(b: Built, node, kind, size, box, parts) -> None:
    x0, y0, w, h = box
    cx = x0 + w / 2
    if node.symbol:
        use = {
            "type": "use",
            "id": b.pid(f"{node.id}_s"),
            "symbol": node.symbol,
            "x": round(cx, 2),
            "y": round(y0 + SYMBOL_SLOT[1] - 4, 2),
            "scale": 0.7,
        }
        b.add(use, (cx - 30, y0, cx + 30, y0 + SYMBOL_SLOT[1]), *parts)
        if node.label:
            lw, lh = measure(node.label, size, 200)
            b.text(node.id, node.label, cx, y0 + SYMBOL_SLOT[1] + lh / 2, size, 200, *parts)
        return
    if node.label is None:
        dot = {
            "type": "point",
            "id": b.pid(node.id),
            "x": round(cx, 2),
            "y": round(y0 + h / 2, 2),
            "r": 5,
        }
        b.add(dot, (cx - 5, y0, cx + 5, y0 + h), *parts)
        return
    if kind == "hierarchy":
        b.group(
            f"{node.id}_b",
            [
                {
                    "type": "rect",
                    "x": round(x0, 2),
                    "y": round(y0, 2),
                    "w": round(w, 2),
                    "h": round(h, 2),
                    "rx": 10,
                    "width": 2.5,
                }
            ],
            *parts,
        )
        b.text(node.id, node.label, cx, y0 + h / 2, size, 220, *parts)
    else:
        b.text(node.id, node.label, cx, y0 + h / 2, size, 220, *parts)


def build_tree(t: Tree, path: str) -> Built:
    b = Built(t.id, color=t.color, path=path)
    if t.kind == "network":
        return _network(b, t, path)
    if t.kind == "graph":
        return _graph(b, t, path)
    nodes = {n.id: n for n in t.nodes}
    if len(nodes) != len(t.nodes):
        raise SymbolError(f"{path}.nodes", "node ids must be unique")
    if not nodes:
        raise SymbolError(f"{path}.nodes", "give the nodes")
    children: dict[str | None, list[str]] = {}
    for i, n in enumerate(t.nodes):
        if n.parent is not None and n.parent not in nodes:
            raise SymbolError(f"{path}.nodes[{i}].parent", f"unknown node {n.parent!r}")
        children.setdefault(n.parent, []).append(n.id)
    roots = children.get(None, [])
    if len(roots) != 1:
        raise SymbolError(f"{path}.nodes", f"a tree has one root (no parent), found {len(roots)}")
    if t.kind == "probability":
        for pid, kids in children.items():
            if pid is None:
                continue
            ps = [nodes[k].p for k in kids]
            vals = [number(p) for p in ps]
            if any(p is None for p in ps):
                bad = kids[ps.index(None)]
                raise SymbolError(f"{path}.nodes", f"branch to {bad!r} needs its probability `p`")
            if all(v is not None for v in vals) and abs(sum(vals) - 1) > 1e-6:
                raise SymbolError(
                    f"{path}.nodes",
                    f"the branches from {pid!r} sum to {fmt(sum(vals))}, not 1",
                )
    # depth (and cycle check)
    depth: dict[str, int] = {}
    order: list[str] = []

    def walk(nid: str, d: int) -> None:
        if nid in depth:
            raise SymbolError(f"{path}.nodes", "the parents make a cycle")
        depth[nid] = d
        order.append(nid)
        for k in children.get(nid, []):
            walk(k, d + 1)

    walk(roots[0], 0)
    if len(depth) != len(nodes):
        raise SymbolError(f"{path}.nodes", "every node must hang from the root")
    size = t.size
    sizes = {nid: _node_size(nodes[nid], t.kind, size) for nid in nodes}
    down = t.dir == "down"
    levels = max(depth.values()) + 1
    # main axis: level positions; cross axis: leaves in slots
    main_ext = [0.0] * levels
    for nid, d in depth.items():
        w, h = sizes[nid]
        main_ext[d] = max(main_ext[d], h if down else w)
    gap = t.gap
    if t.kind == "probability":
        widest = max((measure(n.p, size)[0] for n in t.nodes if n.p), default=0)
        gap = max(gap, widest + 60) if not down else max(gap, measure("0", size)[1] * 2 + 40)
    main_pos = [0.0]
    for d in range(1, levels):
        main_pos.append(main_pos[-1] + main_ext[d - 1] + gap)
    leaves = [nid for nid in order if not children.get(nid)]
    slot = max((sizes[n][0] if down else sizes[n][1]) for n in leaves) + (28 if down else 22)
    if t.kind == "probability":  # room for the labels of two neighbouring branches
        lab = [measure(n.p, size) for n in t.nodes if n.p]
        slot += max((w for w, _ in lab), default=0) if down else max((h for _, h in lab), default=0)
    cross: dict[str, float] = {}
    for k, nid in enumerate(leaves):
        cross[nid] = k * slot + slot / 2

    def place(nid: str) -> float:
        kids = children.get(nid, [])
        if kids:
            cs = [place(k) for k in kids]
            cross[nid] = (cs[0] + cs[-1]) / 2
        return cross[nid]

    place(roots[0])
    boxes = {}
    for nid in nodes:
        w, h = sizes[nid]
        d = depth[nid]
        if down:
            cxy = (t.x + cross[nid], t.y + main_pos[d] + main_ext[d] / 2)
        else:
            cxy = (t.x + main_pos[d] + main_ext[d] / 2, t.y + cross[nid])
        boxes[nid] = (cxy[0] - w / 2, cxy[1] - h / 2, w, h)
    # parts in depth-first order: node, its edge and label; paths to leaves
    path_of: dict[str, list[str]] = {}
    for nid in order:
        n = nodes[nid]
        parts = [nid]
        x0, y0, w, h = boxes[nid]
        if n.parent is not None:
            px0, py0, pw, ph = boxes[n.parent]
            if down:
                x1, y1, x2, y2 = px0 + pw / 2, py0 + ph + 6, x0 + w / 2, y0 - 6
            else:
                x1, y1, x2, y2 = px0 + pw + 8, py0 + ph / 2, x0 - 8, y0 + h / 2
            eid = b.group(f"{nid}_e", [line(x1, y1, x2, y2, 2.5)], *parts)
            if n.p:
                lw, lh = measure(n.p, size)
                L = math.hypot(x2 - x1, y2 - y1) or 1
                ux, uy = (x2 - x1) / L, (y2 - y1) / L
                off = label_offset(lw, lh, ux, uy)
                nx, ny = -uy, ux
                # above the branch (right) / outside (down)
                if down:
                    sgn = -1 if x2 < x1 - 0.5 else 1
                    if ny * 0 + nx * sgn < 0:
                        nx, ny = -nx, -ny
                else:
                    sgn = -1 if y2 <= y1 + 0.5 else 1
                    if ny * sgn < 0:
                        nx, ny = -nx, -ny
                mx, my = (x1 + x2) / 2 + nx * off, (y1 + y2) / 2 + ny * off
                b.text(f"{nid}_p", n.p, mx, my, size, 480, *parts)
            path_of[nid] = (
                path_of[n.parent] + [eid, b.pid(f"{nid}_p")] if n.p else path_of[n.parent] + [eid]
            )
        else:
            path_of[nid] = []
        _draw_node(b, n, t.kind, size, boxes[nid], parts)
        if n.result:
            rw, rh = measure(n.result, size, 300)
            if down:
                b.text(f"{nid}_r", n.result, x0 + w / 2, y0 + h + 14 + rh / 2, size, 300, *parts)
            else:
                b.text(f"{nid}_r", n.result, x0 + w + 30 + rw / 2, y0 + h / 2, size, 300, *parts)
        if n.parent is not None:
            b.needs[nid] = []
    for nid in leaves:
        if path_of.get(nid):
            b.parts[f"to_{nid}"] = [i for i in path_of[nid] if i in b.boxes]
    return b


def _graph(b: Built, t: Tree, path: str) -> Built:
    nodes = t.nodes
    ids = [n.id for n in nodes]
    if len(set(ids)) != len(ids) or len(ids) < 2:
        raise SymbolError(f"{path}.nodes", "a graph needs at least two vertices with unique ids")
    size = t.size
    rad = {}
    for n in nodes:
        w, h = measure(n.label or n.id, size, 160)
        rad[n.id] = max(22.0, math.hypot(w, h) / 2 + 4)
    k = len(nodes)
    rmax = max(rad.values())
    R = max(110.0, (2 * rmax + t.gap * 0.6) * k / (2 * math.pi))
    cx0, cy0 = t.x + R + rmax + 60, t.y + R + rmax + 40
    pos = {}
    for i, n in enumerate(nodes):
        a = -math.pi / 2 + 2 * math.pi * i / k
        pos[n.id] = (cx0 + R * math.cos(a), cy0 + R * math.sin(a))
    for n in nodes:
        x, y = pos[n.id]
        r = rad[n.id]
        b.group(
            f"{n.id}_c",
            [
                {
                    "type": "circle",
                    "cx": round(x, 2),
                    "cy": round(y, 2),
                    "r": round(r, 2),
                    "width": 2.5,
                }
            ],
            n.id,
        )
        b.text(n.id, n.label or n.id, x, y, size, 160, n.id)
    for i, e in enumerate(t.edges):
        if e.a not in pos or e.b not in pos:
            raise SymbolError(f"{path}.edges[{i}]", "unknown vertex")
        (xa, ya), (xb, yb) = pos[e.a], pos[e.b]
        L = math.hypot(xb - xa, yb - ya) or 1
        ux, uy = (xb - xa) / L, (yb - ya) / L
        ra, rb = rad[e.a] + 6, rad[e.b] + 6
        x1, y1, x2, y2 = xa + ux * ra, ya + uy * ra, xb - ux * rb, yb - uy * rb
        part = f"e{i}"
        el = {
            "type": "arrow" if t.directed else "line",
            "id": b.pid(part),
            "x1": round(x1, 2),
            "y1": round(y1, 2),
            "x2": round(x2, 2),
            "y2": round(y2, 2),
            "width": 2.5,
        }
        b.add(el, (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)), part)
        b.needs[part] = [b.pid(f"{e.a}_c"), b.pid(f"{e.b}_c")]
        if e.label:
            lw, lh = measure(e.label, size)
            off = label_offset(lw, lh, ux, uy)
            nx, ny = -uy, ux
            mx, my = (x1 + x2) / 2, (y1 + y2) / 2
            if (mx - cx0) * nx + (my - cy0) * ny < 0:  # outwards from the center
                nx, ny = -nx, -ny
            b.text(f"{part}_w", e.label, mx + nx * off, my + ny * off, size, 480, part)
    return b


def _network(b: Built, t: Tree, path: str) -> Built:
    if len(t.layers) < 2:
        raise SymbolError(f"{path}.layers", "a network needs at least two layers")
    r, dy, gap = 14.0, 44.0, max(t.gap, 140)
    top = t.y + 10
    tallest = max(t.layers) * dy
    centers = []
    for k, m in enumerate(t.layers):
        x = t.x + 30 + k * gap
        y0 = top + (tallest - m * dy) / 2 + dy / 2
        centers.append([(x, y0 + i * dy) for i in range(m)])
    for k, layer in enumerate(centers):
        part = f"l{k}"
        if k:
            links = []
            for xa, ya in centers[k - 1]:
                for xb, yb in layer:
                    L = math.hypot(xb - xa, yb - ya)
                    ux, uy = (xb - xa) / L, (yb - ya) / L
                    links.append(
                        line(
                            xa + ux * (r + 4),
                            ya + uy * (r + 4),
                            xb - ux * (r + 4),
                            yb - uy * (r + 4),
                            1.5,
                        )
                    )
            for c, chunk in enumerate(_chunks(links)):
                b.group(f"{part}_w{c}", chunk, part)
        fill = PASTEL[0] if k == 0 else (PASTEL[2] if k == len(centers) - 1 else PASTEL[1])
        b.group(
            part,
            [
                {
                    "type": "circle",
                    "cx": round(x, 2),
                    "cy": round(y, 2),
                    "r": r,
                    "width": 2.5,
                    "fill": fill,
                    "fill_opacity": 0.35,
                }
                for x, y in layer
            ],
            part,
        )
        if k < len(t.layer_labels):
            lw, lh = measure(t.layer_labels[k], t.size, 160)
            b.text(
                f"{part}_t",
                t.layer_labels[k],
                layer[0][0],
                top + tallest + 14 + lh / 2,
                t.size,
                160,
                part,
            )
    return b


# --- Flows ----------------------------------------------------------------------------------

ACTANTS = {
    "destinateur": (0, 0, "Destinateur"),
    "objet": (0, 1, "Objet"),
    "destinataire": (0, 2, "Destinataire"),
    "adjuvant": (1, 0, "Adjuvant"),
    "sujet": (1, 1, "Sujet"),
    "opposant": (1, 2, "Opposant"),
}
ACTANT_ARROWS = (
    ("destinateur", "objet"),
    ("objet", "destinataire"),
    ("sujet", "objet"),
    ("adjuvant", "sujet"),
    ("opposant", "sujet"),
)


def _shape_size(shape: str, w: float, h: float) -> tuple[float, float]:
    if shape == "diamond":
        return (w / 2 + 6) * 2.1 * 2, (h / 2 + 6) * 2.1 * 2
    if shape == "oval":
        return (w / 2 + 8) * 1.45 * 2, (h / 2 + 8) * 1.45 * 2
    if shape == "parallelogram":
        return w + 2 * PAD_X + (h + 2 * PAD_Y), h + 2 * PAD_Y + 8
    return w + 2 * PAD_X + 8, h + 2 * PAD_Y + 8


def _shape(shape: str, cx: float, cy: float, w: float, h: float, fill) -> dict:
    hw, hh = w / 2, h / 2
    base = {"width": 2.5}
    if fill:
        base.update(fill=fill, fill_opacity=0.25)
    if shape in ("rect", "round"):
        return {
            "type": "rect",
            "x": round(cx - hw, 2),
            "y": round(cy - hh, 2),
            "w": round(w, 2),
            "h": round(h, 2),
            "rx": 12 if shape == "round" else 0,
            **base,
        }
    if shape == "oval":
        return {
            "type": "ellipse",
            "cx": round(cx, 2),
            "cy": round(cy, 2),
            "rx": round(hw, 2),
            "ry": round(hh, 2),
            **base,
        }
    if shape == "diamond":
        pts = [(cx, cy - hh), (cx + hw, cy), (cx, cy + hh), (cx - hw, cy)]
    else:
        s = hh
        pts = [
            (cx - hw + s, cy - hh),
            (cx + hw, cy - hh),
            (cx + hw - s, cy + hh),
            (cx - hw, cy + hh),
        ]
    return {"type": "polygon", "points": [[round(x, 2), round(y, 2)] for x, y in pts], **base}


def _exit(shape: str, hw: float, hh: float, ux: float, uy: float) -> float:
    """Distance from the center to the border of a shape along a unit direction."""
    ax, ay = abs(ux) or 1e-9, abs(uy) or 1e-9
    if shape == "diamond":
        return 1 / (ax / hw + ay / hh)
    if shape == "oval":
        return 1 / math.sqrt((ax / hw) ** 2 + (ay / hh) ** 2)
    return min(hw / ax, hh / ay)


PAIR_GAP = 12.0  # px: half the gap between the two arrows of a loop (there and back)


def build_flow(f: Flow, path: str) -> Built:
    b = Built(f.id, color=f.color, path=path)
    boxes = list(f.boxes)
    arrows = list(f.arrows)
    ids = [x.id for x in boxes]
    if len(set(ids)) != len(ids):
        raise SymbolError(f"{path}.boxes", "box ids must be unique")
    if f.preset == "pyramide":
        return _pyramid(b, f)
    texts = {x.id: x.text for x in boxes}
    if f.preset == "actantiel":
        for i, x in enumerate(boxes):
            if x.id not in ACTANTS:
                raise SymbolError(f"{path}.boxes[{i}].id", f"choose one of {list(ACTANTS)}")
            texts[x.id] = f"{ACTANTS[x.id][2]} : {x.text}"
        if not arrows:
            arrows = [
                SimpleNamespace(a=a, b=c, label=None, dash=False)
                for a, c in ACTANT_ARROWS
                if a in texts and c in texts
            ]
    for i, a in enumerate(arrows):
        for end in (a.a, a.b):
            if end not in texts:
                raise SymbolError(f"{path}.arrows[{i}]", f"unknown box {end!r}")
    size = f.size
    dims = {}
    for x in boxes:
        tw, th = measure(texts[x.id], size, f.box_w)
        dims[x.id] = (tw, th, *_shape_size(x.shape, tw, th))
    # grid position of each box
    pos: dict[str, tuple[float, float]] = {}
    if f.preset == "actantiel":
        pos = {x.id: (ACTANTS[x.id][0], ACTANTS[x.id][1]) for x in boxes}
    elif all(x.row is not None and x.col is not None for x in boxes):
        pos = {x.id: (x.row, x.col) for x in boxes}
        if len(set(pos.values())) != len(pos):
            raise SymbolError(f"{path}.boxes", "two boxes share a row and a column")
    else:
        layer = {i: 0 for i in ids}
        for _ in range(len(ids)):
            changed = False
            for a in arrows:
                if layer[a.b] < layer[a.a] + 1 and layer[a.a] + 1 < len(ids):
                    layer[a.b] = layer[a.a] + 1
                    changed = True
            if not changed:
                break
        per: dict[int, list[str]] = {}
        for i in ids:
            per.setdefault(layer[i], []).append(i)
        widest = max(len(v) for v in per.values())
        for lv, members in per.items():
            off = (widest - len(members)) / 2
            for k, i in enumerate(members):
                pos[i] = (lv, k + off) if f.dir == "down" else (k + off, lv)
    cell_w = max(d[2] for d in dims.values()) + f.gap
    cell_h = max(d[3] for d in dims.values()) + f.gap * 0.8
    labels = [measure(a.label, size) for a in arrows if a.label]
    if labels:  # room for the verbs on the arrows between two layers
        if f.dir == "down" or f.preset == "actantiel":
            cell_h += max(h for _, h in labels) + 16
        if f.dir == "right" or f.preset == "actantiel":
            cell_w += max(w for w, _ in labels) * 0.5
    min_r = min(p[0] for p in pos.values())
    min_c = min(p[1] for p in pos.values())
    centers = {}
    for x in boxes:
        r, c = pos[x.id]
        centers[x.id] = (
            f.x + (c - min_c) * cell_w + cell_w / 2 - f.gap / 2,
            f.y + (r - min_r) * cell_h + cell_h / 2 - f.gap * 0.4,
        )
    shapes = {x.id: x.shape for x in boxes}
    taken = []  # boxes and labels already placed (x0, y0, x1, y1)
    for x in boxes:
        cx, cy = centers[x.id]
        w, h = dims[x.id][2:]
        taken.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2))
    for x in boxes:
        cx, cy = centers[x.id]
        tw, th, w, h = dims[x.id]
        b.group(f"{x.id}_b", [_shape(x.shape, cx, cy, w, h, x.fill)], x.id)
        b.text(x.id, texts[x.id], cx, cy, size, f.box_w, x.id)
    for k, a in enumerate(arrows):
        (xa, ya), (xb, yb) = centers[a.a], centers[a.b]
        L = math.hypot(xb - xa, yb - ya) or 1
        ux, uy = (xb - xa) / L, (yb - ya) / L
        da = _exit(shapes[a.a], dims[a.a][2] / 2, dims[a.a][3] / 2, ux, uy) + 10
        db = _exit(shapes[a.b], dims[a.b][2] / 2, dims[a.b][3] / 2, ux, uy) + 10
        x1, y1, x2, y2 = xa + ux * da, ya + uy * da, xb - ux * db, yb - uy * db
        if any(o.a == a.b and o.b == a.a for o in arrows):
            # M5: a loop (there and back): each arrow beside the other, not on top of it
            sx, sy = -uy * PAIR_GAP, ux * PAIR_GAP
            x1, y1, x2, y2 = x1 + sx, y1 + sy, x2 + sx, y2 + sy
        part = f"a{k}"
        el = {
            "type": "arrow",
            "id": b.pid(part),
            "x1": round(x1, 2),
            "y1": round(y1, 2),
            "x2": round(x2, 2),
            "y2": round(y2, 2),
            "width": 2.5,
        }
        if a.dash:
            el["dash"] = True
        b.add(el, (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2)), part)
        b.needs[part] = [b.pid(f"{a.a}_b"), b.pid(f"{a.b}_b")]
        if a.label:
            lw, lh = measure(a.label, size)
            off = label_offset(lw, lh, ux, uy)
            nx, ny = -uy, ux
            if nx < -1e-9 or (abs(nx) < 1e-9 and ny > 0):
                nx, ny = -nx, -ny  # to the right of a vertical arrow, above a horizontal one
            if abs(uy) < 1e-9:
                nx, ny = 0, -1
            # first spot along the arrow, on either side, that touches no box nor label
            spots = [(tt, sg) for tt in (0.5, 0.6, 0.4, 0.7, 0.3) for sg in (1, -1)]
            best = None
            for tt, sg in spots:
                mx = x1 + (x2 - x1) * tt + sg * nx * off
                my = y1 + (y2 - y1) * tt + sg * ny * off
                r = (mx - lw / 2 - 6, my - lh / 2 - 6, mx + lw / 2 + 6, my + lh / 2 + 6)
                if not any(_hit(r, o) for o in taken):
                    best = (mx, my, r)
                    break
            mx, my, r = best or ((x1 + x2) / 2 + nx * off, (y1 + y2) / 2 + ny * off, None)
            if r:
                taken.append(r)
            b.text(f"{part}_t", a.label, mx, my, size, 480, part)
    return b


def _hit(a, b) -> bool:
    return a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]


def _pyramid(b: Built, f: Flow) -> Built:
    """Floors stacked from the top, each wider by the same step (a truncated pyramid)."""
    size = f.size
    meas = [measure(x.text, size, f.box_w) for x in f.boxes]
    fh = max(h for _, h in meas) + 2 * PAD_Y + 12
    gap, step = 10.0, 0.45 * (max(h for _, h in meas) + 2 * PAD_Y + 12)
    slope = step / fh  # half-width gained per pixel down
    # half-width at the top of floor k: a0 + k * (fh + gap) * slope, enough for its text
    a0 = max(w / 2 + 14 - k * (fh + gap) * slope for k, (w, _) in enumerate(meas))
    a0 = max(a0, 24)
    n = len(f.boxes)
    half_max = a0 + (n * fh + (n - 1) * gap) * slope
    cx = f.x + half_max
    for k, x in enumerate(f.boxes):
        y0 = f.y + k * (fh + gap)
        w0 = a0 + k * (fh + gap) * slope
        w1 = w0 + fh * slope
        pts = [(cx - w0, y0), (cx + w0, y0), (cx + w1, y0 + fh), (cx - w1, y0 + fh)]
        fill = x.fill or PASTEL[k % len(PASTEL)]
        b.group(
            f"{x.id}_b",
            [
                {
                    "type": "polygon",
                    "points": [[round(px, 2), round(py, 2)] for px, py in pts],
                    "width": 2.5,
                    "fill": fill,
                }
            ],
            x.id,
        )
        b.text(x.id, x.text, cx, y0 + fh / 2, size, f.box_w, x.id)
    return b


# --- Timelines -------------------------------------------------------------------------------


def _roman(n: int) -> str:
    vals = (
        (1000, "M"),
        (900, "CM"),
        (500, "D"),
        (400, "CD"),
        (100, "C"),
        (90, "XC"),
        (50, "L"),
        (40, "XL"),
        (10, "X"),
        (9, "IX"),
        (5, "V"),
        (4, "IV"),
        (1, "I"),
    )
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def _tick_label(v: float, unit: str) -> str:
    if unit == "century":
        c = int(v // 100) + 1
        return f"{_roman(c)}e s." if c > 0 else f"{_roman(1 - c)}e s. av."
    return fmt(v)


def build_timeline(t: Timeline, path: str) -> Built:
    b = Built(t.id, color=t.color, path=path)
    if not t.start < t.end:
        raise SymbolError(f"{path}.end", "end must be after start")
    breaks = sorted(t.breaks)
    for i, (a, c) in enumerate(breaks):
        if not t.start < a < c < t.end:
            raise SymbolError(f"{path}.breaks[{i}]", "a break must lie strictly inside the axis")
    gap_px = 34.0
    kept = (t.end - t.start) - sum(c - a for a, c in breaks)
    size = t.size
    reg_labels = [r.label for r in t.registers] or [""]
    col = max((measure(s, size, 220)[0] for s in reg_labels if s), default=0)
    col = col + 24 if col else 0
    ax0 = t.x + col
    k = (t.w - gap_px * len(breaks)) / kept

    def X(d: float, where: str) -> float:
        if not t.start <= d <= t.end:
            raise SymbolError(
                where, f"date {fmt(d)} is out of the axis [{fmt(t.start)}, {fmt(t.end)}]"
            )
        off = d - t.start
        n = 0
        for a, c in breaks:
            if a < d < c:
                raise SymbolError(where, f"date {fmt(d)} is inside the cut [{fmt(a)}, {fmt(c)}]")
            if d >= c:
                off -= c - a
                n += 1
        return ax0 + off * k + gap_px * n

    lanes = max(1, len(t.registers))
    for i, e in enumerate(t.events):
        if e.lane >= lanes:
            raise SymbolError(f"{path}.events[{i}].lane", "no such register")
        X(e.date, f"{path}.events[{i}].date")
    for i, p in enumerate(t.periods):
        if p.lane >= lanes:
            raise SymbolError(f"{path}.periods[{i}].lane", "no such register")
        if not p.start < p.end:
            raise SymbolError(f"{path}.periods[{i}]", "a period ends after it starts")
        X(p.start, f"{path}.periods[{i}].start")
        X(p.end, f"{path}.periods[{i}].end")
    # items of each register placed in sub-rows without horizontal collisions
    line_h = measure("0", size)[1]
    sym_h = SYMBOL_SLOT[1]
    rows_of: list[list[list[tuple[float, float]]]] = [[] for _ in range(lanes)]
    placed = []  # (kind, item, lane, subrow, x1, x2, height)
    items = [("p", p, X(p.start, ""), X(p.end, "")) for p in t.periods]
    for e in t.events:
        w = measure(e.label, size, 220)[0]
        xe = X(e.date, "")
        items.append(("e", e, xe - w / 2, xe + w / 2))
    for kind, it, x1, x2 in sorted(items, key=lambda q: (q[0] != "p", q[2])):
        if kind == "p":
            w = measure(it.label, size, 480)[0]
            h = measure(it.label, size, 480)[1]
            if w + 12 > x2 - x1:  # label wider than its bar: written above it
                c = (x1 + x2) / 2
                span = (min(x1, c - w / 2), max(x2, c + w / 2))
                height = 22 + h + 6
            else:
                span, height = (x1, x2), h + 14
        else:
            span = (x1, x2)
            h = measure(it.label, size, 220)[1]
            height = h + 26 + (sym_h + 6 if it.symbol else 0)
        rows = rows_of[it.lane]
        for si, row in enumerate(rows):  # noqa: B007 (si used after the loop)
            if all(span[1] + 14 < a or span[0] > c + 14 for a, c in row):
                row.append(span)
                break
        else:
            rows.append([span])
            si = len(rows) - 1
        placed.append((kind, it, it.lane, si, x1, x2, height))
    sub_h: list[list[float]] = [[0.0] * len(r) for r in rows_of]
    for _kind, _it, lane, si, *_r, height in placed:
        sub_h[lane][si] = max(sub_h[lane][si], height)
    lane_h = [sum(h) + 16 * len(h) + 10 for h in sub_h]
    lane_h = [max(h, line_h + 24) for h in lane_h]
    tops = [t.y]
    for h in lane_h:
        tops.append(tops[-1] + h)
    axis_y = tops[-1] + 6
    colors = [(r.color or PALETTE[i % len(PALETTE)]) for i, r in enumerate(t.registers)]
    colors = colors or [PALETTE[0]]
    # axis: segments, ticks, zigzags, labels
    segs, pts = [], [t.start]
    for a, c in breaks:
        pts += [a, c]
    pts.append(t.end)
    items_axis = []
    for i in range(0, len(pts), 2):
        xa, xb = X(pts[i], path), X(pts[i + 1], path)
        segs.append((xa, xb))
        if i + 2 < len(pts):
            z0 = xb
            items_axis.append(
                {
                    "type": "polygon",
                    "closed": False,
                    "width": 2.5,
                    "points": [
                        [round(z0, 2), axis_y],
                        [round(z0 + 8, 2), axis_y - 9],
                        [round(z0 + 17, 2), axis_y + 9],
                        [round(z0 + 26, 2), axis_y - 9],
                        [round(z0 + gap_px, 2), axis_y],
                    ],
                }
            )
    for xa, xb in segs[:-1]:
        items_axis.append(line(xa, axis_y, xb, axis_y, 3))
    ticks = []
    v = math.ceil(t.start / t.step - 1e-9) * t.step
    while v <= t.end + 1e-9:
        if not any(a < v < c for a, c in breaks):
            ticks.append(v)
        v += t.step
    if len(ticks) > 26:
        raise SymbolError(f"{path}.step", f"{len(ticks)} ticks: take a larger step")
    for v in ticks:
        x = X(v, path)
        items_axis.append(line(x, axis_y - 7, x, axis_y + 7, 2))
    b.group("axis", items_axis, "axis")
    xa, xb = segs[-1]
    arrow = {
        "type": "arrow",
        "id": b.pid("axis_a"),
        "x1": round(xa, 2),
        "y1": axis_y,
        "x2": round(xb + 30, 2),
        "y2": axis_y,
        "width": 3,
    }
    b.add(arrow, (xa, axis_y - 6, xb + 30, axis_y + 6), "axis")
    # tick labels: every other one if they would touch
    labels = [(_tick_label(v, t.unit), X(v, path)) for v in ticks]
    widest = max(measure(s, size)[0] for s, _ in labels)
    spacing = min((labels[i + 1][1] - labels[i][1] for i in range(len(labels) - 1)), default=1e9)
    every = 1 if widest + 8 < spacing else (2 if widest + 8 < 2 * spacing else 3)
    for i, (s, x) in enumerate(labels):
        if i % every == 0:
            b.text(f"axis_t{i}", s, x, axis_y + 17 + line_h / 2, size, 480, "axis")
    # registers
    for i, r in enumerate(t.registers):
        top, bot = tops[i], tops[i + 1]
        b.text(f"reg{i}", r.label, t.x + (col - 24) / 2, (top + bot) / 2, size, 220, f"reg{i}")
        if i:
            b.group(f"reg{i}_l", [line(ax0, top, ax0 + t.w, top, 1.5, dash=True)], f"reg{i}")
    for kind, it, lane, si, x1, x2, _height in placed:
        base = tops[lane] + 10 + sum(sub_h[lane][:si]) + 16 * si  # top of the sub-row
        bottom = base + sub_h[lane][si]
        color = colors[lane]
        if kind == "p":
            w, h = measure(it.label, size, 480)
            bar_h = h + 14 if w + 12 <= x2 - x1 else 14
            y0 = bottom - bar_h
            b.group(
                f"{it.id}_b",
                [
                    {
                        "type": "rect",
                        "x": round(x1, 2),
                        "y": round(y0, 2),
                        "w": round(x2 - x1, 2),
                        "h": round(bar_h, 2),
                        "rx": 6,
                        "width": 2,
                        "color": color,
                        "fill": PASTEL[lane % len(PASTEL)],
                    }
                ],
                it.id,
            )
            if w + 12 <= x2 - x1:
                b.text(it.id, it.label, (x1 + x2) / 2, y0 + bar_h / 2, size, 480, it.id)
            else:
                b.text(it.id, it.label, (x1 + x2) / 2, y0 - 8 - h / 2, size, 480, it.id)
        else:
            xe = X(it.date, "")
            w, h = measure(it.label, size, 220)
            b.group(
                f"{it.id}_d",
                [
                    {
                        "type": "circle",
                        "cx": round(xe, 2),
                        "cy": round(bottom - 7, 2),
                        "r": 6,
                        "width": 2,
                        "color": color,
                        "fill": color,
                    }
                ],
                it.id,
            )
            b.text(it.id, it.label, xe, bottom - 22 - h / 2, size, 220, it.id)
            if it.symbol:
                use = {
                    "type": "use",
                    "id": b.pid(f"{it.id}_s"),
                    "symbol": it.symbol,
                    "x": round(xe, 2),
                    "y": round(bottom - 26 - h - 6, 2),
                    "scale": 0.7,
                }
                if it.params:
                    use["params"] = dict(it.params)
                b.add(use, (xe - 30, bottom - 26 - h - sym_h, xe + 30, bottom - 26 - h), it.id)
    # spans under the axis
    y = axis_y + 17 + line_h + 18
    for i, s in enumerate(t.spans):
        x1, x2 = X(s.start, f"{path}.spans[{i}].start"), X(s.end, f"{path}.spans[{i}].end")
        el = {
            "type": "arrow",
            "id": b.pid(s.id),
            "x1": round(x1, 2),
            "y1": round(y, 2),
            "x2": round(x2, 2),
            "y2": round(y, 2),
            "head": "both",
            "width": 2,
        }
        b.add(el, (x1, y - 6, x2, y + 6), s.id)
        b.text(f"{s.id}_t", s.label, (x1 + x2) / 2, y + 12 + line_h / 2, size, 480, s.id)
        y += line_h + 34
    return b


# --- Crowds and icon arrays -----------------------------------------------------------------

AGES = ("enfant", "jeune", "adulte", "age", "bebe", "ado")
EXPRESSIONS = ("content", "neutre", "content", "surpris", "pensif", "content")


def build_crowd(c: Crowd, path: str) -> Built:
    b = Built(c.id, color=c.color, path=path)
    rng = random.Random(c.seed)
    sp, rh = 46 * c.scale, 112 * c.scale
    for k in range(c.n):
        row, col = divmod(k, c.per_row)
        params = {
            "age": rng.choice(AGES[:4] + ("ado",)),
            "expression": rng.choice(EXPRESSIONS),
            "sexe": rng.choice(("homme", "femme")),
        }
        x = c.x + col * sp + sp / 2 + (sp / 2 if row % 2 else 0)
        y = c.y + (row + 1) * rh
        use = {
            "type": "use",
            "id": b.pid(f"p{k}"),
            "symbol": "lib:personnage",
            "x": round(x, 2),
            "y": round(y, 2),
            "scale": c.scale,
            "params": params,
            "flip": rng.random() < 0.5,
        }
        b.add(use, (x - sp / 2, y - rh, x + sp / 2, y), f"p{k}")
    return b


def _silhouette(cx: float, top: float, s: float, fill: str) -> list[dict]:
    head = {
        "type": "circle",
        "cx": round(cx, 2),
        "cy": round(top + 0.2 * s, 2),
        "r": round(0.16 * s, 2),
        "width": 1.5,
        "fill": fill,
    }
    body = {
        "type": "polygon",
        "width": 1.5,
        "fill": fill,
        "points": [
            [round(cx - 0.27 * s, 2), round(top + s, 2)],
            [round(cx - 0.27 * s, 2), round(top + 0.6 * s, 2)],
            [round(cx - 0.16 * s, 2), round(top + 0.44 * s, 2)],
            [round(cx + 0.16 * s, 2), round(top + 0.44 * s, 2)],
            [round(cx + 0.27 * s, 2), round(top + 0.6 * s, 2)],
            [round(cx + 0.27 * s, 2), round(top + s, 2)],
        ],
    }
    return [head, body]


def build_icon_array(a: IconArray, path: str) -> Built:
    b = Built(a.id, color=a.color, path=path)
    total = sum(g.count for g in a.groups)
    if total != a.n:
        raise SymbolError(f"{path}.groups", f"the counts sum to {total}, not n = {a.n}")
    if a.style == "bonhomme" and a.n > 30:
        raise SymbolError(f"{path}.style", "style bonhomme: at most 30 figures (use silhouette)")
    base = ICON_COLORS if a.style == "silhouette" else ICON_STROKES  # fills / strokes
    colors = [g.color or base[i % len(base)] for i, g in enumerate(a.groups)]
    who = [i for i, g in enumerate(a.groups) for _ in range(g.count)]
    s = 30.0 if a.n > 20 else 44.0
    cw, chh = s * 0.8, s * 1.15
    if a.style == "bonhomme":
        cw, chh = 46.0, 100.0
    rows = math.ceil(a.n / a.cols)
    for r in range(rows):
        part = f"r{r}"
        members = list(range(r * a.cols, min(a.n, (r + 1) * a.cols)))
        if a.style == "silhouette":
            items = []
            for k in members:
                cx = a.x + (k % a.cols) * cw + cw / 2
                items += _silhouette(cx, a.y + r * chh, s, colors[who[k]])
            b.group(part, items, part)
        else:
            for k in members:
                g = a.groups[who[k]]
                x = a.x + (k % a.cols) * cw + cw / 2
                use = {
                    "type": "use",
                    "id": b.pid(f"p{k}"),
                    "symbol": "lib:personnage",
                    "x": round(x, 2),
                    "y": round(a.y + (r + 1) * chh - 4, 2),
                    "scale": 0.85,
                    "color": colors[who[k]],
                    "params": {"age": g.age or "adulte"},
                }
                b.add(use, (x - cw / 2, a.y + r * chh, x + cw / 2, a.y + (r + 1) * chh), part)
    if a.legend:
        lx = a.x + a.cols * cw + 30
        line_h = measure("0", a.size)[1]
        y = a.y + 4
        for i, g in enumerate(a.groups):
            pct = fmt(round(100 * g.count / a.n, 1))
            text = f"{g.label} : {g.count} sur {a.n} ({pct} %)"
            tw, th = measure(text, a.size, 640)
            b.group(f"legend{i}_s", _silhouette(lx + 12, y + th / 2 - 15, 30, colors[i]), "legend")
            b.text(f"legend{i}", text, lx + 40 + tw / 2, y + th / 2, a.size, 640, "legend")
            y += max(th, line_h) + 14
    return b


BUILDERS = {
    "table": build_table,
    "tree": build_tree,
    "flow": build_flow,
    "timeline": build_timeline,
    "crowd": build_crowd,
    "icon_array": build_icon_array,
}


class EngineInvalid(SymbolError):
    """An engine that does not match its schema: every issue, at its field (`gap`, ...)."""

    def __init__(self, path: str, err: ValidationError):
        self.issues = []
        for e in err.errors():
            loc = "".join(f"[{p}]" if isinstance(p, int) else f".{p}" for p in e["loc"])
            self.issues.append((f"{path}{loc}", e["msg"].removeprefix("Value error, ")))
        super().__init__(*self.issues[0])


def build(raw: dict, path: str) -> Built:
    """The pieces of a raw engine; EngineInvalid if it does not match its schema (reported
    here, at the engine, rather than lost: a later reveal would only say "no engine")."""
    try:
        model = TypeAdapter(_MODELS[raw["type"]]).validate_python(raw)
    except ValidationError as err:
        raise EngineInvalid(path, err) from None
    return BUILDERS[raw["type"]](model, path)


# --- Expansion of the steps -----------------------------------------------------------------


class _Engines:
    """Engines of a scenario (or of one step being validated), by id."""

    def __init__(self, known: dict[str, list[str]] | None = None):
        self.known = known or {}  # engine id -> piece ids, from steps accepted earlier
        self.built: dict[str, Built] = {}
        self.step_of: dict[str, int] = {}
        self.drawn: dict[str, set[str]] = {}
        self.fig_of: dict[str, str] = {}  # engine id -> the figure it is drawn in (cahier)

    def ids_of(self, ref: str, path: str) -> list[str] | None:
        """Piece ids of "<engine>" (drawn pieces) or "<engine>.<part>"; None if not an engine."""
        eid, _, part = ref.partition(".")
        if eid not in self.built:
            if eid not in self.known:
                return None
            pieces = self.known[eid]  # an engine of an earlier step: pieces named by convention
            if not part:
                return pieces[:1]
            base = f"{eid}_{part}"
            got = [
                i
                for i in pieces
                if i == base
                or i.startswith(base + "_")
                or (re.fullmatch(r"r\d+", part) and re.fullmatch(re.escape(base) + r"c\d+l?", i))
            ]
            if not got:
                raise SymbolError(path, f"no piece of {eid!r} for the part {part!r}")
            return got
        b = self.built[eid]
        if not part:
            return [i for i in b.boxes if i in self.drawn[eid]] or list(b.boxes)[:1]
        if part not in b.parts:
            raise SymbolError(path, f"unknown part {part!r} of {eid!r} (parts: {_some(b)})")
        return b.parts[part] or b.needs.get(part, [])

    def draws(self, eid: str, parts: list[str], fade: bool, path: str) -> list[dict]:
        b = self.built[eid]
        out = []
        drawn = self.drawn[eid]
        by_id = {e["id"]: e for e in b.els}
        for k, part in enumerate(parts):
            if part not in b.parts:
                raise SymbolError(
                    f"{path}[{k}]", f"unknown part {part!r} of {eid!r} (parts: {_some(b)})"
                )
            for pid in [*b.needs.get(part, []), *b.parts[part]]:
                if pid not in drawn:
                    drawn.add(pid)
                    el = by_id[pid]
                    if eid in self.fig_of:
                        el = {**el, "in": self.fig_of[eid]}
                    act = {"do": "draw", "el": el}
                    if fade:
                        act["fade"] = True
                    out.append(act)
        return out


def _some(b: Built) -> str:
    names = list(b.parts)
    return ", ".join(names[:12]) + (", ..." if len(names) > 12 else "")


def _beats(step: dict, sp: str):
    for bi, beat in enumerate(step.get("beats") or []):
        yield f"{sp}.beats[{bi}]", beat
    q = step.get("question")
    if isinstance(q, dict):
        for bi, beat in enumerate(q.get("solution") or []):
            yield f"{sp}.question.solution[{bi}]", beat


def _texts(beat: dict):
    for act in beat.get("do") or []:
        if isinstance(act, dict) and isinstance(act.get("el"), dict):
            yield act["el"]


def known_pieces(steps) -> dict[str, list[str]]:
    """Engine id -> its piece ids, in accepted (validated) steps."""
    out: dict[str, list[str]] = {}
    for step in steps:
        for beats in (step.beats, step.question.solution if step.question else []):
            for beat in beats:
                for action in beat.do:
                    el = getattr(action, "el", None)
                    if el is not None and getattr(el, "of", None):
                        out.setdefault(el.of, []).append(el.id)
    return out


def expand_engines(raw_steps: Any, known: dict[str, list[str]] | None = None) -> None:
    """Expand the engines of raw steps in place (before `use`, see library.expand).

    `known`: pieces of the engines of earlier accepted steps (progressive generation).
    """
    if not isinstance(raw_steps, list):
        return
    for step in raw_steps:
        split_long_beats(step)  # S13o: no more "at most 12 actions per beat"
    reg = _Engines(known)
    for si, step in enumerate(raw_steps):
        if not isinstance(step, dict):
            continue
        sp = f"steps[{si}]"
        for bp, beat in _beats(step, sp):
            if not isinstance(beat, dict) or not isinstance(beat.get("do"), list):
                continue
            beat["do"] = _expand_beat(reg, flatten_figures(beat["do"], f"{bp}.do"), f"{bp}.do", si)
        # texts placed near an engine or one of its parts
        for bp, beat in _beats(step, sp):
            for el in _texts(beat) if isinstance(beat, dict) else ():
                at = el.get("at")
                if isinstance(at, dict) and isinstance(at.get("near"), str):
                    ids = reg.ids_of(at["near"], f"{bp}.at.near")
                    if ids:
                        b = reg.built.get(at["near"].partition(".")[0])
                        if b is not None:
                            at["box"] = b.bbox(ids)
                        at["near"] = ids[0]
        q = step.get("question")
        if isinstance(q, dict) and isinstance(q.get("at"), dict):
            at = q["at"]
            if isinstance(at.get("near"), str):
                ids = reg.ids_of(at["near"], f"{sp}.question.at.near")
                if ids:
                    b = reg.built.get(at["near"].partition(".")[0])
                    if b is not None:
                        at["box"] = b.bbox(ids)
                    at["near"] = ids[0]


# S13o: the sentence of a beat cut by split_long_beats continues silently: the voice does not
# read it (voice.speech.spoken_text: no letter), the player writes it in MUTE_MAX at most.
SILENT_SAY = "…"


def _units(actions: list) -> list[list]:
    """The actions of a beat in units never cut: an action and the items drawn in it."""
    units: list[list] = []
    for a in actions:
        el = a.get("el") if isinstance(a, dict) else None
        inside = isinstance(el, dict) and el.get("in")
        if inside and units:
            units[-1].append(a)
        else:
            units.append([a])
    return units


def split_long_beats(step: Any) -> None:
    """S13o: a beat of more than ACTIONS_MAX written actions becomes consecutive beats, in
    place: the first keeps its `say`, the next ones are silent (SILENT_SAY). A figure, a
    table or any engine is one action: never cut in two."""
    if not isinstance(step, dict):
        return
    q = step.get("question")
    lists = [step.get("beats"), q.get("solution") if isinstance(q, dict) else None]
    for beats in lists:
        if not isinstance(beats, list):
            continue
        out: list = []
        for beat in beats:
            acts = beat.get("do") if isinstance(beat, dict) else None
            if not isinstance(acts, list) or written_actions(acts) <= ACTIONS_MAX:
                out.append(beat)
                continue
            chunks: list[list] = [[]]
            for unit in _units(acts):
                if written_actions(chunks[-1] + unit) > ACTIONS_MAX and chunks[-1]:
                    chunks.append([])
                chunks[-1].extend(unit)
            out.append({**beat, "do": chunks[0]})
            out += [{"say": SILENT_SAY, "do": c} for c in chunks[1:]]
        beats[:] = out


def written_actions(actions: list) -> int:
    """Actions as written, the items of a figure left out (S11c: a saved lesson holds its
    figures already flattened, one draw per item with `"in"`, and is validated again)."""
    # S13o: the pieces of an engine (`"of"`, in a step sent back already expanded, as the
    # browser does for /scenario/preparer) count as one action, as the engine written
    count = 0
    engines: set[str] = set()
    for a in actions:
        el = a.get("el") if isinstance(a, dict) else None
        if isinstance(el, dict) and el.get("in"):
            continue
        if isinstance(el, dict) and isinstance(el.get("of"), str):
            if el["of"] in engines:
                continue
            engines.add(el["of"])
        count += 1
    return count


def flatten_figures(actions: list, path: str) -> list:
    """Cahier layout: a drawn figure becomes its empty frame, then one draw per item with
    `"in": <figure id>` (local coordinates), before the engines and symbols are expanded."""
    out = []
    for ai, act in enumerate(actions):
        el = act.get("el") if isinstance(act, dict) else None
        if not (
            isinstance(el, dict)
            and act.get("do") == "draw"
            and el.get("type") == "figure"
            and isinstance(el.get("id"), str)
            and isinstance(el.get("items"), list)
        ):
            out.append(act)
            continue
        items = el["items"]
        if len(items) > FIGURE_ITEMS_MAX:
            raise SymbolError(
                f"{path}[{ai}].el.items", f"at most {FIGURE_ITEMS_MAX} items in a figure"
            )
        out.append({**act, "el": {k: v for k, v in el.items() if k != "items"}})
        for item in items:
            if isinstance(item, dict):
                if "in" in item and item["in"] != el["id"]:
                    raise SymbolError(
                        f"{path}[{ai}].el.items",
                        f"an item of {el['id']!r} cannot be in {item['in']!r}",
                    )
                item = {**item, "in": el["id"]}
            out.append({"do": "draw", "fade": True, "el": item})
    return out


def _expand_beat(reg: _Engines, actions: list, path: str, si: int) -> list:
    out = []
    for ai, act in enumerate(actions):
        ap = f"{path}[{ai}]"
        if not isinstance(act, dict):
            out.append(act)
            continue
        do = act.get("do")
        el = act.get("el")
        if do == "draw" and isinstance(el, dict) and el.get("type") in ENGINE_TYPES and "id" in el:
            built = build(el, f"{ap}.el")
            if el["id"] in reg.built:
                raise SymbolError(f"{ap}.el.id", f"engine {el['id']!r} is already drawn")
            reg.built[el["id"]] = built
            reg.step_of[el["id"]] = si
            reg.drawn[el["id"]] = set()
            if isinstance(el.get("in"), str):
                reg.fig_of[el["id"]] = el["in"]
            parts = act.get("parts")
            parts = built.order if parts is None else parts
            out += reg.draws(el["id"], list(parts), bool(act.get("fade")), f"{ap}.parts")
        elif do == "reveal":
            eid = act.get("id")
            if eid not in reg.built:
                raise SymbolError(f"{ap}.id", f"no engine {eid!r} drawn before")
            if reg.step_of[eid] != si:
                raise SymbolError(
                    f"{ap}.id", f"{eid!r} was drawn in another step: reveal its parts there"
                )
            out += reg.draws(
                eid, list(act.get("parts") or []), bool(act.get("fade")), f"{ap}.parts"
            )
        elif do in MARK_KINDS and isinstance(act.get("id"), str) and "pieces" not in act:
            # one mark around the whole part (or engine): the union of its pieces (S08g)
            eid, _, part = act["id"].partition(".")
            if eid in reg.built and not part:
                got = [i for i in reg.built[eid].boxes if i in reg.drawn[eid]]
            elif eid in reg.known and not part:
                got = list(reg.known[eid])
            else:
                got = reg.ids_of(act["id"], f"{ap}.id")
            out.append(act if got is None else {**act, "pieces": got})
        elif do in ("highlight", "point") and isinstance(act.get("id"), str):
            ids = reg.ids_of(act["id"], f"{ap}.id")
            if ids is None:
                out.append(act)
            else:
                out += [{**act, "id": i} for i in ids]
        elif do == "erase" and isinstance(act.get("ids"), list):
            ids = []
            for k, ref in enumerate(act["ids"]):
                if not isinstance(ref, str):
                    ids.append(ref)
                    continue
                eid, _, part = ref.partition(".")
                if eid in reg.built and not part:
                    got = [i for i in reg.built[eid].boxes if i in reg.drawn[eid]]
                elif eid in reg.known and not part:
                    got = list(reg.known[eid])
                else:
                    got = reg.ids_of(ref, f"{ap}.ids[{k}]")
                ids += got if got is not None else [ref]
            out.append({**act, "ids": ids})
        else:
            out.append(act)
    return out
