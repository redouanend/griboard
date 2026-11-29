"""Geometry validation: placement, board limits, reserved areas, overlaps, zone overflow.

`validate_scenario(raw)` and `validate_step(raw, header, previous)` first run the structural
checks of check.py, then replay the lesson (timeline.py), place every text (layout.py) and
check each sampled moment, board by board. Small collisions are fixed by the code (a text
near an element changes side or gap, a text in a zone moves to another zone); every fix is
listed in the report. What cannot be fixed is returned as compact errors for the model,
each with a numeric suggestion.
"""

import itertools
import math
import re
from dataclasses import dataclass, field
from typing import Any

from . import expr as ex
from .check import ScenarioInvalid
from .check import validate_scenario as check_scenario
from .check import validate_step as check_step
from .content import content
from .layout import (
    ANCHOR_MAX_W,
    BOARD,
    TITLE_SLANT,
    TITLE_TILT,
    Rect,
    content_size,
    default_zones,
    place_in_zone,
    place_near,
    reserved_areas,
)
from .metrics import SIZES_PX, plain_width
from .models import TEXT_TYPES, Anchor, Center, Header, InZone, Question, Scenario, Step
from .report import Fix, Problem
from .shapes import AxesMap, Ink, box_ink, drawing_ink, intersects
from .timeline import Drawn, Timeline, header_env, replay

MAX_TRIALS = 40  # trial passes allowed to the automatic fixes of one validation
FIXABLE = ("overlap", "reserved", "out_of_board", "zone_overflow")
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
        self.tl: Timeline = replay(scenario)
        self.drawn = self.tl.drawn
        self.problems: dict[tuple, Problem] = {}
        self.shared = shared
        self.cache = shared.drawings
        self.boxes: dict[str, Rect] = {}  # zone-placed texts
        self.zone_of: dict[str, tuple[int, str]] = {}
        self.sizes: dict[str, tuple[float, float]] = {}
        self.var_names = {v.name for v in self.header.vars}
        self.def_exprs = {d.name: d.expr for d in self.header.defs}
        self.relevant = shared.relevant
        self.zones = self._zones()
        self._place()

    # -- helpers --
    def step_id(self, index: int) -> str:
        return self.s.steps[index].id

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
    def _size(self, d: Drawn, max_w: float) -> tuple[float, float]:
        el = d.el
        px = SIZES_PX[getattr(el, "size", "m")]
        return content_size(el, max_w, lambda t: self.live(t, px))

    def _place(self) -> None:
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

    def _zone_suggestion(self, d: Drawn, zone_id: str, box: Rect) -> str:
        for zid, z in self.zones[d.board].items():
            if zid in (zone_id, "title"):
                continue
            used = [self.boxes[i].bottom for i in d.before if self.zone_of.get(i) == (d.board, zid)]
            top = max(used) + 16 if used else z.y
            if box.w <= z.w and top + box.h <= z.bottom:
                return f"use zone `{zid}`"
        return f"erase items of zone `{zone_id}` first, or open a new board"

    # -- ink --
    def ink(self, el_id: str, env: dict[str, float], step: int, beat: str) -> Ink | None:
        d = self.drawn[el_id]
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
            if at.box is not None:
                return self.shared.box_ink(
                    place_near(Rect(*at.box), at.side, at.gap, self.sizes[el_id])
                )
            anchor = self.ink(at.near, env, step, beat)
            if anchor is None or anchor.bbox is None:
                return None
            return self.shared.box_ink(place_near(anchor.bbox, at.side, at.gap, self.sizes[el_id]))
        if el.type == "note":
            return None
        key = (el_id, *(env[n] for n in self._relevant(el)))
        if key not in self.cache:
            try:
                self.cache[key] = drawing_ink(el, self._val(env), self._axes, self.lang)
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
        declared: set[frozenset] = {
            frozenset((d.el.id, link))
            for d in self.drawn.values()
            if getattr(d.el, "type", "") == "guide"
            for link in d.el.links
        }
        declared_upto = -1
        seen: set[tuple] = set()  # configurations (inks of the visible elements) already checked
        done: set[tuple] = set()  # (ids, inks, in scope) already checked in this pass
        memo = self.shared.pairs
        for fr in self.tl.frames:
            while declared_upto < fr.step:
                declared_upto += 1
                for ov in self.s.steps[declared_upto].overlaps:
                    declared.add(frozenset(ov.ids))
            areas = reserved_areas(fr.board)
            scoped = fr.step >= self.scope
            ids = [i for i in fr.visible if getattr(self.drawn[i].el, "type", "") != "note"]
            pairs = [
                (a, b)
                for a, b in itertools.combinations(ids, 2)
                if frozenset((a, b)) not in declared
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
                        self._limits(i, inks[i], areas, fr)
                for a, b in pairs:
                    if n and a not in moving and b not in moving:
                        continue  # both still: checked with the first sample
                    ia, ib = inks[a], inks[b]
                    if ia is None or ib is None:
                        continue
                    of = getattr(self.drawn[a].el, "of", None)
                    if of is not None and of == getattr(self.drawn[b].el, "of", None):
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
                        self._overlap(a, b, ia, ib, fr)
        return list(self.problems.values())

    def _limits(self, el_id: str, ink: Ink | None, areas, fr) -> None:
        if ink is None or ink.bbox is None:
            return
        b = ink.bbox
        if not (
            b.x >= -0.5
            and b.y >= -0.5
            and b.right <= BOARD.right + 0.5
            and b.bottom <= BOARD.bottom + 0.5
        ):
            moves = [
                (-b.x, "right"),
                (b.right - BOARD.right, "left"),
                (-b.y, "down"),
                (b.bottom - BOARD.bottom, "up"),
            ]
            px, where = max(moves)
            self.report(
                Problem(
                    "out_of_board",
                    self.step_id(fr.step),
                    fr.beat,
                    (el_id,),
                    f"{el_id!r} goes {px:.0f} px outside the board",
                    self._move(el_id, px + CLEAR, where),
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
                        f"{el_id!r} is in the {name}",
                        self._move(el_id, px + CLEAR, where),
                    ),
                    fr.step,
                )

    @staticmethod
    def _room(b: Rect, move: tuple[float, str]) -> bool:
        px, where = move
        if where == "right":
            return b.right + px <= BOARD.right
        if where == "left":
            return b.x - px >= 0
        if where == "down":
            return b.bottom + px <= BOARD.bottom
        return b.y - px >= 0

    def _move(self, el_id: str, px: float, where: str) -> str:
        if not where:
            return f"make `{el_id}` smaller"
        el = self.drawn[el_id].el
        if isinstance(getattr(el, "at", None), Center):
            return f"give more room to the engine of `{el_id}`"
        if el_id in self.boxes:
            return f"put `{el_id}` in another zone"
        if isinstance(el, Question) or el.type in TEXT_TYPES:
            return f"place `{el_id}` on another side of `{el.at.near}`, or increase gap"
        return f"move `{el_id}` {px:.0f} px {where}"

    def _overlap(self, a: str, b: str, ia: Ink, ib: Ink, fr) -> None:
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
        moves = [mv for mv in moves if self._room(mb, mv)] or moves
        px, where = min(moves)
        if mover.id in self.boxes:
            suggest = f"put `{mover.id}` in another zone, or erase `{other.id}` before"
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
                f"{ids[0]!r} and {ids[1]!r} overlap",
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

    @staticmethod
    def _is_text(d: Drawn) -> bool:
        return isinstance(d.el, Question) or d.el.type in TEXT_TYPES


# --- Automatic fixes -----------------------------------------------------------------------------


def _candidates(p: _Pass, el_id: str):
    """Small changes to a text's placement: (new placement, description)."""
    d = p.drawn[el_id]
    at = d.el.at
    if isinstance(at, Center):
        return []  # laid out by an engine
    if isinstance(at, Anchor):
        tried = []
        for extra in GAP_STEPS:
            for side in (at.side, *[s for s in SIDES if s != at.side]):
                if extra == 0 and side == at.side:
                    continue
                gap = min(at.gap + extra, 200)
                desc = []
                if side != at.side:
                    desc.append(f"side {at.side} -> {side}")
                if gap != at.gap:
                    desc.append(f"gap {at.gap:g} -> {gap:g}")
                tried.append(
                    (Anchor(near=at.near, side=side, gap=gap, box=at.box), ", ".join(desc))
                )
        return tried
    zones = p.zones[d.board]
    here = zones[at.zone]

    def dist(z: Rect) -> float:
        return abs(z.x + z.w / 2 - here.x - here.w / 2) + abs(z.y + z.h / 2 - here.y - here.h / 2)

    width = p.boxes[el_id].w if el_id in p.boxes else 0.0
    others = [zid for zid in zones if zid not in (at.zone, "title") and zones[zid].w >= width]
    others.sort(key=lambda z: dist(zones[z]))
    return [(InZone(zone=zid), f"zone {at.zone} -> {zid}") for zid in others]


def _movable(p: _Pass, problem: Problem) -> list[str]:
    """Texts of the problem that the code may move (in scope)."""
    out = [
        i
        for i in problem.ids
        if i in p.drawn and p.drawn[i].step >= p.scope and _Pass._is_text(p.drawn[i])
    ]
    # Texts near an element first (smallest change), then the last drawn first.
    return sorted(out, key=lambda i: (i in p.boxes, -p.drawn[i].order))


def _geometry(scenario: Scenario, scope: int, fix: bool) -> tuple[list[Fix], list[Problem]]:
    """Check, then fix small cases one at a time while the error count goes down."""
    shared = _Shared()
    fixes: list[Fix] = []
    problems = _Pass(scenario, scope, shared).check()
    budget = MAX_TRIALS if fix else 0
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
                old = d.el.at
                for place, desc in _candidates(base, el_id):
                    if budget <= 0:
                        break
                    budget -= 1
                    d.el.at = place
                    trial = _Pass(scenario, scope, shared).check()
                    d.el.at = old
                    gone = problem.key not in {t.key for t in trial}
                    if (
                        gone
                        and len(trial) < len(problems)
                        and (best is None or len(trial) < best[0])
                    ):
                        best = (len(trial), problem, el_id, place, desc)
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
        _, problem, el_id, place, desc = best
        d = base.drawn[el_id]
        d.el.at = place
        fixes.append(Fix(scenario.steps[d.step].id, el_id, f"{desc} ({problem.msg})"))
        problems = _Pass(scenario, scope, shared).check()
    return fixes, problems


# --- Public API ---------------------------------------------------------------------------------


def _schema_report(err: ScenarioInvalid) -> Report:
    errors = [Problem("schema", "", "", (), str(i)) for i in err.issues]
    return Report(False, [], errors)


def validate_scenario(raw: Any, *, complete: bool = True, fix: bool = True) -> Report:
    """Structure, then geometry with automatic fixes, of a whole scenario."""
    try:
        scenario = check_scenario(raw, complete=complete).model_copy(deep=True)
    except ScenarioInvalid as err:
        return _schema_report(err)
    fixes, errors, dark = content(scenario, replay(scenario), 0, fix)
    geo_fixes, geo_errors = _geometry(scenario, 0, fix)
    fixes, errors = fixes + geo_fixes, errors + geo_errors
    return Report(not errors, fixes, errors, scenario=scenario, dark=dark)


def validate_step(
    raw: Any, header: Header, previous: list[Step] = (), *, fix: bool = True
) -> Report:
    """One step given the header and the accepted previous steps (progressive generation).

    Only the new step's moments are checked and only its texts are moved.
    """
    try:
        step = check_step(raw, header, list(previous)).model_copy(deep=True)
    except ScenarioInvalid as err:
        return _schema_report(err)
    previous = [s.model_copy(deep=True) for s in previous]
    scenario = Scenario.model_construct(header=header, steps=[*previous, step])
    scope = len(previous)
    fixes, errors, dark = content(scenario, replay(scenario), scope, fix)
    geo_fixes, geo_errors = _geometry(scenario, scope, fix)
    fixes, errors = fixes + geo_fixes, errors + geo_errors
    return Report(not errors, fixes, errors, step=step, dark=dark)
