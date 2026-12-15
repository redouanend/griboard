"""Structural checks of a scenario, with precise error paths.

Pydantic checks each object on its own; this module checks what needs context: unique ids,
references to existing elements, variables and zones, references to the past only, zones
and plain coordinates outside the reserved areas.
"""

import copy
import json
import re
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, ValidationError

from . import expr as ex
from .engines import expand_engines, known_pieces
from .greeting import strip_step_greeting
from .header_defs import domain_errors, mend_defs
from .layout import (
    BOARD,
    FIGURE_FIT_MIN,
    FIGURE_MAX_H,
    FIGURE_MAX_LARGE_W,
    FIGURE_MAX_W,
    FIGURE_SHIFT_MAX,
    Rect,
    default_zones,
    reserved_areas,
)
from .library import SymbolError, anchors_of, expand
from .marks import live_piece, loose_piece, piece_error, tex_piece, whole_piece
from .mend import mend, mend_header, rename_duplicates
from .models import (
    TEXT_TYPES,
    Anchor,
    Animate,
    Beat,
    Center,
    Clock,
    Curve,
    Draw,
    Erase,
    Figure,
    Group,
    Header,
    Highlight,
    InZone,
    Mark,
    Math,
    Note,
    PointAt,
    Scenario,
    Section,
    SetVar,
    Step,
    Strike,
    Text,
    Zone,
)
from .slips import fix_slips


@dataclass(frozen=True)
class Issue:
    path: str
    msg: str

    def __str__(self) -> str:
        return f"{self.path}: {self.msg}"


class ScenarioInvalid(ValueError):
    def __init__(self, issues: list[Issue]):
        self.issues = issues
        super().__init__("\n".join(str(i) for i in issues))


# --- Pydantic errors -> readable paths -----------------------------------------------------


def _format_loc(loc: tuple, raw: Any, prefix: str = "") -> str:
    """Path through the raw input; union tags are dropped, ids are shown as {id}."""
    out, node = prefix, raw
    for i, seg in enumerate(loc):
        last = i == len(loc) - 1
        is_tag = isinstance(node, dict) and seg in (node.get("type"), node.get("do"))
        if is_tag and not last:
            continue  # discriminated union tag (may equal a field name, e.g. text.text)
        if isinstance(seg, int) and isinstance(node, list) and seg < len(node):
            out += f"[{seg}]"
            node = node[seg]
        elif isinstance(seg, str) and isinstance(node, dict) and (seg in node or last):
            out += f".{seg}" if out else seg
            node = node.get(seg)
        else:
            continue
        if isinstance(node, dict) and isinstance(node.get("id"), str):
            out += f"{{{node['id']}}}"
    return out or "(root)"


def _pydantic_issues(err: ValidationError, raw: Any, prefix: str = "") -> list[Issue]:
    return [
        Issue(_format_loc(e["loc"], raw, prefix), e["msg"].removeprefix("Value error, "))
        for e in err.errors()
    ]


def _parse(model: type[BaseModel], raw: Any, prefix: str = "") -> BaseModel:
    try:
        return model.model_validate(raw)
    except ValidationError as err:
        raise ScenarioInvalid(_pydantic_issues(err, raw, prefix)) from None


def _parse_mended(model: type[BaseModel], raw: Any, prefix: str, fixes: list) -> Any:
    """G1: a step (or a scenario) whose structure fails is repaired by the code where it is
    safe (`mend`), then read again (a few rounds: a repair may uncover the next error)."""
    for _ in range(MEND_ROUNDS):
        try:
            return model.model_validate(raw)
        except ValidationError as err:
            sid = raw.get("id") if isinstance(raw, dict) and isinstance(raw.get("id"), str) else ""
            got = mend(raw, err.errors(include_url=False), sid) if isinstance(raw, dict) else []
            if not got:
                raise ScenarioInvalid(_pydantic_issues(err, raw, prefix)) from None
            fixes += got
    return _parse(model, raw, prefix)


MEND_ROUNDS = 4


# --- Context walk -----------------------------------------------------------------------


@dataclass
class _El:
    type: str
    board: str
    step: str
    alive: bool = True
    conditional: bool = False  # only drawn in a question's solution


@dataclass
class _Ctx:
    header: Header
    issues: list[Issue] = field(default_factory=list)
    elements: dict[str, _El] = field(default_factory=dict)
    boards: list[str] = field(default_factory=list)
    zones: dict[str, Rect] = field(default_factory=dict)
    step_index: int = 0
    step_id: str = ""
    conditional: bool = False
    figures: dict[str, tuple[float, float]] = field(default_factory=dict)  # cahier: id -> w, h
    in_of: dict[str, str] = field(default_factory=dict)  # element id -> its figure
    texts: dict[str, list[str]] = field(default_factory=dict)  # text / list -> its texts (marks)
    # S08o: small slips fixed here: (step id, element id, what was done), kept in the report
    fixes: list[tuple[str, str, str]] = field(default_factory=list)
    # S13z: figure id -> (step that made it, its path, what was drawn in it during that step)
    drawn_in: dict[str, tuple[str, str, list]] = field(default_factory=dict)
    shown: dict[tuple, str] = field(default_factory=dict)  # what a figure shows -> its id

    @property
    def cahier(self) -> bool:
        return self.header.layout == "cahier"

    @property
    def board(self) -> str | None:
        return self.boards[-1] if self.boards else None

    @property
    def vars(self) -> dict:
        return {v.name: v for v in self.header.vars}

    def names(self) -> set[str]:
        h = self.header
        return {v.name for v in h.vars} | {c.name for c in h.consts} | {d.name for d in h.defs}

    def err(self, path: str, msg: str) -> None:
        self.issues.append(Issue(path, msg))


def _check_zone_rect(ctx: _Ctx, path: str, zone: Zone, board_index: int | None) -> None:
    """board_index None: header zone, applies to every board."""
    areas = reserved_areas(1) if board_index is None else reserved_areas(board_index)
    for name, area in areas:
        if zone.rect().intersects(area):
            ctx.err(path, f"zone {zone.id!r} overlaps the {name}")


def _check_header(ctx: _Ctx) -> None:
    h = ctx.header
    known: set[str] = {v.name for v in h.vars} | {c.name for c in h.consts}
    for i, d in enumerate(h.defs):
        for msg in ex.lexical_errors(d.expr, known):
            ctx.err(f"header.defs[{i}]{{{d.name}}}.expr", msg)
        known.add(d.name)
    if not ctx.issues:  # M3: every def evaluates on the range of the variables
        for i, name, msg in domain_errors(h):
            ctx.err(f"header.defs[{i}]{{{name}}}.expr", msg)
    for i, z in enumerate(h.zones):
        _check_zone_rect(ctx, f"header.zones[{i}]{{{z.id}}}", z, None)
    if ctx.cahier and h.zones:
        ctx.err("header.zones", "no zones in cahier layout: the code lays out the blocks")


def _open_board(ctx: _Ctx, path: str, step: Step) -> None:
    nb = step.board
    if nb.id in ctx.boards:
        ctx.err(f"{path}.board", f"board id {nb.id!r} is already used")
    index = len(ctx.boards)
    ctx.boards.append(nb.id)
    zones = default_zones(index)
    zones.update({z.id: z.rect() for z in ctx.header.zones})
    seen = set()
    for i, z in enumerate(nb.zones):
        zpath = f"{path}.board.zones[{i}]{{{z.id}}}"
        if z.id in seen:
            ctx.err(zpath, f"duplicate zone id {z.id!r}")
        seen.add(z.id)
        _check_zone_rect(ctx, zpath, z, index)
        zones[z.id] = z.rect()
    ctx.zones = zones


PLAYER_PROGRAMME = "g_prog"  # S13zb: the « Au programme » list the player writes (opening.ts)


def _ref(ctx: _Ctx, path: str, ref: str, *, want: str | None = None) -> None:
    """A reference to an element drawn before, still on the board."""
    el = ctx.elements.get(ref)
    if el is None:
        ctx.err(path, f"unknown element {ref!r} (not drawn before this point)")
    elif el.conditional and not ctx.conditional:
        ctx.err(path, f"element {ref!r} only exists in the solution of step {el.step!r}")
    elif not el.alive:
        ctx.err(path, f"element {ref!r} was erased")
    elif el.board != ctx.board:
        ctx.err(path, f"element {ref!r} is on board {el.board!r}, not on the current board")
    elif want and el.type != want:
        ctx.err(path, f"element {ref!r} is of type {el.type!r}, expected {want!r}")


def _place(ctx: _Ctx, path: str, at, fig: str | None = None) -> None:
    if at is None:
        if not ctx.cahier:
            ctx.err(path, "`at` is required: a zone, or near an element")
        elif fig is not None:
            ctx.err(path, "a text in a figure needs `at`: near an element of the figure")
        return
    if ctx.cahier and isinstance(at, InZone):
        ctx.err(
            f"{path}.zone",
            "no zones in cahier layout: leave out `at` (next block of the text column),"
            " or place the text near an element",
        )
    elif ctx.cahier and isinstance(at, Center) and fig is None:
        ctx.err(path, "`center` is only for a text in a figure (local coordinates)")
    elif isinstance(at, InZone):
        if at.zone not in ctx.zones:
            ctx.err(f"{path}.zone", f"unknown zone {at.zone!r} on this board")
    elif isinstance(at, Anchor):
        if "." in at.near:
            ctx.err(f"{path}.near", f"unknown engine part or symbol anchor {at.near!r}")
        else:
            _ref(ctx, f"{path}.near", at.near)


def _exprs(ctx: _Ctx, path: str, value: Any, extra: set[str] = frozenset()) -> None:
    if isinstance(value, str):
        for msg in ex.lexical_errors(value, ctx.names() | extra):
            ctx.err(path, msg)


def _text_placeholders(ctx: _Ctx, path: str, text: str) -> None:
    for expr, _digits in ex.placeholders(text):
        for msg in ex.lexical_errors(expr, ctx.names()):
            ctx.err(path, f"in a {{{{...}}}} placeholder: {msg}")


_GEOM_FIELDS = ("x1", "y1", "x2", "y2", "cx", "cy", "r", "rx", "ry", "x", "y", "w", "h")


def _plain_points(el) -> list[tuple[float, float]]:
    """Board points of a top-level drawing whose coordinates are plain numbers."""

    def num(*vals):
        return all(isinstance(v, int | float) for v in vals)

    t = el.type
    if getattr(el, "on", None) is not None:
        return []
    if t in ("line", "arrow", "brace") and num(el.x1, el.y1, el.x2, el.y2):
        return [(el.x1, el.y1), (el.x2, el.y2)]
    if t in ("rect", "axes") and num(el.x, el.y, el.w, el.h):
        return [(el.x, el.y), (el.x + el.w, el.y + el.h), (el.x + el.w, el.y), (el.x, el.y + el.h)]
    if t == "circle" and num(el.cx, el.cy, el.r):
        return [(el.cx - el.r, el.cy - el.r), (el.cx + el.r, el.cy + el.r)]
    if t == "ellipse" and num(el.cx, el.cy, el.rx, el.ry):
        return [(el.cx - el.rx, el.cy - el.ry), (el.cx + el.rx, el.cy + el.ry)]
    if t == "point" and num(el.x, el.y):
        return [(el.x, el.y)]
    if t == "polygon":
        return [(x, y) for x, y in el.points if num(x, y)]
    return []


def _reserved(ctx: _Ctx, path: str, el, fig: str | None = None) -> None:
    if ctx.cahier:  # no reserved areas: plain points stay inside the largest figure allowed
        if fig not in ctx.figures:  # (the geometry makes a smaller figure grow when it can)
            return
        if getattr(el, "of", None):  # S08o: a piece of an engine: the geometry decides
            return
        w, h = ctx.figures[fig]
        lo = -FIGURE_SHIFT_MAX  # S08o: a little beyond the left / top: the origin moves
        for x, y in _plain_points(el):
            if not (lo <= x <= w and lo <= y <= h):
                ctx.err(
                    path,
                    f"point ({x:g}, {y:g}) of {el.id!r} is outside figure {fig!r}"
                    f" (local frame 0..{w:g} x 0..{h:g} at most)",
                )
                return
        return
    areas = reserved_areas(len(ctx.boards) - 1)
    for x, y in _plain_points(el):
        if not (BOARD.x <= x <= BOARD.right and BOARD.y <= y <= BOARD.bottom):
            ctx.err(path, f"point ({x:g}, {y:g}) of {el.id!r} is outside the board")
            return
        for name, area in areas:
            if area.contains_point(x, y):
                ctx.err(path, f"point ({x:g}, {y:g}) of {el.id!r} is in the {name}")
                return


def _register(ctx: _Ctx, path: str, el_id: str, el_type: str) -> None:
    if el_id in ctx.elements:
        prev = ctx.elements[el_id]
        ctx.err(path, f"duplicate element id {el_id!r} (first used in step {prev.step!r})")
        return
    ctx.elements[el_id] = _El(el_type, ctx.board, ctx.step_id, conditional=ctx.conditional)


def _in(ctx: _Ctx, path: str, el) -> str | None:
    """The figure of an element (cahier layout), checked; None outside figures."""
    fig = getattr(el, "in_", None)
    if fig is None:
        if ctx.cahier and el.type not in TEXT_TYPES and el.type != "note":
            ctx.err(
                path,
                f"in cahier layout a drawing goes in a figure: put {el.id!r} in the items of a"
                ' figure, or add "in": "<figure id>"',
            )
        return None
    if not ctx.cahier:
        ctx.err(f"{path}.in", '`in` needs header.layout "cahier"')
        return None
    _ref(ctx, f"{path}.in", fig, want="figure")
    ctx.in_of[el.id] = fig
    if fig in ctx.drawn_in and ctx.drawn_in[fig][0] == ctx.step_id:
        ctx.drawn_in[fig][2].append(el)
    return fig


def _figure(ctx: _Ctx, path: str, el: Figure) -> None:
    if not ctx.cahier:
        ctx.err(path, 'a figure needs header.layout "cahier"')
    if el.with_ is not None:
        _ref(ctx, f"{path}.with", el.with_)
        got = ctx.elements.get(el.with_)
        if got is not None and (got.type not in TEXT_TYPES or el.with_ in ctx.in_of):
            ctx.err(f"{path}.with", f"{el.with_!r} is not a block of the text column")
    # what the figure may grow to (validate.py grows it to hold its drawings)
    # S08l: or, beyond the largest figure, be shown reduced (at least FIGURE_FIT_MIN)
    ctx.figures[el.id] = (
        (FIGURE_MAX_LARGE_W if el.large else FIGURE_MAX_W) / FIGURE_FIT_MIN,
        FIGURE_MAX_H / FIGURE_FIT_MIN,
    )
    _register(ctx, path, el.id, el.type)
    ctx.drawn_in[el.id] = (ctx.step_id, path, [])


FRAMES = frozenset({"rect"})  # a frame: it shows nothing by itself
_LOOK = {"id", "in_", "of", "color", "role", "width", "dash", "fill", "fill_opacity", "fill2"}


def _figures_show(ctx: _Ctx) -> None:
    """S13z: at the end of a step, each figure it made shows something: not a frame alone
    (« image = grille de pixels » drawn as an empty rectangle), and not the same drawing as
    another figure of the lesson (colors and ids apart)."""
    for fig, (step, path, els) in ctx.drawn_in.items():
        if step != ctx.step_id:
            continue
        if len(els) <= 2 and all(e.type in FRAMES for e in els):
            ctx.err(
                path,
                f"empty_figure: figure {fig!r} shows "
                + ("nothing" if not els else "only an empty rectangle")
                + ": draw its content in this step (the cells of the grid and a few values,"
                " labels, arrows, an engine), or remove the figure",
            )
            continue
        if len(els) < 3:  # a drawing of one or two strokes: too little to compare
            continue
        look = tuple(
            sorted(
                json.dumps(e.model_dump(mode="json", exclude=_LOOK), sort_keys=True, default=str)
                for e in els
            )
        )
        if look in ctx.shown:
            ctx.err(
                path,
                f"same_figure: figure {fig!r} is the same drawing as figure {ctx.shown[look]!r}:"
                " show something else (other values, the next stage), or point at the first one",
            )
        else:
            ctx.shown[look] = fig


def _shape(
    ctx: _Ctx, path: str, el, *, top: bool, local: bool = False, fig: str | None = None
) -> None:
    """Check a drawing; `local`: inside a note sketch (note coordinates, no axes refs)."""
    if isinstance(el, Group):
        _exprs(ctx, f"{path}.dx", el.dx)
        _exprs(ctx, f"{path}.dy", el.dy)
        _exprs(ctx, f"{path}.rotate", el.rotate)
        _exprs(ctx, f"{path}.scale", el.scale)
        for i, child in enumerate(el.items):
            _shape(ctx, f"{path}.items[{i}]{{{child.id}}}", child, top=False, local=local)
        _register(ctx, path, el.id, el.type)
        return
    on = getattr(el, "on", None)
    if on is not None:
        if local:
            ctx.err(f"{path}.on", "a note sketch cannot refer to an axes")
        else:
            _ref(ctx, f"{path}.on", on, want="axes")
            if ctx.cahier and on in ctx.elements and ctx.in_of.get(on) != fig:
                ctx.err(f"{path}.on", f"axes {on!r} are not in the same figure")
    if isinstance(el, Curve):
        local_var = {el.var}
        for name in ("fn", "px", "py"):
            _exprs(ctx, f"{path}.{name}", getattr(el, name), local_var)
        for i, v in enumerate(el.domain):
            _exprs(ctx, f"{path}.domain[{i}]", v)
    for name in _GEOM_FIELDS:
        if name in type(el).model_fields:
            _exprs(ctx, f"{path}.{name}", getattr(el, name))
    if el.type == "polygon":
        for i, pt in enumerate(el.points):
            for j, v in enumerate(pt):
                _exprs(ctx, f"{path}.points[{i}][{j}]", v)
    if top and not local:
        _reserved(ctx, path, el, fig)
    _register(ctx, path, el.id, el.type)


def _element(ctx: _Ctx, path: str, el) -> None:
    if isinstance(el, Figure):
        _figure(ctx, path, el)
        return
    for i, c in enumerate(getattr(el, "checks", ())):
        _exprs(ctx, f"{path}.checks[{i}].expr", c.expr)
    fig = _in(ctx, path, el)
    if el.type in TEXT_TYPES:
        _place(ctx, f"{path}.at", el.at, fig)
        near = ctx.in_of.get(el.at.near) if fig is None and isinstance(el.at, Anchor) else None
        if near in ctx.drawn_in and ctx.drawn_in[near][0] == ctx.step_id:
            ctx.drawn_in[near][2].append(el)  # S13z: a label near a drawing of the figure
        if getattr(el, "aside", False):
            if not ctx.cahier:
                ctx.err(f"{path}.aside", '`aside` needs header.layout "cahier"')
            elif el.at is not None or fig is not None:
                ctx.err(
                    f"{path}.aside",
                    "an aside block is laid out by the code: leave out `at` and `in`",
                )
        if isinstance(el, Text):
            _text_placeholders(ctx, f"{path}.text", el.text)
            ctx.texts[el.id] = [el.text]
        elif isinstance(el, Math):
            _text_placeholders(ctx, f"{path}.tex", el.tex)
        else:
            ctx.texts[el.id] = list(el.items)
        _register(ctx, path, el.id, el.type)
    elif isinstance(el, Note):
        for i, line in enumerate(el.lines):
            _text_placeholders(ctx, f"{path}.lines[{i}]", line)
        for i, s in enumerate(el.sketch):
            _shape(ctx, f"{path}.sketch[{i}]{{{s.id}}}", s, top=True, local=True)
        _register(ctx, path, el.id, el.type)
    else:
        _shape(ctx, path, el, top=True, fig=fig)


def _var(ctx: _Ctx, path: str, name: str, value: float | None = None) -> None:
    var = ctx.vars.get(name)
    if var is None:
        ctx.err(f"{path}.var", f"unknown variable {name!r} (declare it in header.vars)")
    elif value is not None and not var.min <= value <= var.max:
        ctx.err(path, f"value {value:g} is outside [{var.min:g}, {var.max:g}] of {name!r}")


def _mark(ctx: _Ctx, path: str, act: Mark) -> None:
    """A felt-pen mark (S08g): its target exists; `box` frames a block of text; `text` is a
    piece of a text or a list item found `nth` times, never cutting a formula or a value."""
    if act.pieces is not None:  # an engine part: its pieces
        for i, ref in enumerate(act.pieces):
            _ref(ctx, f"{path}.pieces[{i}]", ref)
        if act.do == "box":
            ctx.err(f"{path}.id", "box frames a block of text (text, math, list), not a part")
        elif act.text is not None:
            ctx.err(f"{path}.text", "`text` picks a piece of a text or a list, not of a part")
        return
    if "." in act.id:
        ctx.err(f"{path}.id", f"unknown element {act.id!r} (not an engine part drawn before)")
        return
    n = len(ctx.issues)
    _ref(ctx, f"{path}.id", act.id)
    got = ctx.elements.get(act.id)
    if got is None or len(ctx.issues) > n:
        return
    if act.do == "box":
        if got.type not in TEXT_TYPES:
            ctx.err(
                f"{path}.id",
                f"box frames a block of text (text, math, list), not a {got.type}:"
                " circle a drawing instead",
            )
        if act.text is not None:
            ctx.err(f"{path}.text", "box frames the whole block: leave out `text`")
        return
    if act.text is None:
        return
    if got.type == "math" and act.do in ("circle", "underline", "mark"):
        # S08o: a piece of a formula cannot be picked: the whole formula is marked
        ctx.fixes.append(
            (ctx.step_id, act.id, f"{act.do}: `text` {act.text!r} left out (the whole formula)")
        )
        act.text = None
        return
    if got.type not in ("text", "list"):
        ctx.err(f"{path}.text", f"`text` picks a piece of a text or a list, not of a {got.type}")
        return
    texts = ctx.texts.get(act.id, [])
    msg = piece_error(texts, act.text, act.nth)
    exact = None
    if msg and "is not in the text" in msg:
        # S08p: found when spaces, typographic quotes and bold marks are ignored;
        # S11d: or with a live value written with another format
        exact = loose_piece(texts, act.text) or live_piece(texts, act.text)
        # Q6 (point 5): or with simple LaTeX, thin spaces and `**` left out
        exact = exact or tex_piece(texts, act.text)
    elif msg and "cuts a formula" in msg:
        exact = whole_piece(texts, act.text, act.nth)  # S11d: the whole formula
    if exact is not None and piece_error(texts, exact, act.nth) is None:
        ctx.fixes.append((ctx.step_id, act.id, f"{act.do}: `text` {act.text!r} read {exact!r}"))
        act.text, msg = exact, None
    if msg:
        ctx.err(f"{path}.text", f"{msg} ({act.id!r})")


# S13z2: a list is ended or announced (« par exemple »), never left open
_rx = re.compile  # patterns only (no Python evaluation anywhere)
_ETC = _rx(
    r"\betc\b\.?|\bet\s+c(?:æ|ae|e)tera\b|\bainsi\s+de\s+suite\b|\bet\s+tout\s*(?=[.,;:!?…)]|$)",
    re.I,
)
# S13z2: « k fois m » said: two letters multiplied, written k·m (never km, read « kilomètre »)
_TIMES = _rx(r"(?<![\wÀ-ÿ'’])([A-Za-z])\s+fois\s+([A-Za-z])(?![\wÀ-ÿ'’])")
_WRITTEN_KEYS = {"text", "tex", "items", "lines", "title", "label", "head", "cells"}


def _written(node: Any, key: str | None = None) -> list[str]:
    """Every text a beat writes (blocks, figure labels, engine cells), from its dump."""
    if isinstance(node, str):
        return [node] if key in _WRITTEN_KEYS else []
    if isinstance(node, dict):
        return [s for k, v in node.items() for s in _written(v, k)]
    if isinstance(node, list):
        return [s for v in node for s in _written(v, key)]
    return []


def _style(ctx: _Ctx, bpath: str, beat: Beat) -> None:
    texts = _written([a.model_dump(mode="json") for a in beat.do])
    for where, text in [("say", beat.say)] + [("do", t) for t in texts]:
        if m := _ETC.search(text):
            ctx.err(
                f"{bpath}.{where}",
                f"etc_style: {m.group(0).strip()!r} in {text[:60]!r}: end the list,"
                " or say « par exemple » before it (never « etc. », « ainsi de suite »)",
            )
    for a, b in {(m[1], m[2]) for m in _TIMES.finditer(beat.say)}:
        glued = _rx(rf"(?<![A-Za-z\\]){re.escape(a)}{re.escape(b)}(?![A-Za-z])")
        if any(glued.search(t) for t in texts):
            ctx.err(
                f"{bpath}.do",
                f"product_letters: the voice says « {a} fois {b} » and the board writes {a}{b}"
                f" (read as a unit): write {a}·{b} (LaTeX {a} \\cdot {b})",
            )


def _lenient(act: Mark, own: set[str]) -> bool:
    """SN2: marks left out by the code when they are wrong, instead of an error sent back to the
    model: a `cross` (terms that cancel out) and a frame or an underline drawn later than its
    target (the result framed after its explanation)."""
    if act.do == "cross":
        return True
    return act.do in ("box", "underline") and act.pieces is None and act.id not in own


def _is_math(ctx: _Ctx, act: Mark) -> bool:
    got = ctx.elements.get(act.id)
    return got is not None and got.type == "math"


def _beats(ctx: _Ctx, path: str, beats: list[Beat]) -> None:
    for b, beat in enumerate(beats):
        bpath = f"{path}[{b}]"
        if not beat.say.strip():
            ctx.err(f"{bpath}.say", "a beat must say something")
        _style(ctx, bpath, beat)
        own = {act.el.id for act in beat.do if isinstance(act, Draw)}
        for a, act in enumerate(list(beat.do)):
            apath = f"{bpath}.do[{a}]"
            if isinstance(act, Mark) and _lenient(act, own):
                # SN2: a gesture that only adds emphasis never stops a lesson: left out if wrong
                n = len(ctx.issues)
                if act.do == "cross" and act.text is not None and _is_math(ctx, act):
                    ctx.err(f"{apath}.text", "a piece of a formula cannot be crossed out")
                else:
                    _mark(ctx, apath, act)
                if len(ctx.issues) > n:
                    why = ctx.issues[n].msg
                    del ctx.issues[n:]
                    beat.do[:] = [x for x in beat.do if x is not act]
                    ctx.fixes.append((ctx.step_id, act.id, f"{act.do}: left out ({why})"))
                continue
            if isinstance(act, Draw) and getattr(act.el, "points_to", None):
                # SN3: an annotation only adds a remark: left out if wrong, never an error
                n, known = len(ctx.issues), act.el.id in ctx.elements
                if act.el.points_to not in own:
                    _ref(ctx, f"{apath}.id", act.el.points_to)
                if len(ctx.issues) == n:
                    _element(ctx, f"{apath}.el{{{act.el.id}}}", act.el)
                if len(ctx.issues) > n:
                    why = ctx.issues[n].msg
                    del ctx.issues[n:]
                    if not known:
                        ctx.elements.pop(act.el.id, None)
                        ctx.texts.pop(act.el.id, None)
                    beat.do[:] = [x for x in beat.do if x is not act]
                    ctx.fixes.append((ctx.step_id, act.el.points_to, f"annotate: left out ({why})"))
                continue
            if isinstance(act, Draw):
                _element(ctx, f"{apath}.el{{{act.el.id}}}", act.el)
            elif isinstance(act, Erase):
                for i, ref in enumerate(act.ids):
                    if (
                        ref in (PLAYER_PROGRAMME, f"{PLAYER_PROGRAMME}_t")
                        and ref not in ctx.elements
                    ):
                        continue  # T4: the player's « Au programme » wiped (another notion)
                    _ref(ctx, f"{apath}.ids[{i}]", ref)
                    if ref in ctx.elements and ctx.elements[ref].board == ctx.board:
                        ctx.elements[ref].alive = False
                        if ctx.elements[ref].type == "figure":  # with everything drawn in it
                            for member, fig in ctx.in_of.items():
                                if fig == ref:
                                    ctx.elements[member].alive = False
            elif isinstance(act, Section):
                if not ctx.cahier:
                    ctx.err(apath, 'a section needs header.layout "cahier"')
            elif isinstance(act, Strike):
                if not ctx.cahier:
                    ctx.err(apath, 'strike needs header.layout "cahier"')
                if act.items is not None and len(act.ids) != 1:
                    ctx.err(f"{apath}.items", "strike of list items: one list in `ids`")
                for i, ref in enumerate(act.ids):
                    if (
                        act.items is not None
                        and ref == PLAYER_PROGRAMME
                        and ref not in ctx.elements
                    ):
                        continue  # S13zb: the player's « Au programme », drawn by the browser
                    _ref(ctx, f"{apath}.ids[{i}]", ref)
                    got = ctx.elements.get(ref)
                    if act.items is not None and got is not None:
                        if got.type != "list":
                            ctx.err(f"{apath}.items", "items: the element struck is a list")
                    if got is not None and got.type not in TEXT_TYPES:
                        ctx.err(f"{apath}.ids[{i}]", f"strike crosses out texts, not a {got.type}")
            elif isinstance(act, Highlight | PointAt):
                _ref(ctx, f"{apath}.id", act.id)
            elif isinstance(act, Mark):
                _mark(ctx, apath, act)
            elif isinstance(act, Animate):
                _var(ctx, apath, act.var, act.to)
            elif isinstance(act, Clock):
                _var(ctx, apath, act.var)
            elif isinstance(act, SetVar):
                _var(ctx, apath, act.var, act.value)


def _step(ctx: _Ctx, path: str, step: Step) -> None:
    plan = ctx.header.plan
    ctx.step_id = step.id
    i = ctx.step_index
    if i >= len(plan):
        ctx.err(path, f"step {step.id!r} is not in the header plan ({len(plan)} steps)")
    else:
        if step.id != plan[i].id:
            ctx.err(f"{path}.id", f"expected step {plan[i].id!r} here (plan order)")
        if step.kind != plan[i].kind:
            more = (
                ": give it one short `question` (with its `genre`)"
                if plan[i].kind == "question"
                else ""
            )
            ctx.err(f"{path}.kind", f"plan says {plan[i].kind!r} for this step{more}")
    if ctx.cahier:
        if step.board is not None:
            ctx.err(f"{path}.board", "no boards in cahier layout: the notebook scrolls")
        if not ctx.boards:
            ctx.boards.append("cahier")
            ctx.zones = {}
    elif step.board is not None:
        _open_board(ctx, path, step)
    elif not ctx.boards:
        ctx.err(f"{path}.board", "the first step must open a board")
        return
    _beats(ctx, f"{path}.beats", step.beats)
    if step.question is not None:
        q = step.question
        _place(ctx, f"{path}.question.at", q.at)
        if q.answer.type == "expr":
            for msg in ex.lexical_errors(q.answer.value, ctx.names() | _free(q.answer.value)):
                ctx.err(f"{path}.question.answer.value", msg)
        if q.answer.type == "number" and q.answer.expr is not None:
            _exprs(ctx, f"{path}.question.answer.expr", q.answer.expr)
        ctx.conditional = True
        _beats(ctx, f"{path}.question.solution", q.solution)
        ctx.conditional = False
    # M4 (bench « visuel » of 14/12, the RAG): an overlap naming an element that does not exist
    # only says that two things may touch: left out (noted), never a refusal of the schema
    for ov in list(step.overlaps):
        unknown = [ref for ref in ov.ids if ref not in ctx.elements]
        if unknown:
            step.overlaps.remove(ov)
            ctx.fixes.append(
                (ctx.step_id, unknown[0], f"overlaps: unknown element {unknown[0]!r} left out")
            )
    for i, ov in enumerate(step.overlaps):
        if ov.ids[0] == ov.ids[1]:
            ctx.err(f"{path}.overlaps[{i}].ids", "an overlap needs two different elements")
    _figures_show(ctx)
    ctx.step_index += 1


def _free(expr: str) -> set[str]:
    """Free symbols of an expected expression (anything that is not a function call)."""
    return {m.group(1) for m in re.finditer(ex.IDENT, expr) if not m.group(2)}


def _replay(header: Header, steps: list[Step]) -> _Ctx:
    ctx = _Ctx(header)
    _check_header(ctx)
    for i, step in enumerate(steps):
        _step(ctx, f"steps[{i}]{{{step.id}}}", step)
    return ctx


# --- Public API ---------------------------------------------------------------------------


def _expand(
    raw_steps: Any, symbols: Any, known: dict | None, prefix: str = "", pieces: dict | None = None
) -> None:
    try:
        expand_engines(raw_steps, pieces)
        expand(raw_steps, symbols if isinstance(symbols, list) else None, known)
    except SymbolError as err:
        issues = getattr(err, "issues", None) or [(err.path, err.msg)]
        raise ScenarioInvalid(
            [Issue(p if not prefix else p.replace("steps[0]", prefix, 1), m) for p, m in issues]
        ) from None


def validate_header(raw: Any) -> Header:
    header = _parse(Header, raw, "header")
    ctx = _Ctx(header)
    _check_header(ctx)
    if ctx.issues:
        raise ScenarioInvalid(ctx.issues)
    return header


def mended_header(raw: Any, mode: str = "") -> tuple[Header, list]:
    """C5 (feedback 69): the header of the start, repaired by the code where it is safe
    (`mend_header`, a few rounds), then checked like `validate_header`; (header, fixes).
    Raises ScenarioInvalid with the errors left."""
    fixes: list = []
    raw = copy.deepcopy(raw)
    if isinstance(raw, dict) and raw.get("layout") == "cahier" and raw.get("zones"):
        raw.pop("zones")  # the code lays out the blocks of a notebook
        fixes.append(("header", "", "zones of a cahier layout left out"))
    fixes += mend_defs(raw)  # F2: a def that calls another def, defs out of order
    for _ in range(MEND_ROUNDS):
        try:
            header = Header.model_validate(raw)
            break
        except ValidationError as err:
            got = mend_header(raw, err.errors(include_url=False), mode)
            if not got or not isinstance(raw, dict):
                raise ScenarioInvalid(_pydantic_issues(err, raw, "header")) from None
            fixes += got
    else:
        header = _parse(Header, raw, "header")
    ctx = _Ctx(header)
    _check_header(ctx)
    if ctx.issues:
        raise ScenarioInvalid(ctx.issues)
    return header, fixes


def validate_step(
    raw: Any, header: Header, previous: list[Step] = (), fixes: list | None = None
) -> Step:
    """Validate one step alone, given the header and the steps already accepted. `fixes`
    receives the small slips fixed on the way (S08o)."""
    index = len(previous)
    slips: list[tuple[str, str, str]] = []
    ctx = _replay(header, list(previous))
    if isinstance(raw, dict):
        raw = copy.deepcopy(raw)
        slips = fix_slips(raw, header.vars)  # S08p
        sid = raw.get("id") if isinstance(raw.get("id"), str) else ""
        if index == 0:  # R15 (retour 86): the player already said « Bonjour »
            slips += strip_step_greeting(raw, sid)
        from app.generation.propres import fix_raw  # M5: two balls, a time axis too short

        slips += fix_raw(raw, header, list(previous))
        slips += rename_duplicates(raw, set(ctx.elements), sid)  # G1
        symbols = [s.model_dump(mode="json") for s in header.symbols]
        _expand([raw], symbols, anchors_of(previous), f"steps[{index}]", known_pieces(previous))
    step = _parse_mended(Step, raw, f"steps[{index}]", slips)
    ctx.issues.clear()  # previous steps were already accepted
    ctx.fixes.clear()
    _step(ctx, f"steps[{index}]{{{step.id}}}", step)
    if ctx.issues:
        raise ScenarioInvalid(ctx.issues)
    if fixes is not None:
        fixes += slips + ctx.fixes
    return step


def validate_scenario(raw: Any, *, complete: bool = True, fixes: list | None = None) -> Scenario:
    """Validate a whole scenario; `complete`: every planned step must be present. `fixes`
    receives the small slips fixed on the way (S08o)."""
    slips: list[tuple[str, str, str]] = []
    if isinstance(raw, dict):
        raw = copy.deepcopy(raw)
        header = raw.get("header")
        variables = header.get("vars") if isinstance(header, dict) else None
        for raw_step in raw.get("steps") if isinstance(raw.get("steps"), list) else []:
            slips += fix_slips(raw_step, variables)  # S08p
        _expand(raw.get("steps"), header.get("symbols") if isinstance(header, dict) else None, None)
    scenario = _parse_mended(Scenario, raw, "", slips)  # G1
    ctx = _replay(scenario.header, scenario.steps)
    if complete and len(scenario.steps) < len(scenario.header.plan):
        missing = [p.id for p in scenario.header.plan[len(scenario.steps) :]]
        ctx.err("steps", f"missing planned steps: {', '.join(missing)}")
    if ctx.issues:
        raise ScenarioInvalid(ctx.issues)
    if fixes is not None:
        fixes += slips + ctx.fixes
    return scenario
