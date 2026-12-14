"""Geometry validation: placement, board limits, reserved areas, overlaps, zone overflow.

`validate_scenario(raw)` and `validate_step(raw, header, previous)` first run the structural
checks of check.py, then replay the lesson (timeline.py), place every text (layout.py) and
check each sampled moment, board by board. Small collisions are fixed by the code (a text
near an element changes side or gap, a text in a zone moves to another zone); every fix is
listed in the report. What cannot be fixed is returned as compact errors for the model,
each with a numeric suggestion.

Cahier layout (S08d): the blocks are laid out by the code (layout.CahierFlow), so only the
inside of the figures is checked (their local frame: bounds, overlaps, motions), plus texts
placed near an element and the width of the text column. Fixes: a figure grows within its
bounds when a drawing overflows it at the right or the bottom; a text block too wide for the
text column is written one size smaller.
"""

import copy
import itertools
import math
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from . import expr as ex
from .check import ScenarioInvalid
from .check import validate_scenario as check_scenario
from .check import validate_step as check_step
from .content import content
from .follow import Concern, beat_labels
from .layout import (
    ANCHOR_MAX_W,
    ANNEX_TITLE_H,
    ANNEX_X0,
    ASIDE_TEXT_W,
    BLOCK_GAP,
    BOARD,
    CAHIER_W,
    FIGURE_COL,
    FIGURE_FIT_MIN,
    FIGURE_MAX_H,
    FIGURE_MAX_LARGE_W,
    FIGURE_MAX_W,
    FULL_COL,
    LIST_ITEM_GAP,
    MARGE_COL,
    MARGIN,
    NOTE_COL_W,
    PROGRAMME_ID,
    TEXT_COL,
    TEXT_PAD,
    TITLE_SLANT,
    TITLE_TILT,
    VIEW_BOTTOM_ROOM,
    VIEW_H,
    ZONE_GAP_Y,
    CahierFlow,
    Rect,
    annex_anchor,
    annex_root,
    content_size,
    default_zones,
    figure_zone,
    is_annex,
    place_in_zone,
    place_near,
    reserved_areas,
    written_zone,
)
from .marks import LOOP_ROOM, MARK_ROOM, extent, loop_extent, occurrences, prefix_width, spans
from .metrics import (
    CAHIER_SIZES_PX,
    SIZES_PX,
    board_font,
    plain_text,
    plain_width,
    the_student_font,
)
from .models import (
    ANNOTATE_GAP,
    TEXT_TYPES,
    Anchor,
    Center,
    Header,
    InZone,
    Mark,
    Overlap,
    Question,
    Scenario,
    Step,
)
from .pace import pace_warnings
from .report import Fix, Problem
from .shapes import AxesMap, Ink, box_ink, drawing_ink, intersects
from .symbol_labels import label_warnings, mislabelled
from .timeline import Drawn, Timeline, header_env, header_env_partial, played, replay

MAX_TRIALS = 40  # trial passes allowed to the automatic fixes of one validation
JOIN_PX = 2.0  # S11d: two lines whose ends are this close meet (a corner)
JOIN_SIN = 0.17  # ... at an angle of at least ~10° (else they lie on each other)
FIXABLE = ("overlap", "reserved", "out_of_board", "zone_overflow", "out_of_figure", "column")
SIZES_DOWN = {"xl": "l", "l": "m", "m": "s"}  # a text block one size smaller
GAP_STEPS = (0, 16, 32, 48)  # extra gaps tried for a text near an element
SIDES = ("below", "above", "right", "left")
LIVE_GRID = 17  # samples of a variable's [min, max] to find the widest live value
_LIVE: dict[tuple, str] = {}  # widest live texts, keyed by everything they depend on
CLEAR = 8  # clearance added to the suggested moves


@dataclass
class Report:
    ok: bool
    fixes: list[Fix] = field(default_factory=list)
    errors: list[Problem] = field(default_factory=list)
    scenario: Scenario | None = None  # fixed scenario (validate_scenario)
    step: Step | None = None  # fixed step (validate_step)
    dark: dict[str, dict[str, str]] = field(default_factory=dict)  # dark versions of colors
    warnings: list[str] = field(default_factory=list)  # S08l: length out of the targets

    def to_dict(self) -> dict:
        """Compact report for the model (fixes and errors only)."""
        return {
            "ok": self.ok,
            "fixes": [f.to_dict() for f in self.fixes],
            "errors": [e.to_dict() for e in self.errors],
        }

    def full(self) -> dict:
        """Everything (endpoint): the compact report, the fixed scenario or step, dark colors."""
        out = self.to_dict()
        if self.scenario is not None:
            out["scenario"] = self.scenario.model_dump(
                mode="json", exclude_defaults=True, by_alias=True
            )
        if self.step is not None:
            out["step"] = self.step.model_dump(mode="json", exclude_defaults=True, by_alias=True)
        out["dark"] = self.dark
        if self.warnings:
            out["warnings"] = self.warnings
        return out


@dataclass
class _Shared:
    """Caches kept across the passes of one validation (drawings never change in a fix).

    Inks are stored once and never mutated, so collision results can be memoized by object.
    """

    drawings: dict = field(default_factory=dict)  # (id, values of its variables) -> Ink
    boxes: dict = field(default_factory=dict)  # rect tuple -> Ink of a text box
    pairs: dict = field(default_factory=dict)  # (id(ink), id(ink)) -> bool
    areas: dict = field(default_factory=dict)  # (id(ink), area) -> bool
    relevant: dict = field(default_factory=dict)  # element id -> its variables
    strokes: dict = field(default_factory=dict)  # id(ink) -> (ink, ink without fills)

    def box_ink(self, r: Rect) -> Ink:
        key = (r.x, r.y, r.w, r.h)
        if key not in self.boxes:
            self.boxes[key] = box_ink(r)
        return self.boxes[key]


_LETTERS: dict[int, tuple[Ink, Ink]] = {}


def _letters(ink: Ink) -> Ink:
    """Where the letters of a text are, inside its box: without the padding, without the
    space above and below the glyphs, corners cut (an octagon). A declared overlap lets a
    drawing's stroke pass near a text (a label in a circle), never through its letters."""
    got = _LETTERS.get(id(ink))
    if got is not None and got[0] is ink:
        return got[1]
    b = ink.bbox
    x0, x1 = b.x + TEXT_PAD, b.right - TEXT_PAD
    inner_h = max(0.0, b.h - 2 * TEXT_PAD)
    y0, y1 = b.y + TEXT_PAD + 0.18 * inner_h, b.bottom - TEXT_PAD - 0.18 * inner_h
    c = 0.3 * min(x1 - x0, y1 - y0)
    poly = [(x0 + c, y0), (x1 - c, y0), (x1, y0 + c), (x1, y1 - c), (x1 - c, y1), (x0 + c, y1),
            (x0, y1 - c), (x0, y0 + c)]  # fmt: skip
    out = Ink(fills=[poly])
    if len(_LETTERS) > 4096:
        _LETTERS.clear()
    _LETTERS[id(ink)] = (ink, out)
    return out


# --- One geometric pass ------------------------------------------------------------------------


_NOT_EXPR = {
    "id",
    "type",
    "color",
    "role",
    "fill",
    "on",
    "var",
    "xlabel",
    "ylabel",
    "head",
    "d",
    "of",
}


def _field_strings(el) -> list[str]:
    """Expression strings of an element and of its group items."""
    out = []
    for name in type(el).model_fields:
        if name in _NOT_EXPR:
            continue
        value = getattr(el, name)
        if name == "items" and el.type == "group":
            out += [s for child in value for s in _field_strings(child)]
        else:
            out += _strings(value)
    return out


def _strings(value: Any) -> list[str]:
    """Expression strings inside an element (bound values)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list | tuple):
        return [s for v in value for s in _strings(v)]
    return []


class _Pass:
    """Places the texts and checks every frame of a scenario (no fixing here)."""

    def __init__(self, scenario: Scenario, scope: int, shared: _Shared):
        self.s = scenario
        self.header: Header = scenario.header
        self.lang = self.header.lang
        self.scope = scope  # report only problems of steps >= scope
        self.declared_now: set[frozenset] = set()  # overlaps declared so far (geometry pass)
        self.tl: Timeline = replay(scenario)
        self.drawn = self.tl.drawn
        self.problems: dict[tuple, Problem] = {}
        self.shared = shared
        self.cache = shared.drawings
        self.boxes: dict[str, Rect] = {}  # zone-placed texts
        self.circled: set[str] = set()  # S13g: texts circled in the lesson (cahier)
        self.zone_of: dict[str, tuple[int, str]] = {}
        self.sizes: dict[str, tuple[float, float]] = {}
        self.var_names = {v.name for v in self.header.vars}
        self.def_exprs = {d.name: d.expr for d in self.header.defs}
        self.relevant = shared.relevant
        self.zones = self._zones()
        # cahier layout
        self.cahier = self.header.layout == "cahier"
        self.figures: dict[str, Rect] = {}  # figure id -> its box on the notebook
        self.fig_of: dict[str, str] = {}  # element id -> its figure
        self.flow_ids: set[str] = set()  # blocks laid out by the code (texts, sections)
        self.unanchored: set[str] = set()  # R34: labels whose anchor was never drawn
        self.notes: dict[str, Rect] = {}  # sticky note -> its sheet in the figures column
        self.aside_cards: dict[str, Rect] = {}  # aside text or list -> its card (S08i)
        self.shown: dict[str, float] = {}  # figure -> its reduction as placed (S08l, S08n)
        self.section_needs: dict[str, tuple[str, float]] = {}  # S08n, see _section_needs
        self.height = BOARD.h  # notebook height
        self.extent = BOARD.h  # S13m: the notebook and its answer zones
        self.width = float(CAHIER_W)  # A2: and to the right of it, its answer zones
        self.annexes: list[dict[str, Any]] = []  # S13m: {"step", "y", "h", "steps"} (R18)
        # figure -> [(beat index, new box, scale)] (S08f: glides; S08f2: rows)
        self.glides: dict[str, list[tuple[int, Rect, float]]] = {}
        self.about: list[list[str]] = []  # per beat (follow.beat_labels): figures it is about
        self.evolve: list[list[str]] = []  # per beat: figures that evolve with a text (S08f2)
        self.changing: list[list[str]] = []  # per beat: visible texts whose live values change
        # figure -> (right, bottom, left, top) its drawings need in its frame (S08o: all sides)
        self.overflow: dict[str, tuple[float, float, float, float]] = {}
        self.text_overflow: dict[str, tuple[float, float, float, float]] = {}  # its labels
        self._place()

    # -- helpers --
    def step_id(self, index: int) -> str:
        return self.s.steps[index].id

    def _annex_wide(self, step: int) -> bool:
        """R25 (test of 11/12, « Ta question »): a mini-step written in an answer zone (T4) uses
        the zone's wide part: its texts go in `fil`, its sticky notes in `visuel`; an aside stays
        an aside only when the mini-step also writes in `fil` (a real aside)."""
        if not getattr(self.header, "quatre_zones", False) or not (0 <= step < len(self.s.steps)):
            return False
        return is_annex(self.step_id(step))

    def block_zone(self, d: Drawn) -> str:
        """T4: the zone a block is written in (`written_zone`), R25: on an answer zone, an aside
        without any text in `fil` beside it goes in `fil`."""
        zone = written_zone(d.el)
        if zone != "aparte" or not self._annex_wide(d.step):
            return zone
        cache = self.__dict__.setdefault("_real_aside", {})
        if d.step not in cache:
            cache[d.step] = any(
                o.step == d.step
                and o.id not in self.tl.sections
                and self._is_text(o)
                and getattr(o.el, "at", None) is None
                and not getattr(o.el, "in_", None)
                and written_zone(o.el) == "fil"
                for o in self.drawn.values()
            )
        if not cache[d.step]:
            return "fil"
        # R27 (capture of 12/12, `fin-derivee-double.png`: a page « Ta question » almost empty,
        # its one card alone at the far right): a real aside of an answer zone whose `visuel`
        # holds nothing goes there, right beside the texts it goes with
        busy = self.__dict__.setdefault("_visual_used", {})
        if d.step not in busy:
            busy[d.step] = any(
                o.step == d.step
                and not getattr(o.el, "in_", None)
                and (
                    getattr(o.el, "type", "") in ("figure", "note")
                    or getattr(o.el, "zone", None) == "visuel"
                )
                for o in self.drawn.values()
            )
        return "aparte" if busy[d.step] else "visuel"

    def report(self, p: Problem, step: int) -> None:
        if step >= self.scope and p.key not in self.problems:
            self.problems[p.key] = p

    def _zones(self) -> list[dict[str, Rect]]:
        out = []
        for step in self.s.steps:
            if step.board is None:
                continue
            zones = default_zones(len(out))
            zones.update({z.id: z.rect() for z in self.header.zones})
            zones.update({z.id: z.rect() for z in step.board.zones})
            out.append(zones)
        return out

    def _vars_of(self, names: set[str], seen: set[str] | None = None) -> set[str]:
        seen = seen or set()
        out = set()
        for n in names:
            if n in self.var_names:
                out.add(n)
            elif n in self.def_exprs and n not in seen:
                seen.add(n)
                out |= self._vars_of(set(ex.names_of(self.def_exprs[n])), seen)
        return out

    def moved(self, d) -> bool:
        """M3: the drawing's geometry depends on a variable (it moves when one changes)."""
        return bool(self._relevant(d.el))

    def _relevant(self, el) -> tuple[str, ...]:
        if el.id not in self.relevant:
            names: set[str] = set()
            for s in _field_strings(el):
                try:
                    names |= ex.names_of(s)
                except ex.ExprError:
                    continue
            names.discard(getattr(el, "var", None))
            self.relevant[el.id] = tuple(sorted(self._vars_of(names)))
        return self.relevant[el.id]

    # -- live values --
    def live(self, text: str, px: float) -> str:
        """Text with each {{expr}} replaced by its widest value over the variables' ranges."""
        if "{{" not in text:
            return text
        h = self.header
        key = (
            tuple((v.name, v.min, v.max) for v in h.vars),
            tuple((d.name, d.expr) for d in h.defs),
            tuple((c.name, c.value) for c in h.consts),
            h.lang,
            text,
            px,
        )
        if key not in _LIVE:
            if len(_LIVE) > 4096:
                _LIVE.clear()
            _LIVE[key] = self._live(text, px)
        return _LIVE[key]

    def _live(self, text: str, px: float) -> str:

        def widest(match) -> str:
            body = match.group(1)
            expr, sep, digits = body.rpartition(":")
            if not (sep and digits.isdigit()):
                expr, digits = body, None
            expr = expr.strip()
            n = int(digits) if digits is not None else None
            names = sorted(self._vars_of(set(ex.names_of(expr))))
            bounds = {v.name: (v.min, v.max) for v in self.header.vars}
            grids = [
                [
                    bounds[v][0] + (bounds[v][1] - bounds[v][0]) * k / (LIVE_GRID - 1)
                    for k in range(LIVE_GRID)
                ]
                for v in names
            ]
            combos = itertools.product(*grids) if len(names) <= 2 else zip(*grids, strict=True)
            best, best_w = "0", -1.0
            for combo in combos:
                try:
                    # the other variables at their initial value: the defs need them all
                    values = {v.name: v.init for v in self.header.vars}
                    values.update(zip(names, combo, strict=True))
                    env = header_env(self.header, values)
                    value = ex.format_value(ex.evaluate(expr, env), n, self.lang)
                except ex.ExprError:
                    continue
                w = plain_width(value, px)
                if w > best_w:
                    best, best_w = value, w
            return best

        return re.sub(ex.PLACEHOLDER, widest, text)

    # -- placement --
    def flow_block(self, d: Drawn) -> bool:
        """A block of the notebook's zones (cahier, S08n): laid out by the code, never against
        another block, so measured with the student's font and written larger."""
        return self.cahier and getattr(d.el, "at", None) is None and d.id not in self.fig_of

    def sizes_of(self, d: Drawn) -> dict[str, int]:
        return CAHIER_SIZES_PX if self.flow_block(d) else SIZES_PX

    def px(self, d: Drawn, size: str | None = None) -> float:
        return self.sizes_of(d)[size or getattr(d.el, "size", "m")]

    def measure(self, d: Drawn, prudent: bool = False):
        """Measure a block with the student's font (S08n), anything else with the widest."""
        return board_font(None if prudent or not self.flow_block(d) else the_student_font())

    def _size(self, d: Drawn, max_w: float, prudent: bool = False) -> tuple[float, float]:
        el = d.el
        px = self.px(d)
        with self.measure(d, prudent):
            return content_size(el, max_w, lambda t: self.live(t, px), self.sizes_of(d))

    def origin(self, el_id: str) -> tuple[float, float]:
        """Top-left corner of the figure of an element on the notebook ((0, 0) if none)."""
        fid = self.fig_of.get(el_id, "")
        fig = self.figures.get(fid)
        if fig is None:
            return (0.0, 0.0)
        dx, dy = self.drawn[fid].el.shift  # S08o: the local origin moved in the figure
        return (fig.x + dx, fig.y + dy)

    def frame(self, el_id: str) -> tuple[Rect, str | None]:
        """Where an element must stay: its figure (cahier), the notebook, or the board."""
        fig = self.fig_of.get(el_id)
        if fig is not None and fig in self.figures:
            return self.figures[fig], fig
        if self.cahier:
            return Rect(0, 0, self.width, self.extent), None
        return BOARD, None

    # -- felt-pen marks (S08g) --
    def text_width(self, d: Drawn) -> float:
        """Width a text-like element is wrapped in (padding included)."""
        at = d.el.at
        if at is None:
            if d.id in self.tl.sections:
                return FULL_COL[1]
            # R25: the zone the block is written in, `zone` included (T4: `"zone": "aparte"`
            # was wrapped as wide as the left column, then drawn on its narrow card)
            zone = self.block_zone(d) if self.cahier else "fil"
            if zone == "aparte" or (not self.cahier and getattr(d.el, "aside", False)):
                return ASIDE_TEXT_W
            return FIGURE_COL[1] if zone == "visuel" else TEXT_COL[1]
        if d.id in self.unanchored:  # R34: written in the text column
            return TEXT_COL[1]
        if isinstance(at, Anchor):
            return ANCHOR_MAX_W
        if isinstance(at, Center):
            return at.w
        return self.zones[d.board][at.zone].w

    def text_rows(self, d: Drawn) -> list[tuple[float, float, list[dict]]]:
        """(x offset, y offset, wrapped lines) of the texts of a text or of each list item."""
        from .resolve import wrap

        el = d.el
        px = self.px(d)
        max_w = self.text_width(d) - 2 * TEXT_PAD
        live = lambda t: self.live(t, px)  # noqa: E731
        with self.measure(d):
            if el.type == "text":
                return [(0.0, 0.0, wrap(el.text, px, max_w, live, el.bold))]
            indent = plain_width(f"{el.start + len(el.items) - 1}. " if el.ordered else "• ", px)
            out, y = [], 0.0
            for item in el.items:
                lines = wrap(item, px, max_w - indent, live, el.bold)
                out.append((indent, y, lines))
                y += lines[-1]["y"] + lines[-1]["h"] + LIST_ITEM_GAP * px
            return out

    def _env_at(self, step: int, label: str) -> dict[str, float]:
        """Values of the variables at a beat (its first sampled frame, else the last before)."""
        env = None
        for fr in self.tl.frames:
            if fr.step > step:
                break
            if fr.envs:
                env = dict(fr.envs[0])
            if fr.step == step and fr.beat == label:
                break
        if env is None:
            # M3: a def undefined at the initial values never raises here
            env = header_env_partial(self.header, {v.name: v.init for v in self.header.vars})
        return env

    def mark_layout(self, act, step: int, label: str) -> dict | None:
        """Pieces of a felt-pen mark (notebook coordinates), the spans of its text (if a text or
        a list), its figure and the frame it must stay in; None if its target is unknown."""
        ids = act.pieces or [act.id]
        if any(i not in self.drawn for i in ids):
            return None
        env = self._env_at(step, label)
        d = self.drawn[ids[0]]
        fig = self.fig_of.get(ids[0])
        sp = None
        if act.pieces is None and getattr(d.el, "type", "") in ("text", "list"):
            ink = self.ink(d.id, env, step, label)
            if ink is None or ink.bbox is None:
                return None
            box = ink.bbox
            rows = self.text_rows(d)
            lines = [[line["text"] for line in r[2]] for r in rows]
            if act.text:
                occ = occurrences(
                    [d.el.text] if d.el.type == "text" else list(d.el.items), act.text
                )
                if len(occ) < act.nth:
                    return None
                k, a, b = occ[act.nth - 1]
                sp = [(k, *s) for s in spans(lines, k, a, b)]
            else:
                sp = [
                    (k, j, 0, len(plain_text(t)))
                    for k, ls in enumerate(lines)
                    for j, t in enumerate(ls)
                ]
            px = self.px(d)
            live = lambda t: self.live(t, px)  # noqa: E731
            pieces = []
            for k, j, a, b in sp:
                dx, dy, ls = rows[k]
                line = ls[j]
                x = box.x + TEXT_PAD + dx
                with self.measure(d):
                    x0 = x + prefix_width(line["text"], a, px, live, d.el.bold)
                    x1 = min(x + prefix_width(line["text"], b, px, live, d.el.bold), x + line["w"])
                pieces.append(
                    Rect(x0, box.y + TEXT_PAD + dy + line["y"], max(x1 - x0, 1.0), line["h"])
                )
            if not pieces:
                return None
        else:
            rects = []
            for i in ids:
                ink = self.ink(i, env, step, label)
                if ink is not None and ink.bbox is not None:
                    b = ink.bbox
                    if self._is_text(self.drawn[i]):  # the written ink, not the padding
                        b = Rect(
                            b.x + TEXT_PAD, b.y + TEXT_PAD, b.w - 2 * TEXT_PAD, b.h - 2 * TEXT_PAD
                        )
                    rects.append(b)
            if not rects:
                return None
            x0, y0 = min(r.x for r in rects), min(r.y for r in rects)
            x1, y1 = max(r.right for r in rects), max(r.bottom for r in rects)
            pieces = [Rect(x0, y0, x1 - x0, y1 - y0)]
        if fig is not None and fig in self.figures:
            frame = self.figures[fig]
        elif self.cahier and d.id in self.flow_ids:
            col = FULL_COL if d.id in self.tl.sections else TEXT_COL
            if self.block_zone(d) == "aparte":  # its card in `marge` (S08n)
                col = MARGE_COL
            elif d.id not in self.tl.sections and self.block_zone(d) == "visuel":
                col = FIGURE_COL
            left = ANNEX_X0 if is_annex(self.step_id(d.step)) and self.annexes else 0.0
            frame = Rect(left + col[0], 0, col[1], self.extent)
        else:
            frame, _ = self.frame(d.id)
        return {
            "pieces": pieces,
            "spans": sp,
            "in": fig if fig in self.figures else None,
            "origin": self.origin(ids[0]) if fig in self.figures else (0.0, 0.0),
            "frame": frame,
        }

    def _check_marks(self) -> None:
        for i, label, actions in beat_labels(self.s):
            if i < self.scope:
                continue
            for act in actions:
                if not isinstance(act, Mark):
                    continue
                lay = self.mark_layout(act, i, label)
                if lay is None:
                    continue
                ext, fr = extent(act.do, lay["pieces"], bool(act.text)), lay["frame"]
                slack = LOOP_ROOM if act.do == "circle" else MARK_ROOM
                room = Rect(fr.x - slack, fr.y - slack, fr.w + 2 * slack, fr.h + 2 * slack)
                out = max(
                    room.x - ext.x, ext.right - room.right, room.y - ext.y, ext.bottom - room.bottom
                )
                if out > 0.5:
                    where = f"figure {lay['in']!r}" if lay["in"] else "its column"
                    self.report(
                        Problem(
                            "mark",
                            self.step_id(i),
                            label,
                            (act.id,),
                            f"the {act.do} on {act.id!r} goes {out:.0f} px outside {where}",
                            "mark a shorter piece of the text (`text`), or use underline / mark"
                            if act.do in ("circle", "box", "tick")
                            else "mark a shorter piece of the text (`text`)",
                        ),
                        i,
                    )

    def _place_cahier(self) -> None:
        """Lay the notebook out beat by beat: the blocks of each beat in order. Figures stay in
        place (S08f2: the camera goes to see them), except those that evolve with a text at a
        beat: they come next to it when the two do not fit one view (CahierFlow.follow)."""
        flow = CahierFlow()
        self.blanks: dict[str, float] = {}  # T4: step -> top of the blank zone it opened
        self._section_needs()
        # S13g: the texts circled somewhere in the lesson (a loop round the whole block)
        self.circled = {
            act.id
            for step in self.s.steps
            for beat in [*step.beats, *(step.question.solution if step.question else [])]
            for act in beat.do or []
            if getattr(act, "do", "") == "circle" and "." not in act.id
        }
        concern = Concern(self.header)
        self.glides, self.about, self.evolve, self.changing = {}, [], [], []
        by_beat: dict[tuple[int, str], list[Drawn]] = {}
        for d in sorted(self.drawn.values(), key=lambda d: d.order):
            by_beat.setdefault((d.step, d.beat), []).append(d)
        beats = beat_labels(self.s)
        known = {(i, label) for i, label, _ in beats}
        left = [d for key, ds in by_beat.items() if key not in known for d in ds]
        # S08k2, lesson « au fil »: a solution not shown takes no place; the place of an erased
        # "À toi" box goes to the next block when nothing was written under it
        fil = played()
        hidden = fil.hidden if fil else frozenset()
        ask: tuple[int, Rect, float, Rect | None] | None = None  # step, box, text_y, last_text
        kept: CahierFlow | None = None  # the flow before a hidden solution
        main: CahierFlow | None = None  # S13m: the notebook's flow while an annex page is laid out
        lane = -ZONE_GAP_Y  # A2: bottom of the answer zones laid out so far (right of the notebook)
        page: str | None = None  # R18: the annex page being laid out (its first step)
        page_flows: dict[str, CahierFlow] = {}  # R18: each page's flow, to write on it again
        for k, (i, label, actions) in enumerate(beats + [(-1, "", [])]):
            self.beat_k = k
            ds = by_beat.get((i, label), []) if i >= 0 else sorted(left, key=lambda d: d.order)
            secret = i >= 0 and label.startswith("solution") and self.step_id(i) in hidden
            if kept is not None and not secret:
                flow, kept = kept, None
            if secret and kept is None:
                kept = copy.deepcopy(flow)
            if ask is not None and i != ask[0]:
                if abs(flow.text_y - ask[2]) < 0.5:
                    flow.text_y, flow.last_text = ask[1].y, ask[3]
                ask = None
            # S13m: a mini-step of an intervention on an annex page of its own; the notebook
            # goes on after it as if it were not there. R18: a mini-step written on the page
            # of another one (the page still open when it was asked) goes on that page, under
            # what is already written there (the page grows: the camera scrolls it)
            sid = self.step_id(i) if i >= 0 else ""
            root = annex_root(sid) if i >= 0 and is_annex(sid) else None
            if main is not None and root != page:
                last = self.annexes[-1]
                last["h"] = max(last["h"], flow.bottom - last["y"])
                page_flows[str(page)] = flow
                lane = max(lane, flow.bottom)
                flow, main, page = main, None, None
            if main is not None and root is not None and sid not in self.annexes[-1]["steps"]:
                self.annexes[-1]["steps"].append(sid)  # R18: the next mini-step of the page
            if main is None and root is not None:
                again = root != sid and root in page_flows and self.annexes[-1]["step"] == root
                if again:  # R18: the same page, written on again
                    main, flow = flow, page_flows[root]
                    if sid not in self.annexes[-1]["steps"]:
                        self.annexes[-1]["steps"].append(sid)
                    page = root
                else:
                    top = max(self._zone_top(sid, flow), lane + ZONE_GAP_Y)
                    main, flow = flow, CahierFlow(top=top + ANNEX_TITLE_H, left=ANNEX_X0)
                    self.annexes.append({"step": sid, "y": top, "h": 0.0, "steps": [sid]})
                    page = sid
            before = [f for f in flow.placed if f in self.figures]
            for d in ds:
                self._figure_of(d)
            about = concern.of_beat(actions, before, self.fig_of) if i >= 0 else []
            evolve = list(concern.evolve) if i >= 0 else []
            changing = [t for t in concern.changing if t in self.boxes] if i >= 0 else []
            self.about.append(about)
            self.evolve.append(evolve)
            self.changing.append(changing)
            anchor: Rect | None = None  # the first text written, else the text that changes
            section: Rect | None = None
            for d in ds:
                last = flow.last_text
                kind, box = self._place_block(flow, d, concern)
                if fil is not None and d.id.startswith("ask:") and box is not None:
                    ask = (i, box, flow.text_y, last)
                if kind == "section":
                    section = box
                elif kind == "text" and anchor is None:
                    anchor = box
            if evolve:
                if anchor is None and changing:
                    anchor = self.boxes[changing[-1]]
                anchor = anchor or section or flow.last_text
                if anchor is not None:
                    for fid, box in flow.follow(evolve, anchor).items():
                        self.glides.setdefault(fid, []).append((k, box, flow.scale[fid]))
        if main is not None:  # (the sentinel closes the last page; kept for safety)
            self.annexes[-1]["h"] = max(self.annexes[-1]["h"], flow.bottom - self.annexes[-1]["y"])
            flow = main
        self.height = flow.bottom
        self.extent = max([self.height] + [a["y"] + a["h"] for a in self.annexes])
        self.width = ANNEX_X0 + CAHIER_W if self.annexes else CAHIER_W

    def _zone_top(self, sid: str, flow: CahierFlow) -> float:
        """A2: the top of the answer zone opened by the mini-step `sid`, right of the notebook:
        level with the element it explains (its first line level with it, the title above), else
        level with the view of the step being played (the bottom of what is written so far, as
        `camera_view` shows it): the camera only glides sideways."""
        anchor = annex_anchor(sid)
        box = None
        if anchor:
            base = anchor.split(".", 1)[0]
            box = self.boxes.get(base) or self.figures.get(base) or flow.placed.get(base)
        if box is not None:
            return max(0.0, box.y - ANNEX_TITLE_H - MARGIN)
        if not flow.started:
            return 0.0
        return max(0.0, flow.bottom + VIEW_BOTTOM_ROOM - VIEW_H)

    def _section_needs(self) -> None:
        """S08n: for each section title, the zone of its first figure, aside or note and how far
        below the title the text it goes with starts (the blocks of `calculs` written before
        it, up to its `with`): the title goes under the lowest zone only if it does not fit."""
        self.section_needs = {}
        self.section_h = {}  # T4: height of the `fil` blocks of each section (blank zones)
        sec: str | None = None
        before: list[Drawn] = []
        for d in sorted(self.drawn.values(), key=lambda d: d.order):
            if d.id in self.tl.sections:
                sec, before = d.id, []
                continue
            if (
                sec is not None
                and self._is_text(d)
                and getattr(d.el, "at", None) is None
                and not getattr(d.el, "in_", None)
                and self.block_zone(d) == "fil"
            ):
                h = self._size(d, TEXT_COL[1])[1] + BLOCK_GAP
                self.section_h[sec] = self.section_h.get(sec, 0.0) + h
            if sec is None or sec in self.section_needs:
                continue
            el = d.el
            kind = getattr(el, "type", "")
            zone = None
            if kind == "figure":
                zone = figure_zone(el.w, el.fit, el.large)[0]
                if el.with_ is not None and any(b.id == el.with_ for b in before):
                    before = before[: [b.id for b in before].index(el.with_)]
            elif kind == "note" and self._annex_wide(d.step):
                zone = "figures"  # R25: on an answer zone, a sticky note goes in `visuel`
            elif kind == "note" or self.block_zone(d) == "aparte":
                zone = "marge"
            elif (
                self._is_text(d)
                and getattr(el, "at", None) is None
                and not getattr(el, "in_", None)
            ):
                before.append(d)
            if zone is not None:
                drop = sum(self._size(b, TEXT_COL[1])[1] + BLOCK_GAP for b in before)
                self.section_needs[sec] = (zone, drop)

    def fig_box(self, fid: str, k: int) -> Rect:
        """Where a figure is at beat k (after the moves of that beat), S08f; reduced in a row."""
        box = self.figures[fid]
        for kk, b, _ in self.glides.get(fid, []):
            if kk <= k:
                box = b
        return box

    def fig_scale(self, fid: str, k: int) -> float:
        """Reduction of a figure at beat k (S08f2: 1 except in a row)."""
        s = 1.0
        for kk, _, sc in self.glides.get(fid, []):
            if kk <= k:
                s = sc
        return s

    def _figure_of(self, d: Drawn) -> None:
        el = d.el
        at = getattr(el, "at", None)
        fig = getattr(el, "in_", None)
        if fig is None and isinstance(at, Anchor):  # a label of a drawing of a figure
            fig = self.fig_of.get(at.near)
        if fig is not None:
            self.fig_of[d.id] = fig

    def _place_block(self, flow: CahierFlow, d: Drawn, concern: Concern) -> tuple[str, Rect | None]:
        """Place one element; returns ("text" | "section", its box) for a block of the flow."""
        el = d.el
        if getattr(el, "type", "") == "figure":
            with_box = self.boxes.get(el.with_) if el.with_ else None
            box = flow.figure(el.w, el.h, el.large, with_box, d.id, el.fit, written_zone(el))
            # its local frame on the notebook; shown reduced by `fit` from its first beat (S08l)
            self.figures[d.id] = Rect(box.x, box.y, el.w, el.h)
            self.shown[d.id] = flow.fit[d.id]  # S08n: or reduced to its zone
            if flow.fit[d.id] < 1:
                self.glides[d.id] = [(self.beat_k, box, flow.fit[d.id])]
            concern.figure(d.id, el.with_)
            return "", None
        if getattr(el, "type", "") == "note":
            self._place_note(flow, d)
            return "", None
        fig = self.fig_of.get(d.id)
        if fig is not None and not isinstance(el, Question):
            concern.drawn(fig, el)
        if not self._is_text(d):
            return "", None
        at = getattr(el, "at", None)
        if isinstance(at, Anchor):
            self.sizes[d.id] = self._size(d, ANCHOR_MAX_W)
            target = self.drawn.get(at.near)
            if at.box is None and fig is None and (target is None or target.el.type == "note"):
                # R34 (essai du 13/12, point 8): near an element never drawn (a cell left out,
                # an element dropped), it was drawn at the origin, over the top left corner:
                # written as the next block of the text column instead, never out of a zone
                self.unanchored.add(d.id)
                self.flow_ids.add(d.id)
                size = self.sizes[d.id] = self._size(d, TEXT_COL[1])
                box = self.boxes[d.id] = flow.text(size)
                return "text", box
            return "", None
        if isinstance(at, Center):
            ox, oy = self.origin(d.id)
            w, h = self.sizes[d.id] = self._size(d, at.w)
            self.boxes[d.id] = Rect(ox + at.center[0] - w / 2, oy + at.center[1] - h / 2, w, h)
            return "", None
        self.flow_ids.add(d.id)
        if d.id in self.tl.sections:
            size = self._size(d, FULL_COL[1])
            if d.id in self.tl.blank_sections and flow.started:
                # X1: the practice exercise: always on a blank zone under everything written
                self.blanks[self.step_id(d.step)] = flow.blank()
            elif getattr(self.header, "quatre_zones", False) and not flow.fits_page(
                size[1] + self.section_h.get(d.id, 0.0)
            ):  # T4: the step no longer fits this screen: a blank zone under everything
                self.blanks[self.step_id(d.step)] = flow.blank()
            box = self.boxes[d.id] = flow.section(size, self.section_needs.get(d.id))
            return "section", box
        zone = self.block_zone(d)
        aside = zone == "aparte"
        col_w = ASIDE_TEXT_W if aside else FIGURE_COL[1] if zone == "visuel" else TEXT_COL[1]
        size = self._size(d, col_w)
        # S08n: wrapped with the student's font; the width is checked with the widest one (a
        # formula too wide for the zone is refused whatever the font)
        wide = self._size(d, col_w, prudent=True)[0] if the_student_font() else size[0]
        if aside:
            box, owner = flow.aside(size, d.id)
            self.boxes[d.id] = box
            self.aside_cards[owner] = flow.placed[owner]
            if d.id.startswith(PROGRAMME_ID) and getattr(self.header, "quatre_zones", False):
                flow.programme_y = flow.side_y  # R23: the reserved post-it ends here
        elif zone == "visuel":
            box = self.boxes[d.id] = flow.visual_text(size)
        else:
            self._room_for_loops(flow, d.id, size)
            box = self.boxes[d.id] = flow.text(size)
        if wide > col_w + 0.5:
            self.report(
                Problem(
                    "column",
                    self.step_id(d.step),
                    d.beat,
                    (d.id,),
                    f"{d.id!r} is {wide - col_w:.0f} px too wide for the"
                    f" {'aside card' if aside else 'text column'} ({col_w:g} px)",
                    f"shorten `{d.id}`, split it into two blocks, or write it smaller",
                ),
                d.step,
            )
        return "text", box

    def _room_for_loops(self, flow: CahierFlow, eid: str, size: tuple[float, float]) -> None:
        """S13g: two circled texts one under the other: the second one comes down just enough
        for both loops to keep their roundest shape (`loop_start`) without touching (web:
        fitLoops tightens them otherwise)."""
        prev = flow.last_text
        if eid not in self.circled or prev is None:
            return
        if not any(self.boxes.get(c) == prev for c in self.circled):
            return
        top = loop_extent(Rect(TEXT_COL[0], 0.0, *size)).y  # the loop's top, from the box's
        flow.text_y = max(flow.text_y, loop_extent(prev).bottom - top + 1)

    def _place_note(self, flow: CahierFlow, d: Drawn) -> None:
        """A sticky note in cahier: its unfolded sheet, as a small figure of the figures column
        (S08e), top-aligned with the text being written."""
        from .resolve import note_body  # the player's own wrapping gives the sheet's height

        live = lambda px: lambda t: self.live(t, px)  # noqa: E731
        w = MARGE_COL[1]  # S08n: in `marge`; too tall there, in `figures` (as before)
        h = note_body(d.el, live, w)["h"]
        if h > FIGURE_MAX_H or self._annex_wide(d.step):  # R25: an answer zone: `visuel`
            w = NOTE_COL_W
            h = note_body(d.el, live, w)["h"]
        self.notes[d.id] = flow.note(h, d.id, w)
        if h > FIGURE_MAX_H:
            self.report(
                Problem(
                    "note_size",
                    self.step_id(d.step),
                    d.beat,
                    (d.id,),
                    f"note {d.id!r} is {h:.0f} px tall (at most {FIGURE_MAX_H:g} in cahier)",
                    f"shorten the lines of `{d.id}` or drop its sketch",
                ),
                d.step,
            )

    def _place(self) -> None:
        if self.cahier:
            self._place_cahier()
            return
        for d in sorted(self.drawn.values(), key=lambda d: d.order):
            el = d.el
            if not (isinstance(el, Question) or el.type in TEXT_TYPES):
                continue
            at = el.at
            if isinstance(at, Anchor):
                self.sizes[d.id] = self._size(d, ANCHOR_MAX_W)
                continue
            if isinstance(at, Center):
                w, h = self.sizes[d.id] = self._size(d, at.w)
                self.boxes[d.id] = Rect(at.center[0] - w / 2, at.center[1] - h / 2, w, h)
                continue
            zone = self.zones[d.board][at.zone]
            size = self._size(d, zone.w)
            bottoms = [
                self.boxes[i].bottom for i in d.before if self.zone_of.get(i) == (d.board, at.zone)
            ]
            box = place_in_zone(zone, max(bottoms) if bottoms else None, size)
            self.boxes[d.id] = box
            self.zone_of[d.id] = (d.board, at.zone)
            if box.bottom > zone.bottom + 0.5 or box.w > zone.w + 0.5:
                over = (
                    f"{box.bottom - zone.bottom:.0f} px too low"
                    if box.bottom > zone.bottom + 0.5
                    else f"{box.w - zone.w:.0f} px too wide"
                )
                self.report(
                    Problem(
                        "zone_overflow",
                        self.step_id(d.step),
                        d.beat,
                        (d.id,),
                        f"{d.id!r} overflows zone {at.zone!r} ({over})",
                        self._zone_suggestion(d, at.zone, box),
                    ),
                    d.step,
                )

    def zone_floor(self, d: Drawn, zone_id: str) -> float | None:
        """Bottom of the lowest text still written in a zone when `d` is drawn."""
        bottoms = [
            self.boxes[i].bottom for i in d.before if self.zone_of.get(i) == (d.board, zone_id)
        ]
        return max(bottoms) if bottoms else None

    def zone_box(self, d: Drawn, zone_id: str) -> Rect:
        """Where `d` would go in a zone: under the texts still written there."""
        zone = self.zones[d.board][zone_id]
        return place_in_zone(zone, self.zone_floor(d, zone_id), self._size(d, zone.w))

    def keeps_order(self, d: Drawn, from_zone: str, box: Rect) -> bool:
        """A text moved out of its zone must not go above the lines written there before it
        (the reading order of the zone)."""
        floor = self.zone_floor(d, from_zone)
        return floor is None or box.y >= floor - 0.5

    def _drawings_at(self, d: Drawn) -> list[tuple[str, Ink]]:
        """Inks of the elements visible when `d` is drawn (texts already placed included)."""
        for fr in self.tl.frames:
            if fr.step == d.step and fr.beat == d.beat and d.id in fr.visible:
                env = dict(fr.envs[0]) if fr.envs else {}
                out = []
                for i in fr.visible:
                    placed = i in self.boxes or i in self.sizes
                    if i == d.id or (self._is_text(self.drawn[i]) and not placed):
                        continue
                    ink = self.ink(i, env, fr.step, fr.beat)
                    if ink is not None and ink.bbox is not None:
                        out.append((i, ink))
                return out
        return []

    def _zone_suggestion(self, d: Drawn, zone_id: str, box: Rect) -> str:
        """Another zone with room under its lines, below the lines of `zone_id` written before
        (reading order) and free of drawings (a scene, an engine), else what to do."""
        drawings = None
        for zid, z in self.zones[d.board].items():
            if zid in (zone_id, "title"):
                continue
            there = self.zone_box(d, zid)
            if there.w > z.w + 0.5 or there.bottom > z.bottom + 0.5:
                continue
            if not self.keeps_order(d, zone_id, there):
                continue
            if drawings is None:
                drawings = self._drawings_at(d)
            r = self.shared.box_ink(there)
            if not any(ink.bbox.intersects(there) and intersects(ink, r) for _, ink in drawings):
                return f"use zone `{zid}` (free from y={there.y:.0f})"
        written = [i for i in d.before if self.zone_of.get(i) == (d.board, zone_id)]
        erase = f" ({', '.join(f'`{i}`' for i in written[-4:])})" if written else ""
        return (
            f"erase items of zone `{zone_id}` first{erase}, use a zone below its last line, "
            "or open a new board"
        )

    # -- ink --
    def ink(self, el_id: str, env: dict[str, float], step: int, beat: str) -> Ink | None:
        d = self.drawn.get(el_id)
        if d is None:  # an anchor (`at.near`) never drawn, e.g. a cell of a table left out
            return None
        el = d.el
        if el_id in self.boxes:
            box = self.boxes[el_id]
            if self.zone_of.get(el_id, (0, ""))[1] == "title":  # tilted about its center
                rise = box.w * math.sin(math.radians(abs(TITLE_TILT))) / 2
                slant = box.h * math.tan(math.radians(abs(TITLE_SLANT))) / 2
                box = Rect(box.x - slant, box.y - rise, box.w + 2 * slant, box.h + 2 * rise)
            return self.shared.box_ink(box)
        if isinstance(el, Question) or el.type in TEXT_TYPES:
            at = el.at
            if at.box is not None:  # in the frame of the figure of `near`, if any
                ox, oy = self.origin(at.near)
                bx, by, bw, bh = at.box
                return self.shared.box_ink(
                    place_near(Rect(bx + ox, by + oy, bw, bh), at.side, at.gap, self.sizes[el_id])
                )
            anchor = self.ink(at.near, env, step, beat)
            if anchor is None or anchor.bbox is None:
                return None
            return self.shared.box_ink(place_near(anchor.bbox, at.side, at.gap, self.sizes[el_id]))
        if el.type == "note":
            return None
        if el.type == "figure":  # its frame: what a text near the figure is placed against
            if el_id not in self.figures:
                return None
            # as shown (S08l: reduced by `fit`; S08n: or to its zone)
            f, fit = self.figures[el_id], self.shown.get(el_id, el.fit)
            return self.shared.box_ink(Rect(f.x, f.y, f.w * fit, f.h * fit))
        ox, oy = self.origin(el_id)
        key = (el_id, ox, oy, *(env[n] for n in self._relevant(el)))
        if key not in self.cache:
            try:
                ink = drawing_ink(el, self._val(env), self._axes, self.lang)
                self.cache[key] = ink.moved(ox, oy) if (ox or oy) else ink
            except ex.ExprError as err:
                self.cache[key] = None
                self.report(
                    Problem(
                        "expr",
                        self.step_id(step),
                        beat,
                        (el_id,),
                        str(err),
                        "guard the expression (max, clamp, if) for every value",
                    ),
                    step,
                )
        return self.cache[key]

    def _val(self, env: dict[str, float]):
        def val(v) -> float:
            if isinstance(v, int | float):
                return float(v)
            if isinstance(v, tuple):
                expr, extra = v
                return ex.evaluate(expr, {**env, **extra})
            return ex.evaluate(v, env)

        return val

    def _axes(self, axes_id: str) -> AxesMap:
        return AxesMap(self.drawn[axes_id].el)

    # -- checks --
    def check(self) -> list[Problem]:
        for issue in self.tl.issues:
            self.report(
                Problem(
                    "expr",
                    self.step_id(issue.step),
                    issue.beat,
                    (issue.name,),
                    issue.msg,
                    "keep defs defined on the variables' ranges",
                ),
                issue.step,
            )
        # a guide may touch the elements it links
        guided: set[frozenset] = {
            frozenset((d.el.id, link))
            for d in self.drawn.values()
            if getattr(d.el, "type", "") == "guide"
            for link in d.el.links
        }
        # declared overlaps (`step.overlaps`); a text keeps clear of the other's strokes even
        # then: it may lie on a fill, never be crossed by a line (S07c, "J(w)" on its curve)
        declared: set[frozenset] = set()
        self.declared_now = declared
        declared_upto = -1
        seen: set[tuple] = set()  # configurations (inks of the visible elements) already checked
        done: set[tuple] = set()  # (ids, inks, in scope) already checked in this pass
        memo = self.shared.pairs
        for fr in self.tl.frames:
            while declared_upto < fr.step:
                declared_upto += 1
                for ov in self.s.steps[declared_upto].overlaps:
                    declared.add(frozenset(ov.ids))
            areas = [] if self.cahier else reserved_areas(fr.board)
            scoped = fr.step >= self.scope
            ids = [
                i
                for i in fr.visible
                if getattr(self.drawn[i].el, "type", "") not in ("note", "figure")
            ]
            pairs = [
                (a, b)
                for a, b in itertools.combinations(ids, 2)
                if frozenset((a, b)) not in guided
                and (frozenset((a, b)) not in declared or self._one_text(a, b))
                and not (self.cahier and self._apart(a, b))
                and not self._joined(a, b)
            ]
            configs = []
            for env_t in fr.envs:
                inks = {i: self.ink(i, dict(env_t), fr.step, fr.beat) for i in ids}
                config = (fr.board, scoped, tuple(id(inks[i]) for i in ids), len(declared))
                if config not in seen:
                    seen.add(config)
                    configs.append(inks)
            if not configs:
                continue
            first = configs[0]
            moving = {i for i in ids if any(c[i] is not first[i] for c in configs[1:])}
            for n, inks in enumerate(configs):
                for i in ids:
                    key = (i, id(inks[i]), fr.board, scoped)
                    if key not in done:
                        done.add(key)
                        self._limits(i, inks[i], areas, fr, inks)
                for a, b in pairs:
                    if n and a not in moving and b not in moving:
                        continue  # both still: checked with the first sample
                    ia, ib = inks[a], inks[b]
                    if ia is None or ib is None:
                        continue
                    of = getattr(self.drawn[a].el, "of", None)
                    if frozenset((a, b)) in declared:  # a text and a drawing: the drawing's
                        if self._is_text(self.drawn[a]):  # strokes against the letters
                            ia, ib = _letters(ia), self._strokes(ib)
                        else:
                            ia, ib = self._strokes(ia), _letters(ib)
                    elif of is not None and of == getattr(self.drawn[b].el, "of", None):
                        ta, tb = self._is_text(self.drawn[a]), self._is_text(self.drawn[b])
                        if not (ta or tb):
                            continue  # the drawings of one engine connect by design
                        if ta != tb:  # a text in a filled piece (box, bar): its strokes only
                            if ta:
                                ib = self._strokes(ib)
                            else:
                                ia = self._strokes(ia)
                    pk = (id(ia), id(ib))
                    key = (a, b, pk, scoped)
                    if key in done:
                        continue
                    done.add(key)
                    if pk not in memo:
                        memo[pk] = intersects(ia, ib)
                    if memo[pk]:
                        self._overlap(a, b, ia, ib, fr, inks)
        self._check_marks()
        self._check_t4()
        return list(self.problems.values())

    def _check_t4(self) -> None:
        """T4 (tableau-design.md, section 5): what the code refuses on the board:
        - `duplicate`: the same content written twice in a step, in two zones (an aside, then
          the column: a block of one zone may come back in it, a step may recall a formula);
        - `axes`: a graph without ticks and without any axis name (a qualitative sketch
          names its axes).
        Only on a board in four zones (`Header.quatre_zones`): old lessons stay readable."""
        if not getattr(self.header, "quatre_zones", False):
            return
        seen: dict[tuple[int, str], str] = {}  # (step, content) -> the first element writing it
        for d in sorted(self.drawn.values(), key=lambda d: d.order):
            el = d.el
            kind = getattr(el, "type", "")
            if kind == "axes":
                # a sketch may go without numbers when its axes are named (« coût », « temps »)
                bare = not el.ticks and not (el.xlabel or el.ylabel)
                if bare:
                    self.report(
                        Problem(
                            "axes",
                            self.step_id(d.step),
                            d.beat,
                            (d.id,),
                            f"the graph {d.id!r} has no ticks and no axis name",
                            "keep `ticks` and name the axes (`xlabel`, `ylabel`)",
                        ),
                        d.step,
                    )
                continue
            if kind not in ("text", "math", "list") or d.id.startswith(PROGRAMME_ID):
                continue
            if getattr(el, "at", None) is not None or getattr(el, "in_", None):
                continue  # a label of a figure names what it points at: not a block
            key = _content_key(el)
            if len(key) < DUPLICATE_MIN:
                continue
            first = seen.setdefault((d.step, key), d.id)
            if first != d.id and written_zone(self.drawn[first].el) != written_zone(el):
                self.report(
                    Problem(
                        "duplicate",
                        self.step_id(d.step),
                        d.beat,
                        (d.id, first),
                        f"{d.id!r} writes again what {first!r} already wrote",
                        f"write it once: drop `{d.id}` or say it instead",
                    ),
                    d.step,
                )

    def _apart(self, a: str, b: str) -> bool:
        """Cahier: two elements the layout keeps apart (blocks, different figures)."""
        fa, fb = self.fig_of.get(a), self.fig_of.get(b)
        if fa is not None and fb is not None:
            return fa != fb
        flow_a, flow_b = a in self.flow_ids, b in self.flow_ids
        return (flow_a and flow_b) or (flow_a and fb is not None) or (flow_b and fa is not None)

    def whole_box(self, el_id: str, inks: dict) -> str:
        """Box of the engine of a piece, or of a `use`, for the model to see where it lies."""
        el = self.drawn[el_id].el
        of = getattr(el, "of", None)
        if of:
            name = of
            members = [i for i in inks if getattr(self.drawn[i].el, "of", None) == of]
        elif getattr(el, "type", "") in ("use", "group"):  # a `use` is expanded to a group
            name, members = el_id, [el_id]
        else:
            return ""
        boxes = [inks[i].bbox for i in members if inks[i] is not None and inks[i].bbox is not None]
        if not boxes:
            return ""
        x, y = min(b.x for b in boxes), min(b.y for b in boxes)
        r, b = max(b.right for b in boxes), max(b.bottom for b in boxes)
        ox, oy = self.origin(el_id)  # a figure's drawings: in its local frame
        return f"`{name}` box (x={x - ox:.0f}, y={y - oy:.0f}, w={r - x:.0f}, h={b - y:.0f})"

    def _boxes_note(self, ids: tuple[str, ...], inks: dict | None) -> str:
        if inks is None:
            return ""
        notes = list(dict.fromkeys(n for n in (self.whole_box(i, inks) for i in ids) if n))
        return f"; {'; '.join(notes)}" if notes else ""

    def _limits(self, el_id: str, ink: Ink | None, areas, fr, inks: dict | None = None) -> None:
        if ink is None or ink.bbox is None:
            return
        b = ink.bbox
        box, fig = self.frame(el_id)
        if not (
            b.x >= box.x - 0.5
            and b.y >= box.y - 0.5
            and b.right <= box.right + 0.5
            and b.bottom <= box.bottom + 0.5
        ):
            moves = [
                (box.x - b.x, "right"),
                (b.right - box.right, "left"),
                (box.y - b.y, "down"),
                (b.bottom - box.bottom, "up"),
            ]
            px, where = max(moves)
            if fig is None:
                kind, msg = "out_of_board", f"{el_id!r} goes {px:.0f} px outside the board"
            else:
                kind = "out_of_figure"
                msg = (
                    f"{el_id!r} goes {px:.0f} px outside figure {fig!r}"
                    f" (local frame 0..{box.w:g} x 0..{box.h:g})"
                )
                # it would fit a larger figure (S08o: on any side; a text's own moves are
                # tried first, its figure grows only if they fail)
                where_to = self.text_overflow if self._is_text(self.drawn[el_id]) else self.overflow
                need = where_to.get(fig, (0.0, 0.0, 0.0, 0.0))
                where_to[fig] = (
                    max(need[0], b.right - box.x),
                    max(need[1], b.bottom - box.y),
                    max(need[2], box.x - b.x),
                    max(need[3], box.y - b.y),
                )
            suggest = self._move(el_id, px + CLEAR, where)
            if fig is not None and where in ("left", "up") and not self._is_text(self.drawn[el_id]):
                suggest += f", or make figure `{fig}` larger"
            self.report(
                Problem(
                    kind,
                    self.step_id(fr.step),
                    fr.beat,
                    (el_id,),
                    msg + self._boxes_note((el_id,), inks),
                    suggest,
                ),
                fr.step,
            )
        for name, area in areas:
            if not b.intersects(area):
                continue
            key = (id(ink), name)
            if key not in self.shared.areas:
                self.shared.areas[key] = intersects(ink, self.shared.box_ink(area))
            if self.shared.areas[key]:
                moves = [
                    (area.right - b.x, "right"),
                    (b.right - area.x, "left"),
                    (area.bottom - b.y, "down"),
                    (b.bottom - area.y, "up"),
                ]
                moves = [m for m in moves if self._room(b, m)]
                px, where = min(moves) if moves else (0, "")
                self.report(
                    Problem(
                        "reserved",
                        self.step_id(fr.step),
                        fr.beat,
                        (el_id,),
                        f"{el_id!r} is in the {name}" + self._boxes_note((el_id,), inks),
                        self._move(el_id, px + CLEAR, where),
                    ),
                    fr.step,
                )

    @staticmethod
    def _room(b: Rect, move: tuple[float, str], box: Rect = BOARD) -> bool:
        px, where = move
        if where == "right":
            return b.right + px <= box.right
        if where == "left":
            return b.x - px >= box.x
        if where == "down":
            return b.bottom + px <= box.bottom
        return b.y - px >= box.y

    def _move(self, el_id: str, px: float, where: str) -> str:
        if not where:
            return f"make `{el_id}` smaller"
        el = self.drawn[el_id].el
        if isinstance(getattr(el, "at", None), Center):
            hint = " (or widen its engine)" if getattr(el, "of", None) else ""
            return f"move the center of `{el_id}` {px:.0f} px {where}{hint}"
        if el_id in self.flow_ids:  # a block of the text column (cahier)
            return (
                f"shorten `{el_id}` or split it into two blocks (the text column is"
                f" {TEXT_COL[1]:g} px wide)"
            )
        if el_id in self.zone_of:  # a text placed in a zone (not `center`, not `near`)
            d = self.drawn[el_id]
            return self._zone_suggestion(d, self.zone_of[el_id][1], self.boxes[el_id])
        if isinstance(el, Question) or el.type in TEXT_TYPES:
            return f"place `{el_id}` on another side of `{el.at.near}`, or increase gap"
        return f"move `{el_id}` {px:.0f} px {where}"

    def _overlap(self, a: str, b: str, ia: Ink, ib: Ink, fr, inks: dict | None = None) -> None:
        da, db = self.drawn[a], self.drawn[b]
        # The element to move: the text if only one is a text, else the one drawn last.
        texts = [d for d in (da, db) if self._is_text(d)]
        mover = texts[0] if len(texts) == 1 else max(da, db, key=lambda d: d.order)
        other = db if mover is da else da
        m, o = (ia, ib) if mover is da else (ib, ia)
        mb, ob = m.bbox, o.bbox
        moves = [
            (ob.right - mb.x, "right"),
            (mb.right - ob.x, "left"),
            (ob.bottom - mb.y, "down"),
            (mb.bottom - ob.y, "up"),
        ]
        frame = self.frame(mover.id)[0]
        moves = [mv for mv in moves if self._room(mb, mv, frame)] or moves
        px, where = min(moves)
        if mover.id in self.zone_of:  # a text placed in a zone; `center` texts have no zone
            zone_id = self.zone_of[mover.id][1]
            suggest = self._zone_suggestion(mover, zone_id, self.boxes[mover.id])
            suggest += f"; or erase `{other.id}` before"
        else:
            suggest = self._move(mover.id, px + CLEAR, where)
            if not self._is_text(mover):
                suggest += f", or declare the overlap with `{other.id}` if wanted"
        ids = (da.id, db.id) if da.order < db.order else (db.id, da.id)
        self.report(
            Problem(
                "overlap",
                self.step_id(fr.step),
                fr.beat,
                ids,
                f"{ids[0]!r} and {ids[1]!r} overlap"
                + self._boxes_note(ids, inks)
                + (
                    " (declared, but a line crosses the text: a declared overlap lets a text"
                    " lie on a fill, never on a stroke)"
                    if frozenset(ids) in self.declared_now
                    else ""
                ),
                suggest,
            ),
            fr.step,
        )

    def _strokes(self, ink: Ink) -> Ink:
        """The ink without its fills (cached: the memo of overlaps keys on ids)."""
        got = self.shared.strokes.get(id(ink))
        if got is None:
            got = self.shared.strokes[id(ink)] = (ink, Ink(segs=ink.segs))
        return got[1]

    def _joined(self, a: str, b: str) -> bool:
        """S11d: two straight lines of one frame that only meet at a shared end (the sides of
        a frame or of a circuit): not an overlap. Collinear lines going the same way from the
        shared end do overlap."""
        ea, eb = self.drawn[a].el, self.drawn[b].el
        if getattr(ea, "type", "") != "line" or getattr(eb, "type", "") != "line":
            return False
        if getattr(ea, "in_", None) != getattr(eb, "in_", None):
            return False
        try:
            pa = [(float(ea.x1), float(ea.y1)), (float(ea.x2), float(ea.y2))]
            pb = [(float(eb.x1), float(eb.y1)), (float(eb.x2), float(eb.y2))]
        except (TypeError, ValueError):
            return False  # an end moves with a variable: the usual check
        for i, j in itertools.product(range(2), range(2)):
            if math.dist(pa[i], pb[j]) > JOIN_PX:
                continue
            o = pa[i]
            ua = (pa[1 - i][0] - o[0], pa[1 - i][1] - o[1])
            ub = (pb[1 - j][0] - o[0], pb[1 - j][1] - o[1])
            na, nb = math.hypot(*ua), math.hypot(*ub)
            if na < 1 or nb < 1:
                return False
            cross = (ua[0] * ub[1] - ua[1] * ub[0]) / (na * nb)
            dot = ua[0] * ub[0] + ua[1] * ub[1]
            return abs(cross) > JOIN_SIN or dot < 0
        return False

    def _one_text(self, a: str, b: str) -> bool:
        return self._is_text(self.drawn[a]) != self._is_text(self.drawn[b])

    @staticmethod
    def _is_text(d: Drawn) -> bool:
        return isinstance(d.el, Question) or d.el.type in TEXT_TYPES


# --- Automatic fixes -----------------------------------------------------------------------------


def _band(p: _Pass, other: str, el_id: str) -> Rect | None:
    """Box swept by `other` while `el_id` is visible (S08l): its box over every sampled moment
    (the whole path of a moving drawing)."""
    rects = []
    for fr in p.tl.frames:
        if other not in fr.visible or el_id not in fr.visible:
            continue
        for env in fr.envs:
            ink = p.ink(other, dict(env), fr.step, fr.beat)
            if ink is not None and ink.bbox is not None:
                rects.append(ink.bbox)
    if not rects:
        return None
    x, y = min(r.x for r in rects), min(r.y for r in rects)
    return Rect(x, y, max(r.right for r in rects) - x, max(r.bottom for r in rects) - y)


def _center_moves(p: _Pass, el_id: str, problem: Problem | None):
    """A label centered on a point of a figure (S08l): shifted off the other label it touches,
    out of the band swept by a moving drawing, or back inside its figure; nearest move first."""
    d = p.drawn[el_id]
    at, box = d.el.at, p.boxes.get(el_id)
    if box is None or problem is None or getattr(d.el, "of", None):
        return []  # laid out by an engine
    frame = p.frame(el_id)[0]
    shifts: list[tuple[float, float]] = []
    if problem.type in ("out_of_figure", "out_of_board"):
        dx = max(frame.x - box.x, 0) or min(frame.right - box.right, 0)
        dy = max(frame.y - box.y, 0) or min(frame.bottom - box.bottom, 0)
        shifts.append(
            (dx + math.copysign(2, dx) if dx else 0, dy + math.copysign(2, dy) if dy else 0)
        )
    elif problem.type == "overlap":
        for other in problem.ids:
            if other == el_id:
                continue
            band = _band(p, other, el_id)
            if band is None:
                continue
            shifts += [
                (0, band.y - box.bottom - CLEAR),
                (0, band.bottom - box.y + CLEAR),
                (band.x - box.right - CLEAR, 0),
                (band.right - box.x + CLEAR, 0),
            ]
    out = []
    for dx, dy in sorted(shifts, key=lambda m: abs(m[0]) + abs(m[1])):
        moved = Rect(box.x + dx, box.y + dy, box.w, box.h)
        if not (dx or dy) or not (
            moved.x >= frame.x - 0.5
            and moved.y >= frame.y - 0.5
            and moved.right <= frame.right + 0.5
            and moved.bottom <= frame.bottom + 0.5
        ):
            continue
        cx, cy = round(at.center[0] + dx, 1), round(at.center[1] + dy, 1)
        desc = f"at.center: ({at.center[0]:g}, {at.center[1]:g}) -> ({cx:g}, {cy:g})"
        out.append(("at", Center(center=(cx, cy), w=at.w), desc))
    return out


def _candidates(p: _Pass, el_id: str, problem: Problem | None = None):
    """Small changes to a text: (field, new value, description)."""
    d = p.drawn[el_id]
    at = d.el.at
    if at is None:  # a block of the text column (cahier): one size smaller
        size = getattr(d.el, "size", None)
        if size in SIZES_DOWN:
            return [("size", SIZES_DOWN[size], f"size: {size} -> {SIZES_DOWN[size]}")]
        return []
    if isinstance(at, Center):
        return _center_moves(p, el_id, problem)
    if isinstance(at, Anchor):
        tried = []
        fig = p.fig_of.get(el_id) if problem is not None else None
        sure = _anchor_box(p, el_id) if fig is not None else None
        for extra in GAP_STEPS:
            for side in (at.side, *[s for s in SIDES if s != at.side]):
                if extra == 0 and side == at.side:
                    continue
                gap = min(at.gap + extra, 200)
                desc = []
                if side != at.side:
                    desc.append(f"at.side: {at.side} -> {side}")
                if gap != at.gap:
                    desc.append(f"at.gap: {at.gap:g} -> {gap:g}")
                if sure is not None:  # R5: a label of a figure never tried out of it
                    near_box, size, frame = sure
                    if not _inside(place_near(near_box, side, gap, size), frame):
                        continue
                tried.append(
                    ("at", Anchor(near=at.near, side=side, gap=gap, box=at.box), ", ".join(desc))
                )
        if fig is not None and problem.type in ("out_of_figure", "overlap"):
            if not _follows(p, el_id):  # M4: a label of a moving point stays `near` it
                tried += _label_spots(p, el_id, fig, problem)  # R5
        return tried
    zones = p.zones[d.board]
    here = zones[at.zone]

    def dist(z: Rect) -> float:
        return abs(z.x + z.w / 2 - here.x - here.w / 2) + abs(z.y + z.h / 2 - here.y - here.h / 2)

    width = p.boxes[el_id].w if el_id in p.boxes else 0.0
    others = [zid for zid in zones if zid not in (at.zone, "title") and zones[zid].w >= width]
    # never above the lines written before it in its zone: the reading order stays
    others = [zid for zid in others if p.keeps_order(d, at.zone, p.zone_box(d, zid))]
    others.sort(key=lambda z: dist(zones[z]))
    return [("at", InZone(zone=zid), f"at.zone: {at.zone} -> {zid}") for zid in others]


def _set(el, name: str | tuple, value):
    """Set one field (or several: a tuple of names and a tuple of values); the old value(s)."""
    if isinstance(name, tuple):
        return tuple(_set(el, n, v) for n, v in zip(name, value, strict=True))
    old = getattr(el, name)
    setattr(el, name, value)
    return old


def _inside(box: Rect, frame: Rect) -> bool:
    return (
        box.x >= frame.x - 0.5
        and box.y >= frame.y - 0.5
        and box.right <= frame.right + 0.5
        and box.bottom <= frame.bottom + 0.5
    )


def _first_env(p: _Pass, el_id: str):
    for fr in p.tl.frames:
        if el_id in fr.visible and fr.envs:
            return dict(fr.envs[0]), fr.step, fr.beat
    return None


def _anchor_box(p: _Pass, el_id: str) -> tuple[Rect, tuple[float, float], Rect] | None:
    """(box of what a label is placed near, size of the label, frame of its figure)."""
    d = p.drawn[el_id]
    at, size = d.el.at, p.sizes.get(el_id)
    got = _first_env(p, el_id)
    if size is None or got is None:
        return None
    if at.box is not None:
        ox, oy = p.origin(at.near)
        bx, by, bw, bh = at.box
        near = Rect(bx + ox, by + oy, bw, bh)
    else:
        ink = p.ink(at.near, *got)
        if ink is None or ink.bbox is None:
            return None
        near = ink.bbox
    return near, size, p.frame(el_id)[0]


LABEL_PAD = 4  # room kept between a label moved by the code and the edge of its figure
SPOTS_MAX = 3  # free places tried for a label (R5)


def _label_spots(p: _Pass, el_id: str, fig: str, problem: Problem):
    """R5 (essai du 10/12, point 46): a label of a figure that the moves of its anchor cannot
    place (too wide for any side, every side taken) is centered by the code on a point of its
    figure (`at.center`, local frame, `in` the figure): next to its anchor, brought back inside
    the frame (wrapped narrower if it is wider than the figure), then the free places nearest
    to it (none of the other drawings of the figure there while it is shown)."""
    got = _anchor_box(p, el_id)
    if got is None:
        return []
    near, size, frame = got
    d = p.drawn[el_id]
    at = d.el.at
    room = frame.w - 2 * LABEL_PAD
    wrap = ANCHOR_MAX_W
    if size[0] > room:  # wider than its figure: wrapped narrower (more lines)
        wrap = room
        size = p._size(d, wrap)
        if size[0] > room + 0.5 or size[1] > frame.h - 2 * LABEL_PAD:
            return []
    ox, oy = p.origin(el_id)
    w, h = size

    def clamp(box: Rect) -> Rect:
        x = min(max(box.x, frame.x + LABEL_PAD), frame.right - LABEL_PAD - w)
        y = min(max(box.y, frame.y + LABEL_PAD), frame.bottom - LABEL_PAD - h)
        return Rect(x, y, w, h)

    def candidate(box: Rect, why: str):
        cx, cy = round(box.x + w / 2 - ox, 1), round(box.y + h / 2 - oy, 1)
        place = Center(center=(cx, cy), w=math.ceil(wrap))
        return (("at", "in_"), (place, fig), f"at: near {at.near} -> center ({cx:g}, {cy:g}) {why}")

    out, seen = [], set()
    sides = (at.side, *[s for s in SIDES if s != at.side])
    for side in sides:
        box = clamp(place_near(near, side, at.gap, size))
        key = (round(box.x), round(box.y))
        if key not in seen:
            seen.add(key)
            out.append(candidate(box, f"({side} of it, inside the figure)"))
    obstacles = [
        band
        for other, f in p.fig_of.items()
        if f == fig and other != el_id and other in p.drawn
        for band in [_band(p, other, el_id)]
        if band is not None
    ]
    start = clamp(place_near(near, at.side, at.gap, size))
    spots = []
    step = 12.0
    xs = int((frame.w - w) // step) + 1
    ys = int((frame.h - h) // step) + 1
    for i in range(max(xs, 1)):
        for j in range(max(ys, 1)):
            box = Rect(frame.x + LABEL_PAD + i * step, frame.y + LABEL_PAD + j * step, w, h)
            if not _inside(box, frame):
                continue
            grown = Rect(box.x - CLEAR / 2, box.y - CLEAR / 2, w + CLEAR, h + CLEAR)
            if any(grown.intersects(o) for o in obstacles):
                continue
            spots.append((abs(box.x - start.x) + abs(box.y - start.y), box))
    for _, box in sorted(spots, key=lambda s: s[0])[:SPOTS_MAX]:
        out.append(candidate(box, "(a free place of the figure)"))
    return out


def _movable(p: _Pass, problem: Problem) -> list[str]:
    """Texts of the problem that the code may move (in scope)."""
    out = [
        i
        for i in problem.ids
        if i in p.drawn
        and p.drawn[i].step >= p.scope
        and _Pass._is_text(p.drawn[i])
        and i not in p.tl.sections  # rebuilt at each replay
    ]
    # Texts near an element first (smallest change), then the last drawn first.
    return sorted(out, key=lambda i: (i in p.boxes, -p.drawn[i].order))


def _geometry(scenario: Scenario, scope: int, fix: bool) -> tuple[list[Fix], list[Problem]]:
    """Check, then fix small cases one at a time while the error count goes down. A figure
    grows first to hold its drawings; (S08o) a label still out of its figure after the moves
    makes it grow too."""
    shared = _Shared()
    fixes: list[Fix] = []
    first = _Pass(scenario, scope, shared)
    problems = first.check()
    # M4: where each text of this step was placed `near` (a move of the fixes may center it)
    anchors = {
        i: d.el.at
        for i, d in first.drawn.items()
        if d.step >= scope and isinstance(getattr(d.el, "at", None), Anchor)
    }
    if fix and first.overflow and _grow_figures(first, fixes, first.overflow):
        problems = _Pass(scenario, scope, shared).check()
    budget = MAX_TRIALS if fix else 0
    problems, budget = _fix_loop(scenario, scope, shared, problems, fixes, budget)
    if fix and any(p.type == "out_of_figure" for p in problems):
        last = _Pass(scenario, scope, shared)
        last.check()
        needs = dict(last.overflow)
        for fig, t in last.text_overflow.items():
            d = needs.get(fig, (0.0, 0.0, 0.0, 0.0))
            needs[fig] = tuple(max(a, b) for a, b in zip(d, t, strict=True))
        if needs and _grow_figures(last, fixes, needs):
            problems = _Pass(scenario, scope, shared).check()
            problems, budget = _fix_loop(scenario, scope, shared, problems, fixes, budget)
    for _ in range(DECLARE_ROUNDS if fix else 0):  # G1: a declared pair may uncover the next
        if not any(p.type == "overlap" for p in problems):
            break
        if not _declare_overlaps(_Pass(scenario, scope, shared), problems, fixes):
            break
        problems = _Pass(scenario, scope, shared).check()
        problems, budget = _fix_loop(scenario, scope, shared, problems, fixes, budget)
    if fix and any(p.type == "overlap" for p in problems):  # M4: labels placed by the code
        problems = _place_labels(scenario, scope, shared, problems, fixes, anchors)
        if any(p.type == "overlap" for p in problems):
            _precise(scenario, scope, shared, problems)
    return fixes, problems


DECLARE_ROUNDS = 4


AUTO_OVERLAP_WHY = "dessins d'une même figure qui se touchent (déclaré par le code)"
MAX_OVERLAPS = 40  # Step.overlaps


def _declare_overlaps(p: _Pass, problems: list[Problem], fixes: list[Fix]) -> bool:
    """G1: two drawings (no text) of one figure that touch are drawn so on purpose (the axes
    and their curve, a ball on its track, the rim of a cone and its sides): the overlap is
    declared by the code, in the step of the later one, instead of an error sent back to the
    model. Never for a text (moved by `_fix_loop`), never for two symbols (`use`: a misplaced
    piece), never between figures or on the free board."""
    added = False
    for problem in problems:
        if problem.type != "overlap" or len(problem.ids) != 2:
            continue
        a, b = (p.drawn.get(i) for i in problem.ids)
        if a is None or b is None or _Pass._is_text(a) or _Pass._is_text(b):
            continue
        fig = p.fig_of.get(a.id)
        if fig is None or fig != p.fig_of.get(b.id):
            continue
        symbols = ("use", "group")  # a `use` is expanded to a group
        if getattr(a.el, "type", "") in symbols and getattr(b.el, "type", "") in symbols:
            continue
        later = max(a.step, b.step)
        if later < p.scope:
            # M3 (bench « visuel » of 14/12, the derivative: point `b` at (1 + h, (1 + h)^2)
            # reaching `a` while h goes to 0, refused 4 times): two drawings of earlier steps
            # brought together now by a variable: declared in the step where they meet (the
            # model cannot move what earlier steps drew)
            at = next((i for i, st in enumerate(p.s.steps) if st.id == problem.step), -1)
            if at < p.scope or not (p.moved(a) or p.moved(b)):
                continue
            later = at
        step = p.s.steps[later]
        if len(step.overlaps) >= MAX_OVERLAPS:
            continue
        ids = tuple(sorted((a.id, b.id)))
        if any(set(o.ids) == set(ids) for o in step.overlaps):
            continue
        step.overlaps.append(Overlap(ids=ids, why=AUTO_OVERLAP_WHY))
        fixes.append(Fix(step.id, ids[1], f"overlap of {ids[0]!r} and {ids[1]!r} declared"))
        added = True
    return added


# --- M4: labels placed by the code ------------------------------------------------------------
# Bench « visuel » of 14/12 (Haiku, the derivative and the RAG): a label that overlaps another
# was refused three times, the model copying the same place at each repair. A label or a short
# text placed `near` an element is now moved by the code to the first free place around its
# anchor (its sides, then a larger gap; a short arrow `points_to` when it goes far); it stays
# `near` its anchor, so a label of a moving point still follows it. A shape, a curve or a block
# of the text column keeps the refusal; when the refusal stays, its message proposes a place
# that the code checked free (or the erase of a text written in an earlier step).

LABEL_CHARS = 48  # a label or a short text: at most this many characters
LABEL_GAPS = (8, 16, 28, 44, 64, 88, 120, 160)  # gaps tried around the anchor, nearest first
LABEL_ROUNDS = 4  # labels placed by the code in one validation
LABEL_TRIALS = 36  # trial passes for one label (4 sides x 9 gaps)
LABEL_BUDGET = 80  # trial passes for all the labels of one validation
LABEL_EDGES = 3  # places just out of a figure of this step tried with the figure grown
SUGGEST_GAPS = (8, 16, 28, 44)  # gaps tried near another element for a proposed place
SUGGEST_ANCHORS = 3  # other elements tried as anchors of a proposed place
SUGGEST_TRIALS = 24  # trial passes to find the place proposed in one message
SUGGEST_PROBLEMS = 2  # messages made precise with a searched place in one validation
LABEL_MOVED = "label moved"


def _short(el) -> bool:
    """A label or a short text (not a question, not an engine's piece, not an aside)."""
    if isinstance(el, Question) or getattr(el, "of", None) or getattr(el, "aside", False):
        return False
    if el.type == "text":
        return len(plain_text(el.text)) <= LABEL_CHARS
    if el.type == "math":
        return len(el.tex) <= LABEL_CHARS
    return False


def _label(p: _Pass, el_id: str, anchors: dict | None = None) -> bool:
    """M4: a label of this step that the code may place: a short text `near` an element (or
    written `near` one and centered by a fix of this validation: `anchors`)."""
    d = p.drawn.get(el_id)
    at = getattr(d.el, "at", None) if d is not None else None
    return (
        d is not None
        and d.step >= p.scope
        and (isinstance(at, Anchor) or (isinstance(at, Center) and el_id in (anchors or {})))
        and el_id not in p.tl.sections
        and _short(d.el)
    )


def _follows(p: _Pass, el_id: str) -> bool:
    """M4: the text is placed near something that moves (a point bound to a variable, or a
    label of one): a place in the figure (`center`) would leave it behind."""
    seen: set[str] = set()
    at = getattr(p.drawn[el_id].el, "at", None)
    while isinstance(at, Anchor):
        near = at.near.split(".")[0]
        d = p.drawn.get(near)
        if d is None or near in seen:
            return False
        if p.moved(d):
            return True
        seen.add(near)
        at = getattr(d.el, "at", None)
    return False


def _spots(at: Anchor, near: str | None = None, gaps: tuple = LABEL_GAPS):
    """Places around an anchor, nearest first: the other sides at the same gap, then each gap."""
    near = near or at.near
    same = near == at.near
    order = [at.gap, *[g for g in gaps if g != at.gap]] if same else list(gaps)
    for gap in order:
        for side in (at.side, *[x for x in SIDES if x != at.side]):
            if same and gap == at.gap and side == at.side:
                continue
            yield Anchor(near=near, side=side, gap=gap, box=at.box if same else None)


def _try_place(
    scenario: Scenario,
    scope: int,
    shared: _Shared,
    d: Drawn,
    place,
    keys: set,
    edges: list | None = None,
) -> list[Problem] | None:
    """The problems with the text at `place`, if it is free there (nothing of it, nothing new).
    `edges` receives the places only out of its figure (a figure of this step may grow)."""
    old = _set(d.el, "at", place)
    try:
        trial = _Pass(scenario, scope, shared).check()
    finally:
        _set(d.el, "at", old)
    mine = [t for t in trial if d.id in t.ids]
    if not {t.key for t in trial if d.id not in t.ids} <= keys:
        return None
    if mine:
        if edges is not None and all(t.type == "out_of_figure" for t in mine):
            edges.append(place)
        return None
    return trial


def _grown_place(
    scenario: Scenario, scope: int, shared: _Shared, d: Drawn, place, keys: set, fixes: list
) -> list[Problem] | None:
    """M4: the label at a place just out of its figure, the figure grown to hold it (a figure
    of this step only, `_grow_figures`); everything put back if it is still not free."""
    fig = _Pass(scenario, scope, shared).fig_of.get(d.id)
    figure = _Pass(scenario, scope, shared).drawn.get(fig) if fig else None
    if figure is None or figure.step < scope:
        return None
    el = figure.el
    before = (el.w, el.h, el.fit, el.shift)
    old = _set(d.el, "at", place)
    trial = None
    try:
        p = _Pass(scenario, scope, shared)
        p.check()
        needs = {f: t for f, t in p.text_overflow.items() if f == fig}
        got: list[Fix] = []
        if needs and _grow_figures(p, got, needs):
            trial = _Pass(scenario, scope, shared).check()
            if any(d.id in t.ids for t in trial) or not {t.key for t in trial} <= keys:
                trial = None
    finally:
        _set(d.el, "at", old)
        if trial is None:
            el.w, el.h, el.fit, el.shift = before
    if trial is not None:
        fixes += got
    return trial


def _place_desc(at: Anchor) -> str:
    return f'"at": {{"near": "{at.near}", "side": "{at.side}", "gap": {at.gap:g}}}'


def _place_labels(
    scenario: Scenario,
    scope: int,
    shared: _Shared,
    problems: list[Problem],
    fixes: list[Fix],
    anchors: dict[str, Anchor],
) -> list[Problem]:
    """M4: each label of an overlap goes to the first free place around its anchor (the one it
    was written near, when a fix of this validation centered it in its figure)."""
    tried: set[str] = set()
    budget = LABEL_BUDGET
    for _ in range(LABEL_ROUNDS):
        base = _Pass(scenario, scope, shared)
        target, why = None, None
        for problem in problems:
            if problem.type != "overlap":
                continue
            ids = [i for i in problem.ids if i not in tried and _label(base, i, anchors)]
            if ids:
                target, why = max(ids, key=lambda i: base.drawn[i].order), problem
                break
        if target is None:
            break
        tried.add(target)
        d = base.drawn[target]
        at = d.el.at if isinstance(d.el.at, Anchor) else anchors[target]
        keys = {t.key for t in problems if target not in t.ids}
        found, edges = None, []
        for n, place in enumerate(_spots(at)):
            if n >= LABEL_TRIALS or budget <= 0:
                break
            budget -= 1
            trial = _try_place(scenario, scope, shared, d, place, keys, edges)
            if trial is not None:
                found = (place, trial)
                break
        grown: list[Fix] = []
        for place in edges[:LABEL_EDGES] if found is None else []:
            budget -= 1
            trial = _grown_place(scenario, scope, shared, d, place, keys, grown)
            if trial is not None:
                found = (place, trial)
                break
        if found is None:
            continue
        place, problems = found
        if not isinstance(d.el.at, Anchor):  # back near its anchor: the centering is undone
            fixes[:] = [f for f in fixes if not (f.id == target and "-> center" in f.msg)]
        _set(d.el, "at", place)
        fixes += grown
        desc = [f"side: {at.side} -> {place.side}"] if place.side != at.side else []
        if place.gap != at.gap:
            desc.append(f"gap: {at.gap:g} -> {place.gap:g}")
        far = place.gap >= ANNOTATE_GAP and place.gap > at.gap and "." not in place.near
        if far and hasattr(d.el, "points_to") and d.el.points_to is None:
            d.el.points_to = place.near  # the player draws a short arrow to its anchor
            desc.append(f"arrow to `{place.near}`")
        fixes.append(
            Fix(
                scenario.steps[d.step].id,
                target,
                f"{LABEL_MOVED} near `{at.near}`: {', '.join(desc)} (was: {why.msg})",
            )
        )
    return problems


def _neighbours(p: _Pass, el_id: str) -> list[str]:
    """Drawings of the text's figure on the board when it is written, nearest to its anchor
    first: other anchors for a proposed place."""
    fig = p.fig_of.get(el_id)
    at = p.drawn[el_id].el.at
    got = _first_env(p, el_id)
    if fig is None or got is None:
        return []
    env, step, beat = got
    frame = next((fr for fr in p.tl.frames if el_id in fr.visible), None)
    visible = frame.visible if frame is not None else ()

    def centre(i: str) -> tuple[float, float] | None:
        ink = p.ink(i, dict(env), step, beat)
        if ink is None or ink.bbox is None:
            return None
        return ink.bbox.x + ink.bbox.w / 2, ink.bbox.y + ink.bbox.h / 2

    here = centre(at.near.split(".")[0])
    out = []
    for i, f in p.fig_of.items():
        if f != fig or i in (el_id, at.near) or i not in visible or i not in p.drawn:
            continue
        if p._is_text(p.drawn[i]) or getattr(p.drawn[i].el, "type", "") in ("axes", "group"):
            continue
        c = centre(i)
        if c is not None:
            out.append((math.dist(c, here) if here else 0.0, p.drawn[i].order, i))
    return [i for _, _, i in sorted(out)][:SUGGEST_ANCHORS]


def _proposal(scenario: Scenario, scope: int, shared: _Shared, el_id: str, problems) -> str:
    """A place checked free for a text of this step: near its own anchor (a text the code does
    not move), else near another drawing of its figure. "" when there is none."""
    base = _Pass(scenario, scope, shared)
    d = base.drawn[el_id]
    at = d.el.at
    keys = {t.key for t in problems if el_id not in t.ids}
    places = [] if _label(base, el_id) else list(_spots(at))  # a label: tried by the code
    for other in _neighbours(base, el_id):
        places += list(_spots(at, other, SUGGEST_GAPS))
    for place in places[:SUGGEST_TRIALS]:
        if _try_place(scenario, scope, shared, d, place, keys) is not None:
            return f"put `{el_id}` at `{_place_desc(place)}`: this place is free"
    return ""


def _precise(scenario: Scenario, scope: int, shared: _Shared, problems: list[Problem]) -> None:
    """M4: the overlaps that stay refused say what to do precisely (in place)."""
    done = 0
    for k, problem in enumerate(problems):
        if problem.type != "overlap" or done >= SUGGEST_PROBLEMS:
            continue
        base = _Pass(scenario, scope, shared)
        drawn = [base.drawn[i] for i in problem.ids if i in base.drawn]
        if len(drawn) != 2:
            continue
        texts = [x for x in drawn if base._is_text(x)]
        mine = [
            x for x in texts if x.step >= scope and isinstance(getattr(x.el, "at", None), Anchor)
        ]
        suggest = ""
        if mine:
            done += 1
            text = max(mine, key=lambda x: x.order)
            other = next(x for x in drawn if x is not text)
            suggest = _proposal(scenario, scope, shared, text.id, problems)
            if not suggest:
                erase = f", or erase `{other.id}` before" if base._is_text(other) else ""
                suggest = (
                    f"no free place for `{text.id}` near `{text.el.at.near}` (every side, gap 8"
                    f" to {LABEL_GAPS[-1]:g}, tried by the code): place it near another element"
                    f" of the figure, or write it shorter{erase}"
                )
        elif texts and all(x.step < scope for x in texts):
            # a text of an earlier step cannot move now: something of this step meets it
            old = max(texts, key=lambda x: x.order)
            other = next(x for x in drawn if x is not old)
            erase = f'{{"do": "erase", "ids": ["{old.id}"]}}'
            if other.step < scope:
                suggest = (
                    f"`{old.id}` and `{other.id}` were written in earlier steps and meet now"
                    f" (a drawing moves): erase `{old.id}` in `{problem.beat}` before"
                    f" ({erase}), or stop the animation before they meet"
                )
            else:
                suggest = (
                    f"`{old.id}` was written in an earlier step and cannot move now: erase it"
                    f" before drawing `{other.id}` ({erase}), or move `{other.id}`"
                )
        if suggest:
            problems[k] = Problem(
                problem.type, problem.step, problem.beat, problem.ids, problem.msg, suggest
            )


def _fix_loop(
    scenario: Scenario,
    scope: int,
    shared: _Shared,
    problems: list[Problem],
    fixes: list[Fix],
    budget: int,
) -> tuple[list[Problem], int]:
    """Small moves of texts, the best one first, while the error count goes down."""
    tried: set[tuple] = set()  # (problem, element) pairs with no useful candidate
    while problems and budget > 0:
        base = _Pass(scenario, scope, shared)
        best = None  # (error count, problem, element id, placement, description)
        for problem in problems:
            if problem.type not in FIXABLE:
                continue
            for el_id in _movable(base, problem):
                if (problem.key, el_id) in tried:
                    continue
                d = base.drawn[el_id]
                for name, place, desc in _candidates(base, el_id, problem):
                    if budget <= 0:
                        break
                    budget -= 1
                    old = _set(d.el, name, place)
                    trial = _Pass(scenario, scope, shared).check()
                    _set(d.el, name, old)
                    gone = problem.key not in {t.key for t in trial}
                    if (
                        gone
                        and len(trial) < len(problems)
                        and (best is None or len(trial) < best[0])
                    ):
                        best = (len(trial), problem, el_id, name, place, desc)
                        if not trial:
                            break
                if best is None:
                    tried.add((problem.key, el_id))
                else:
                    break
            if best is not None:
                break
        if best is None:
            break  # nothing improves: stop
        _, problem, el_id, name, place, desc = best
        d = base.drawn[el_id]
        _set(d.el, name, place)
        after = _Pass(scenario, scope, shared)
        problems = after.check()
        box = after.boxes.get(el_id)
        now = (
            f", now at (x={box.x:.0f}, y={box.y:.0f}, w={box.w:.0f}, h={box.h:.0f})" if box else ""
        )
        fixes.append(Fix(scenario.steps[d.step].id, el_id, f"{desc}{now} (was: {problem.msg})"))
    return problems, budget


def _grow_figures(
    p: _Pass, fixes: list[Fix], needs: dict[str, tuple[float, float, float, float]]
) -> bool:
    """Cahier: a figure whose drawings overflow it grows, when the size they need stays within
    the bounds of a figure; else (S08l) its local frame grows and the whole figure is shown
    reduced by one factor (`fit`, at least FIGURE_FIT_MIN), at its largest size. S08o: an
    overflow at the left or the top moves the origin of the local frame (`shift`) by as much.
    `needs`: figure -> (right, bottom, left, top) extents in its frame. True if one changed."""
    grown = False
    for fig, (right, bottom, left, top) in needs.items():
        d = p.drawn[fig]
        el = d.el
        if d.step < p.scope:
            continue  # an accepted step: its layout stays
        # S08n: a column figure grows up to its zone (an older, wider one keeps its width)
        col_w = max(FIGURE_COL[1], min(el.w * el.fit, FIGURE_MAX_W))
        max_w = (FIGURE_MAX_LARGE_W if el.large else col_w) / el.fit
        max_h = FIGURE_MAX_H / el.fit
        dx = math.ceil(left + CLEAR) if left > 0.5 else 0
        dy = math.ceil(top + CLEAR) if top > 0.5 else 0
        need_w = dx + (math.ceil(right + CLEAR) if right > el.w + 0.5 else el.w)
        need_h = dy + (math.ceil(bottom + CLEAR) if bottom > el.h + 0.5 else el.h)
        w, h = max(el.w + dx, min(need_w, max_w)), max(el.h + dy, min(need_h, max_h))
        fit = el.fit
        if need_w > max_w or need_h > max_h:
            w, h = max(el.w + dx, need_w), max(el.h + dy, need_h)
            fit = math.floor(min(el.fit * max_w / w, el.fit * max_h / h) * 1000) / 1000
            if fit < FIGURE_FIT_MIN:
                continue  # too large even reduced: the model redraws it
        shift = (el.shift[0] + dx, el.shift[1] + dy)
        if (w, h, fit, shift) == (el.w, el.h, el.fit, el.shift):
            continue
        desc = ", ".join(
            f"{k}: {old:g} -> {new:g}"
            for k, old, new in (("w", el.w, w), ("h", el.h, h), ("fit", el.fit, fit))
            if old != new
        )
        if shift != el.shift:
            desc += f", origin moved by ({dx:g}, {dy:g})"
        el.w, el.h, el.fit, el.shift = w, h, fit, shift
        what = "figure grown" if fit == 1 else "figure grown and its drawings reduced"
        fixes.append(Fix(p.step_id(d.step), fig, f"{what} ({desc}) to hold its drawings"))
        grown = True
    return grown


# --- Public API ---------------------------------------------------------------------------------


def _drop_annotations(steps: list[Step], errors: list[Problem]) -> list[Fix]:
    """SN3: an annotation (`annotate`) named by an error is left out by the code (no room next
    to its target, a text that overlaps): the step is then checked again without it."""
    bad = {i for p in errors for i in p.ids}
    fixes: list[Fix] = []
    for step in steps:
        for beat in [*step.beats, *(step.question.solution if step.question else [])]:
            for act in list(beat.do):
                el = getattr(act, "el", None)
                if getattr(el, "points_to", None) and el.id in bad:
                    beat.do[:] = [x for x in beat.do if x is not act]
                    fixes.append(Fix(step.id, el.points_to, "annotate: left out (no room)"))
    return fixes


def _drop_marks(scenario: Scenario, scope: int, errors: list[Problem]) -> list[Fix]:
    """G1: a felt-pen mark (circle, underline, box...) that leaves its figure or its column only
    adds emphasis: left out by the code (the step is then checked again without it)."""
    bad = {(p.step, p.beat, p.ids[0]) for p in errors if p.type == "mark" and p.ids}
    fixes: list[Fix] = []
    if not bad:
        return fixes
    for i, label, actions in beat_labels(scenario):
        if i < scope:
            continue
        sid = scenario.steps[i].id
        for act in list(actions):
            if isinstance(act, Mark) and (sid, label, act.id) in bad:
                actions[:] = [x for x in actions if x is not act]
                fixes.append(Fix(sid, act.id, f"{act.do}: left out (outside its frame)"))
    return fixes


def _schema_report(err: ScenarioInvalid) -> Report:
    errors = [Problem("schema", "", "", (), str(i)) for i in err.issues]
    return Report(False, [], errors)


def _expr_problem(step_id: str, err: Exception) -> Problem:
    """M3: an expression that does not evaluate (a def at a bound of its variable, a value
    computed by the code) is a format error asked again to the model, never an exception."""
    return Problem(
        "expr",
        step_id,
        "",
        (),
        str(err),
        "guard the expression (max, clamp, if) for every value of its variables, bounds included",
    )


def validate_scenario(raw: Any, *, complete: bool = True, fix: bool = True) -> Report:
    """Structure, then geometry with automatic fixes, of a whole scenario."""
    early: list[tuple[str, str, str]] = []  # S08o: slips fixed by the structure check
    try:
        scenario = check_scenario(raw, complete=complete, fixes=early).model_copy(deep=True)
    except ScenarioInvalid as err:
        return _schema_report(err)
    dropped: list[Fix] = []
    try:
        while True:
            fixes, errors, dark = content(scenario, replay(scenario), 0, fix)
            geo_fixes, geo_errors = _geometry(scenario, 0, fix)
            fixes, errors = fixes + geo_fixes, errors + geo_errors
            gone = _drop_annotations(scenario.steps, errors)  # SN3: once per annotation
            gone += _drop_marks(scenario, 0, errors) if fix else []  # G1
            if not gone:
                break
            dropped += gone
    except ex.ExprError as err:  # M3: refused, never raised up to the caller
        first = scenario.steps[0].id if scenario.steps else ""
        fixes, errors, dark = [], [_expr_problem(first, err)], {}
    fixes = [Fix(*f) for f in early] + dropped + fixes
    warnings = pace_warnings(scenario.header, scenario.steps) if complete else []
    if not errors:  # R3: a label that names something else than its `lib:` symbol
        warnings += [w for st in scenario.steps for w in label_warnings(st)]
    return Report(not errors, fixes, errors, scenario=scenario, dark=dark, warnings=warnings)


def _static(v: object) -> float:
    """A Num of a library drawing (a number; an expression counts 0)."""
    return float(v) if isinstance(v, int | float) else 0.0


# T4: a block shorter than this (once normalized) may come back (« Donc », « $x = 2$ »)
DUPLICATE_MIN = 12


def _content_key(el) -> str:
    """T4: the content of a written block, compared without case, accents, marks or spaces."""
    import unicodedata

    raw = getattr(el, "text", None) or getattr(el, "tex", None)
    raw = raw or " ".join(getattr(el, "items", []))
    flat = unicodedata.normalize("NFKD", str(raw)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9=+\-]+", "", flat)


def _no_axes(name: str) -> AxesMap:
    raise KeyError(name)


def _plain_box(group: dict, model: Any) -> dict | None:
    """V1: the group of a library symbol as one plain box (a rounded rectangle on the box of
    its drawings, in its own coordinates): same id, place, anchors and figure; None when its
    drawings have no ink."""
    xs: list[float] = []
    ys: list[float] = []
    for child in getattr(model, "items", []) or []:
        try:
            ink = drawing_ink(child, _static, _no_axes)
        except Exception:  # noqa: BLE001 - an item the code cannot measure: no box
            return None
        for x1, y1, x2, y2, _ in ink.segs:
            xs += [x1, x2]
            ys += [y1, y2]
        for poly in ink.fills:
            xs += [p[0] for p in poly]
            ys += [p[1] for p in poly]
    if not xs or max(xs) - min(xs) < 1 or max(ys) - min(ys) < 1:
        return None
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    box = {
        "type": "rect",
        "id": f"{group['id'][:24]}__1",
        "x": round(min(xs), 2),
        "y": round(min(ys), 2),
        "w": round(w, 2),
        "h": round(h, 2),
        "rx": round(min(12.0, w / 6, h / 6), 2),
    }
    out = {k: v for k, v in group.items() if k not in ("items", "sym")}
    out["items"] = [box]
    return out


def _find_els(node: Any, ids: set[str]):
    if isinstance(node, dict):
        if node.get("id") in ids and node.get("type") == "group":
            yield node
        for v in node.values():
            yield from _find_els(v, ids)
    elif isinstance(node, list):
        for v in node:
            yield from _find_els(v, ids)


def free_symbols(report: Report, header: Header, previous: list[Step]) -> Report:
    """V1 (DECISIONS 10/12 17 h 50; R3 left it a warning): a library symbol whose label names
    something else (`symbol_label`: a USB stick labelled « arbre de décision ») is repaired
    by the code, never a call: drawn as a plain box (its label kept next to it), else left out
    with what hangs on it (`drop.leave_out`, the sentences that cite it cut). The step is
    validated again; when the repair does not hold, the step stays as it was (warning)."""
    from .drop import definitions, figure_of, leave_out  # drop imports this module

    if not report.ok or report.step is None:
        return report
    wrong = mislabelled(report.step)
    if not wrong:
        return report
    step = report.step
    sid = step.id
    ids = {target for target, _, _ in wrong}
    models = {}
    for el in _walk_models(step):
        if getattr(el, "id", None) in ids and getattr(el, "type", "") == "group":
            models[el.id] = el
    raw = step.model_dump(mode="json", by_alias=True, exclude_none=True)
    boxed = copy.deepcopy(raw)
    done = True
    for el in _find_els(boxed, ids):
        plain = _plain_box(el, models.get(el["id"]))
        if plain is None:
            done = False
            break
        el.clear()
        el.update(plain)
    names = ", ".join(f"{t} (lib:{n}, « {lab.strip()[:40]} »)" for t, n, lab in wrong)
    if done:
        again = validate_step(boxed, header, previous, repair_labels=False)
        if again.ok:
            box = Fix(sid, ",".join(sorted(ids)), f"symbol_label: drawn as a box: {names}")
            again.fixes = [*report.fixes, *again.fixes, box]
            return again
    again = None
    for aim in (ids, None):  # the symbols, else their figures too (a figure left empty)
        if aim is None:
            defs = definitions(raw)
            aim = ids | {f for i in ids if (f := figure_of(defs, i)) is not None}
            if aim == ids:
                break
        gone_raw = copy.deepcopy(raw)
        said: list[str] = []
        gone = leave_out(gone_raw, aim, said)
        again = validate_step(gone_raw, header, previous, repair_labels=False)
        if again.ok:
            break
    if again is not None and again.ok:
        cut = f"; sentence(s) cut: {len(said)}" if said else ""
        out = Fix(sid, ",".join(gone), f"symbol_label: left out: {names}{cut}")
        again.fixes = [*report.fixes, *again.fixes, out]
        return again
    return report


def _walk_models(node: Any):
    """Every element model of a step (beats, solution, figure and group items)."""
    if isinstance(node, list):
        for v in node:
            yield from _walk_models(v)
        return
    if not isinstance(node, BaseModel):
        return
    if isinstance(getattr(node, "type", None), str) and getattr(node, "id", None):
        yield node
    for name in type(node).model_fields:
        value = getattr(node, name, None)
        if isinstance(value, list | BaseModel):
            yield from _walk_models(value)


def validate_step(
    raw: Any,
    header: Header,
    previous: list[Step] = (),
    *,
    fix: bool = True,
    repair_labels: bool = True,
) -> Report:
    """One step given the header and the accepted previous steps (progressive generation).

    Only the new step's moments are checked and only its texts are moved.
    """
    early: list[tuple[str, str, str]] = []  # S08o: slips fixed by the structure check
    try:
        step = check_step(raw, header, list(previous), fixes=early).model_copy(deep=True)
    except ScenarioInvalid as err:
        return _schema_report(err)
    previous = [s.model_copy(deep=True) for s in previous]
    scenario = Scenario.model_construct(header=header, steps=[*previous, step])
    scope = len(previous)
    dropped: list[Fix] = []
    try:
        while True:
            fixes, errors, dark = content(scenario, replay(scenario), scope, fix)
            geo_fixes, geo_errors = _geometry(scenario, scope, fix)
            fixes, errors = fixes + geo_fixes, errors + geo_errors
            gone = _drop_annotations([step], errors)  # SN3: at most once per annotation
            gone += _drop_marks(scenario, scope, errors) if fix else []  # G1
            if not gone:
                break
            dropped += gone
    except ex.ExprError as err:  # M3: refused and repaired, never raised up to the lesson
        fixes, errors, dark = [], [_expr_problem(step.id, err)], {}
    fixes = [Fix(*f) for f in early] + dropped + fixes
    warnings = label_warnings(step) if not errors else []  # R3: symbol used by image
    report = Report(not errors, fixes, errors, step=step, dark=dark, warnings=warnings)
    if warnings and fix and repair_labels:  # V1: repaired by the code, no call
        return free_symbols(report, header, list(previous))
    return report
