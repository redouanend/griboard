"""Lesson scenario, schema v1: the single source of truth (exported to JSON Schema and TS).

Structure only. Context checks (references, zones, reserved areas) live in check.py;
geometry (placement, overlaps, reserved areas over time) in validate.py.
"""

import re
from typing import Annotated, Any, Literal

from pydantic import (
    AfterValidator,
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    ValidationError,
    field_validator,
    model_validator,
)
from pydantic.json_schema import SkipJsonSchema

from .expr import EXPR_MAX_LEN, EXPR_PATTERN, RESERVED
from .layout import (
    BOARD,
    FIGURE_COL,
    FIGURE_FIT_MIN,
    FIGURE_ITEMS_MAX,
    FIGURE_MAX_H,
    FIGURE_MAX_LARGE_W,
    FIGURE_MAX_W,
    WIDE_COL,
    Rect,
)
from .niveaux import LEVELS, level_of

SCHEMA_VERSION = 1
ACTIONS_MAX = 12  # actions written per beat
STEPS_MAX = 48  # steps of a lesson and entries of its plan (S13q)
EXPANDED_MAX = 400  # actions per beat once the engines are expanded into pieces
PATH_PATTERN = r"^[MLHVCSQTAZmlhvcsqtaz0-9 ,.\-]+$"


# T4: the zones a written block may name (`programme` is the code's: the « Au programme »)
WrittenZone = Literal["fil", "visuel", "aparte"]


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


# --- Scalars -------------------------------------------------------------------------

Id = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}$")]
Name = Annotated[str, StringConstraints(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,15}$")]
Color = Annotated[str, StringConstraints(pattern=r"^#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")]
Role = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z_]{0,19}$")]
Expr = Annotated[
    str, StringConstraints(min_length=1, max_length=EXPR_MAX_LEN, pattern=EXPR_PATTERN)
]
# A geometric value: a number, or an expression bound to the animated variables.
Num = float | Expr
Point = tuple[Num, Num]
Kind = Literal["explain", "question"]
Size = Literal["s", "m", "l", "xl"]


_MINUS = r"(^|[\s(=:;/\[])-(?=\d)"


def typography(text: str) -> str:
    """True minus sign before a number in plain text ($...$ and {{...}} left untouched)."""
    parts = re.split(r"(\$[^$]*\$|\{\{.*?\}\})", text)
    return "".join(p if i % 2 else re.sub(_MINUS, "\\1\u2212", p) for i, p in enumerate(parts))


def _text(max_len: int):
    return Annotated[
        str, StringConstraints(min_length=1, max_length=max_len), AfterValidator(typography)
    ]


# --- Placement of texts (never coordinates) -----------------------------------------


class InZone(_Model):
    """Stacked top to bottom by the code inside a named zone."""

    zone: Id


# "<id>.<name>": a part of an engine (table row, tree node...) or an anchor point of a symbol
PartRef = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}\.[a-z][a-z0-9_]{0,23}$")]


class Anchor(_Model):
    """Placed by the code next to another element, an engine part or a symbol anchor point
    (`"camion.cabine"`)."""

    near: Id | PartRef
    side: Literal["above", "below", "left", "right"] = "below"
    gap: float = Field(16, ge=0, le=200)
    # set by the code when `near` names an anchor point or a whole engine: the box to place
    # next to (board coordinates), instead of the ink of `near`
    box: tuple[float, float, float, float] | None = None


class Center(_Model):
    """Centered on a point: produced by the engines (cells, nodes, labels), not written."""

    center: tuple[float, float]
    w: float = Field(480, gt=0, le=1600)  # wrapping width


Place = InZone | Anchor | Center


# --- Text-like elements -----------------------------------------------------------------


class _Ink(_Model):
    color: Color | None = None
    role: Role | None = None
    # set by the code: the engine this piece comes from (its drawings may touch each other)
    of: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]{0,9}$")] | None = None
    # cahier layout: the figure this element is drawn in (local coordinates of the figure)
    in_: Id | None = Field(None, alias="in")


class Check(_Model):
    """A number written in a text is right: `expr` (variables, defs, consts) equals `value`.

    tol: absolute tolerance; none: half a unit of the last decimal of `value` (0.159 ->
    0.0005), exact (1e-9 relative) for an integer.
    """

    expr: Expr
    value: float
    tol: float | None = Field(None, ge=0)


class _Written(_Ink):
    checks: list[Check] = Field(default_factory=list, max_length=8)


class Text(_Written):
    """Handwritten text; inline LaTeX between $...$; {{expr}} shows a live value; **...** writes
    a few words in bold; `bold` writes the whole text in bold."""

    type: Literal["text"]
    id: Id
    text: _text(300)
    at: Place | None = None  # none: next block of the text column (cahier)
    size: Size = "m"
    bold: bool = False
    # cahier (S08i): in the right-hand column, like a sticky note, top-aligned with the text
    # being written ("Au programme", a reminder); asides written in a row share one card
    aside: bool = False
    # T4: the zone of the board it is written in (none: `fil`); `aparte` = `aside`
    zone: WrittenZone | None = None
    # set by the code (SN3): this text is the annotation of that element (`annotate`); placed
    # ANNOTATE_GAP away from it, the player draws a small arrow from it to the element
    points_to: Id | None = None


class Math(_Written):
    """Display formula (MathJax)."""

    type: Literal["math"]
    id: Id
    tex: _text(400)
    at: Place | None = None  # none: next block of the text column (cahier)
    size: Size = "m"


class ListEl(_Written):
    type: Literal["list"]
    id: Id
    items: list[_text(200)] = Field(min_length=1, max_length=8)
    at: Place | None = None  # none: next block of the text column (cahier)
    ordered: bool = False
    size: Size = "m"
    bold: bool = False
    # cahier (S08i): in the right-hand column; an aside list whose items match the sections
    # (same rank) shows the item in progress highlighted and ticks the finished ones
    aside: bool = False
    zone: WrittenZone | None = None  # T4: none: `fil`; `aparte` = `aside`
    # R9 (feedback 60): the number of the first item of an ordered list, written by the code
    # only (the « Nouveau programme » goes on with the board's numbering): outside the schema
    start: SkipJsonSchema[int] = Field(default=1, ge=1, le=99)


# --- Drawings (free coordinates) -----------------------------------------------------


class _Stroke(_Ink):
    width: float = Field(3, gt=0, le=16)
    dash: bool = False


class Hatch(_Model):
    """Hatched fill: parallel lines in the fill color (angle in degrees, gap in pixels)."""

    angle: float = Field(45, ge=-180, le=180)
    gap: float = Field(10, ge=4, le=60)


class _Filled(_Stroke):
    fill: Color | None = None
    fill_opacity: float = Field(1, ge=0, le=1)
    fill2: Color | None = None  # vertical gradient: fill at the top, fill2 at the bottom
    hatch: Hatch | None = None  # hatched instead of solid

    @model_validator(mode="after")
    def _fill_kind(self):
        if (self.fill2 or self.hatch) and not self.fill:
            raise ValueError("fill2 and hatch need a fill color")
        if self.fill2 and self.hatch:
            raise ValueError("choose fill2 (gradient) or hatch, not both")
        return self


AnchorRef = Annotated[
    str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}\.[a-z][a-z0-9_]{0,23}$")
]


class _Between(_Model):
    """Two points: (x1, y1) and (x2, y2), or anchors of placed symbols (`from` / `to`:
    "use_id.anchor"), replaced by their coordinates before validation."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)

    # R37: float defaults (an int default is never validated: `float | Expr` serialized it
    # with a PydanticSerializationUnexpectedValue warning); the same JSON value
    x1: Num = 0.0
    y1: Num = 0.0
    x2: Num = 0.0
    y2: Num = 0.0
    from_: AnchorRef | None = Field(None, alias="from")
    to: AnchorRef | None = None

    @model_validator(mode="after")
    def _ends(self):
        given = self.model_fields_set
        if self.from_ is None and not {"x1", "y1"} <= given:
            raise ValueError("give x1 and y1, or from")
        if self.to is None and not {"x2", "y2"} <= given:
            raise ValueError("give x2 and y2, or to")
        return self


class Line(_Between, _Stroke):
    type: Literal["line"]
    id: Id
    on: Id | None = None


class Arrow(_Between, _Stroke):
    type: Literal["arrow"]
    id: Id
    head: Literal["end", "both"] = "end"
    style: Literal["plain", "force"] = "plain"  # force: thick, solid head
    on: Id | None = None


class Path(_Filled):
    """SVG path data, restricted to commands and numbers."""

    type: Literal["path"]
    id: Id
    d: Annotated[str, StringConstraints(min_length=1, max_length=2000, pattern=PATH_PATTERN)]


class Circle(_Filled):
    type: Literal["circle"]
    id: Id
    cx: Num
    cy: Num
    r: Num


class Ellipse(_Filled):
    type: Literal["ellipse"]
    id: Id
    cx: Num
    cy: Num
    rx: Num
    ry: Num


class RectEl(_Filled):
    type: Literal["rect"]
    id: Id
    x: Num
    y: Num
    w: Num
    h: Num
    rx: float = Field(0, ge=0, le=100)


class Polygon(_Filled):
    type: Literal["polygon"]
    id: Id
    points: list[Point] = Field(min_length=2, max_length=64)
    closed: bool = True
    on: Id | None = None


class Dot(_Ink):
    type: Literal["point"]
    id: Id
    x: Num
    y: Num
    r: float = Field(5, gt=0, le=40)
    on: Id | None = None


class Axes(_Stroke):
    """Coordinate system: a box on the board and the data ranges it maps."""

    type: Literal["axes"]
    id: Id
    x: float
    y: float
    w: float = Field(gt=0)
    h: float = Field(gt=0)
    xr: tuple[float, float]
    yr: tuple[float, float]
    xlabel: _text(24) | None = None
    ylabel: _text(24) | None = None
    ticks: bool = True
    grid: bool = False

    @model_validator(mode="after")
    def _ranges(self):
        if self.xr[0] >= self.xr[1] or self.yr[0] >= self.yr[1]:
            raise ValueError("xr and yr must be increasing ranges [min, max]")
        return self


class Curve(_Stroke):
    """Function graph y = fn(var) or parametric (px(var), py(var)), in an axes."""

    type: Literal["curve"]
    id: Id
    on: Id
    fn: Expr | None = None
    px: Expr | None = None
    py: Expr | None = None
    var: Name = "x"
    domain: tuple[Num, Num]

    @model_validator(mode="after")
    def _form(self):
        if (self.fn is None) == (self.px is None and self.py is None):
            raise ValueError("give either fn, or both px and py")
        if self.fn is None and (self.px is None or self.py is None):
            raise ValueError("a parametric curve needs both px and py")
        if self.var in RESERVED:
            raise ValueError(f"var {self.var!r} is a reserved name")
        return self


class Brace(_Stroke):
    """Curly brace from (x1, y1) to (x2, y2), bulging to the left of the direction."""

    type: Literal["brace"]
    id: Id
    x1: Num
    y1: Num
    x2: Num
    y2: Num


class Dimension(_Between, _Ink):
    """Dimension line between two points: double arrows, offset sideways (extension lines).

    Its value is a text anchored to it (`near`), placed at its middle.
    """

    type: Literal["dimension"]
    id: Id
    offset: float = Field(0, ge=-300, le=300)  # to the left of (x1, y1) -> (x2, y2)
    width: float = Field(2, gt=0, le=8)


class Guide(_Between, _Ink):
    """Thin dotted recall line (water level -> point of a graph).

    It may touch the elements it links (`links`) without being an overlap.
    """

    type: Literal["guide"]
    id: Id
    links: list[Id] = Field(default_factory=list, max_length=4)
    width: float = Field(1.5, gt=0, le=4)


class Waves(_Ink):
    """Rows of waves (water, river) from x to x + w, first row at y."""

    type: Literal["waves"]
    id: Id
    x: Num
    y: Num
    w: float = Field(gt=0, le=1600)
    rows: int = Field(3, ge=1, le=6)
    amp: float = Field(5, gt=0, le=30)
    length: float = Field(36, ge=8, le=200)  # wave length
    gap: float = Field(12, ge=2, le=60)  # between rows
    width: float = Field(2.5, gt=0, le=8)


class Arc(_Stroke):
    """Circular arc (moment, rotation) from angle `start` to `end` (degrees, clockwise on
    screen from the x axis), with arrow heads."""

    type: Literal["arc"]
    id: Id
    cx: Num
    cy: Num
    r: float = Field(gt=0, le=600)
    start: float = Field(ge=-720, le=720)
    end: float = Field(ge=-720, le=720)
    head: Literal["none", "end", "both"] = "end"


class Group(_Model):
    """Drawings moved together: translate (dx, dy), rotate (degrees) and scale about (ox, oy)."""

    type: Literal["group"]
    id: Id
    items: list["Shape"] = Field(min_length=1, max_length=32)
    dx: Num = 0.0  # R37: float defaults, as in `_Between`
    dy: Num = 0.0
    rotate: Num = 0.0
    scale: Num = 1.0
    ox: float = 0
    oy: float = 0
    # anchors of the symbol a `use` was expanded from, in board coordinates
    anchors: dict[str, Point] = Field(default_factory=dict, max_length=12)
    of: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]{0,9}$")] | None = None
    in_: Id | None = Field(None, alias="in")
    # D1: the library symbol a `use` was expanded from (the circuit check knows its dipoles)
    sym: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}$")] | None = None


Shape = Annotated[
    Line
    | Arrow
    | Path
    | Circle
    | Ellipse
    | RectEl
    | Polygon
    | Dot
    | Axes
    | Curve
    | Brace
    | Dimension
    | Guide
    | Waves
    | Arc
    | Group,
    Field(discriminator="type"),
]
Group.model_rebuild()


AnchorName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,23}$")]


class Use(_Model):
    """A symbol placed on the board: `lib:<name>` (built-in library) or a `header.symbols`
    name; moved to (x, y), scaled, rotated (degrees) about its origin.

    Expanded before validation into a group of drawings with the same id; its anchors become
    usable as `"<id>.<anchor>"` in `from` / `to` of lines, arrows, guides and dimensions.
    """

    type: Literal["use"]
    id: Id
    symbol: Annotated[str, StringConstraints(pattern=r"^(lib:)?[a-z][a-z0-9_]{0,31}$")]
    x: Num
    y: Num
    scale: float = Field(1, gt=0, le=8)
    rotate: float = Field(0, ge=-360, le=360)
    flip: bool = False  # mirrored left-right
    color: Color | None = None  # stroke color of every drawing of the symbol
    fill: Color | None = None  # replaces the symbol's main fill
    params: dict[Name, float | str] = Field(default_factory=dict, max_length=8)
    in_: Id | None = Field(None, alias="in")


class Symbol(_Model):
    """A symbol of the scenario: drawings in local coordinates (origin = its anchor point
    for `use`), drawn once and reused, with named anchors."""

    name: Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,31}$")]
    items: list[Shape] = Field(min_length=1, max_length=32)
    anchors: dict[AnchorName, tuple[float, float]] = Field(default_factory=dict, max_length=12)


class Note(_Written):
    """Sticky note: folded in the reserved top-right corner (small tilted sheet, its title).

    When drawn, it is shown unfolded over the board during that beat, then folds back into
    the corner (`open: false`: it appears folded at once). The student reopens it by a click.
    The unfolded content is drawn over the board on demand: no overlap check.
    """

    type: Literal["note"]
    id: Id
    title: _text(40) | None = None
    lines: list[_text(120)] = Field(default_factory=list, max_length=8)
    sketch: list[Shape] = Field(default_factory=list, max_length=12)
    open: bool = True

    @model_validator(mode="after")
    def _not_empty(self):
        if not self.lines and not self.sketch:
            raise ValueError("a note needs lines or a sketch")
        return self


# --- Engines: structures laid out by the code (expanded before validation) ---------------
#
# The scenario gives data, never inner coordinates: the code computes the layout, expands
# the engine into pieces (texts centered in cells, groups of lines...) with ids
# "<engine id>_<part>", and the validator checks every piece. A part is revealed with
# `draw.parts` / `reveal`, highlighted or pointed at as "<engine id>.<part>".

EngineId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]{0,9}$")]
PartName = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,23}$")]
LocalId = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9]{0,13}$")]
SymbolRef = Annotated[str, StringConstraints(pattern=r"^(lib:)?[a-z][a-z0-9_]{0,31}$")]
Cell = _text(60)
SignMark = Literal["+", "-", "0", "||", ""]


class _Engine(_Ink):
    id: EngineId
    x: float = Field(ge=0, le=1600)  # top-left corner of the whole block
    y: float = Field(ge=0, le=900)
    size: Literal["s", "m"] = "s"  # size of its texts


class SignRow(_Model):
    """A sign row: one mark per slot, slots = points and intervals between them (2n - 1)."""

    label: Cell
    signs: list[SignMark] = Field(min_length=1, max_length=23)


class VariationRow(_Model):
    """The row of f: a value per x ("" none, "||" forbidden value, "a||b" limits on each
    side); `trend` (up / down per interval) is optional and must agree with the sign row."""

    label: Cell
    values: list[_text(30) | Literal[""]] = Field(min_length=2, max_length=12)
    trend: list[Literal["up", "down"]] | None = None


class GridRow(_Model):
    label: Cell
    cells: list[Cell] = Field(min_length=1, max_length=8)


class Table(_Engine):
    """Table. Parts: rows `r0` (header), `r1`..., cells `r<i>c<j>` (column 0 = labels).

    - variation: `xs` (values of x), `signs` = [the f' row], `var` = the f row; arrows are
      drawn from the sign of f'.
    - sign: `xs`, `signs` = factor rows then the product row (checked: product of the signs).
    - grid: `head` (corner then column headers) and `rows`; `total`: Total row and column
      computed by the code (numbers only).
    """

    type: Literal["table"]
    kind: Literal["variation", "sign", "grid"]
    xlabel: Cell = "$x$"
    xs: list[_text(30)] = Field(default_factory=list, max_length=12)
    signs: list[SignRow] = Field(default_factory=list, max_length=6)
    var: VariationRow | None = None
    head: list[Cell | Literal[""]] = Field(default_factory=list, max_length=9)
    rows: list[GridRow] = Field(default_factory=list, max_length=8)
    total: bool = False


class TreeNode(_Model):
    """A node: a text (inline LaTeX allowed) or a symbol; `p`: label of the edge from its
    parent (a probability in a probability tree); `result`: text at the end of a leaf."""

    id: LocalId
    parent: LocalId | None = None
    label: Cell | None = None
    symbol: SymbolRef | None = None
    p: _text(24) | None = None
    result: _text(40) | None = None


class TreeEdge(_Model):
    a: LocalId
    b: LocalId
    label: _text(24) | None = None


class Tree(_Engine):
    """Nodes and edges laid out by the code. Parts: each node id (node, edge from its
    parent, its label), `e_<a>_<b>` for a graph edge, `l<k>` for a network layer.

    - probability: weighted tree (sum of the `p` of the children of a node = 1, checked);
    - hierarchy: org chart, decision or search tree;
    - graph: vertices on a circle (deterministic), `edges`, `directed`;
    - network: `layers` (neurons per layer), full connections.
    """

    type: Literal["tree"]
    kind: Literal["probability", "hierarchy", "graph", "network"]
    dir: Literal["right", "down"] = "right"
    nodes: list[TreeNode] = Field(default_factory=list, max_length=31)
    edges: list[TreeEdge] = Field(default_factory=list, max_length=30)
    directed: bool = False
    layers: list[Annotated[int, Field(ge=1, le=8)]] = Field(default_factory=list, max_length=6)
    layer_labels: list[_text(24)] = Field(default_factory=list, max_length=6)
    gap: float = Field(110, ge=40, le=400)  # between two levels


class FlowBox(_Model):
    id: LocalId
    text: _text(80)
    shape: Literal["rect", "round", "diamond", "oval", "parallelogram"] = "round"
    row: int | None = Field(None, ge=0, le=7)
    col: int | None = Field(None, ge=0, le=7)
    fill: Color | None = None


class FlowArrow(_Model):
    a: LocalId
    b: LocalId
    label: _text(30) | None = None  # a verb: "nomme", "contrôle", "entraîne"
    dash: bool = False


class Flow(_Engine):
    """Boxes and labelled arrows. Parts: each box id, `a<k>` for the k-th arrow.

    Layout: in layers along `dir` from the arrows, or the grid given by `row` / `col`.
    Presets: `actantiel` (box ids destinateur, objet, destinataire, adjuvant, sujet,
    opposant; arrows added), `pyramide` (boxes = floors from the top).
    """

    type: Literal["flow"]
    dir: Literal["down", "right"] = "down"
    preset: Literal["actantiel", "pyramide"] | None = None
    boxes: list[FlowBox] = Field(min_length=1, max_length=16)
    arrows: list[FlowArrow] = Field(default_factory=list, max_length=24)
    box_w: float = Field(220, ge=80, le=600)  # wrapping width of a box text
    gap: float = Field(80, ge=30, le=300)


class TimelineRegister(_Model):
    label: _text(30)
    color: Color | None = None


class TimelineEvent(_Model):
    id: LocalId
    date: float
    label: _text(60)
    lane: int = Field(0, ge=0, le=3)  # index in `registers`
    symbol: SymbolRef | None = None
    params: dict[Name, float | str] = Field(default_factory=dict, max_length=8)


class TimelinePeriod(_Model):
    id: LocalId
    start: float
    end: float
    label: _text(60)
    lane: int = Field(0, ge=0, le=3)  # index in `registers`


class TimelineSpan(_Model):
    """A duration arrow between two dates, under the registers."""

    id: LocalId
    start: float
    end: float
    label: _text(40)


class Timeline(_Engine):
    """Time axis at a fixed scale, registers stacked above it. Parts: `axis`, `reg<k>`
    (register label), each event / period / span id.

    `breaks`: spans cut out of the axis (drawn as a zigzag); every date must be on the axis.
    """

    type: Literal["timeline"]
    w: float = Field(1000, ge=300, le=1550)  # axis length
    start: float
    end: float
    step: float = Field(gt=0)  # one tick every `step`
    unit: Literal["year", "century", "step"] = "year"
    registers: list[TimelineRegister] = Field(default_factory=list, max_length=4)
    events: list[TimelineEvent] = Field(default_factory=list, max_length=16)
    periods: list[TimelinePeriod] = Field(default_factory=list, max_length=12)
    spans: list[TimelineSpan] = Field(default_factory=list, max_length=6)
    breaks: list[tuple[float, float]] = Field(default_factory=list, max_length=2)


class Crowd(_Engine):
    """N varied stick figures (ages, expressions) picked from `seed`. Parts: `p<k>`."""

    type: Literal["crowd"]
    n: int = Field(ge=1, le=30)
    seed: int = 1
    per_row: int = Field(10, ge=1, le=15)
    scale: float = Field(0.8, ge=0.4, le=1.5)


class IconGroup(_Model):
    label: _text(40)
    count: int = Field(ge=0, le=100)
    color: Color | None = None
    age: Literal["enfant", "jeune", "adulte", "age"] | None = None  # style bonhomme


class IconArray(_Engine):
    """A grid of n silhouettes, colored by group (counts sum to n), with a legend built by
    the code ("30 sur 100 (30 %)"). Parts: rows `r<k>`, `legend`."""

    type: Literal["icon_array"]
    n: int = Field(ge=2, le=100)
    cols: int = Field(10, ge=2, le=16)
    groups: list[IconGroup] = Field(min_length=2, max_length=4)
    style: Literal["silhouette", "bonhomme"] = "silhouette"
    legend: bool = True


FigureItem = Annotated[
    Text
    | Math
    | ListEl
    | Line
    | Arrow
    | Path
    | Circle
    | Ellipse
    | RectEl
    | Polygon
    | Dot
    | Axes
    | Curve
    | Brace
    | Dimension
    | Guide
    | Waves
    | Arc
    | Group
    | Use
    | Table
    | Tree
    | Flow
    | Timeline
    | Crowd
    | IconArray,
    Field(discriminator="type"),
]


class Figure(_Model):
    """Cahier layout: a drawing block with its own local frame (0, 0 = its top-left corner).

    Placed by the code in the `figures` zone, top-aligned with the text block it goes with
    (`with`), else under the previous figure (not above the last text block); `large` (S08n):
    on figures + marge next to the text when it fits there, else (or `"plein"`) the whole
    width, under the current text. Its items get `"in": <figure id>`; more items come
    later with `{"do": "draw", "el": {..., "in": <figure id>}}`. It appears at once.
    """

    type: Literal["figure"]
    id: Id
    # the bounds for the model; beyond (S08l), only with `fit` (checked in _fits)
    w: float = Field(gt=0, json_schema_extra={"maximum": FIGURE_MAX_LARGE_W})
    h: float = Field(gt=0, json_schema_extra={"maximum": FIGURE_MAX_H})
    with_: Id | None = Field(None, alias="with")
    large: bool | Literal["plein"] = False
    # T4: none: `visuel` (centre); `fil`: in the left column, reduced to its width
    zone: Literal["visuel", "fil"] | None = None
    items: list[FigureItem] = Field(default_factory=list, max_length=FIGURE_ITEMS_MAX)
    # set by the code (S08l): the figure is shown reduced by this factor, its local frame
    # (w, h) unchanged, when its drawings do not fit the largest figure
    fit: float = Field(1.0, ge=FIGURE_FIT_MIN, le=1.0)
    # set by the code (S08o): drawings that go out at the left or the top: the local frame
    # grows on that side, its origin moved by (dx, dy) in the figure (w, h include it)
    shift: tuple[float, float] = (0.0, 0.0)

    @model_validator(mode="after")
    def _fits(self):
        if self.large and self.with_ is not None:
            raise ValueError("a large figure goes under the current text: no `with`")
        if self.h * self.fit > FIGURE_MAX_H + 0.01:
            raise ValueError(f"a figure is at most {FIGURE_MAX_H:g} tall (h={self.h:g})")
        if self.large and self.w * self.fit > FIGURE_MAX_LARGE_W + 0.01:
            raise ValueError(
                f"a large figure is at most {FIGURE_MAX_LARGE_W:g} wide (w={self.w:g})"
            )
        if not self.large and self.w * self.fit > FIGURE_MAX_W + 0.01:
            raise ValueError(
                f"a figure of the figures zone is at most {FIGURE_COL[1]:g} wide"
                f" (w={self.w:g}): narrow it, or set large: true (at most {WIDE_COL[1]:g} next to"
                f' the text, {FIGURE_MAX_LARGE_W:g} with "large": "plein")'
            )
        return self


Element = Annotated[
    Text
    | Math
    | ListEl
    | Note
    | Line
    | Arrow
    | Path
    | Circle
    | Ellipse
    | RectEl
    | Polygon
    | Dot
    | Axes
    | Curve
    | Brace
    | Dimension
    | Guide
    | Waves
    | Arc
    | Group
    | Use
    | Table
    | Tree
    | Flow
    | Timeline
    | Crowd
    | IconArray
    | Figure,
    Field(discriminator="type"),
]

ENGINE_TYPES = frozenset({"table", "tree", "flow", "timeline", "crowd", "icon_array"})

TEXT_TYPES = frozenset({"text", "math", "list"})


# --- Actions and beats ------------------------------------------------------------------


class Draw(_Model):
    """Write or trace an element (fade: appear at once instead).

    parts: for an engine, the parts drawn now (all by default); the others come with
    `reveal` later in the same step.
    """

    do: Literal["draw"]
    el: Element
    fade: bool = False
    parts: list[PartName] | None = Field(None, max_length=64)


class Reveal(_Model):
    """Draw more parts of an engine drawn earlier in the same step (row, branch, box...)."""

    do: Literal["reveal"]
    id: Id
    parts: list[PartName] = Field(min_length=1, max_length=64)
    fade: bool = False


class Erase(_Model):
    do: Literal["erase"]
    ids: list[Id | PartRef] = Field(min_length=1, max_length=EXPANDED_MAX)


class Highlight(_Model):
    """Highlight an element, or every piece of an engine part (`"arbre.m"`)."""

    do: Literal["highlight"]
    id: Id | PartRef
    color: Color | None = None


class PointAt(_Model):
    """Gribou points at an element or an engine part."""

    do: Literal["point"]
    id: Id | PartRef


class Animate(_Model):
    do: Literal["animate"]
    var: Name
    to: float
    dur: float = Field(gt=0, le=60)
    ease: Literal["linear", "smooth"] = "smooth"


class Clock(_Model):
    """Make a variable run at `rate` units per second until a bound (0 stops it)."""

    do: Literal["clock"]
    var: Name
    rate: float


class SetVar(_Model):
    do: Literal["set"]
    var: Name
    value: float


class Section(_Model):
    """Cahier layout: a section title across the whole width; its step of the plan is shown
    in progress (checked at the end of the step)."""

    do: Literal["section"]
    title: _text(80)
    bold: bool = True
    # X1 (set by the code, never by the model): the section opens a blank zone under everything
    # written (the practice exercise at the end of a board: never over what is written)
    blank: SkipJsonSchema[bool] = False


class Strike(_Model):
    """Cahier layout: cross out texts that became wrong or outdated (they stay in place)."""

    do: Literal["strike"]
    ids: list[Id] = Field(min_length=1, max_length=12)
    # S13zb: items of a list only (rank from 0; one list in `ids`): lines of the « Au
    # programme » that the student's wish made useless
    items: list[Annotated[int, Field(ge=0, le=7)]] | None = None


MARK_KINDS = ("circle", "underline", "mark", "box", "tick", "cross")


class Mark(_Model):
    """Felt-pen emphasis traced while the sentence is said, that stays on the board (until the
    target is erased), like on a teacher's copy (S08g):
    circle (hand-drawn ellipse), underline, mark (fluo highlighter under the target), box
    (frame around a block of text), tick (a check mark at the end of the line), cross (SN2: a
    stroke through the target, terms that cancel out; an invalid one is left out by the code).

    id: an element or an engine part ("<engine>.<part>"); text: a piece of a text or a list
    item (its `nth` occurrence, 1 by default) instead of the whole element (not for box).
    """

    do: Literal["circle", "underline", "mark", "box", "tick", "cross"]
    id: Id | PartRef
    text: _text(120) | None = None
    nth: int = Field(1, ge=1, le=20)
    color: Color | None = None
    # set by the code: the pieces of an engine part ("<engine>.<part>")
    pieces: list[Id] | None = Field(None, max_length=EXPANDED_MAX)


ANNOTATE_GAP = 44  # room left for the arrow between an annotation and its target


class Annotate(_Model):
    """SN3: a short remark added later next to an element already on the board, with a small
    arrow towards it (a legend, a unit, « attention au signe »).

    Replaced by the code with a small text placed near the target (`points_to`). A wrong one
    (unknown or erased target, no room next to it) is left out by the code: never an error.
    """

    do: Literal["annotate"]
    id: Id  # the element annotated
    text: _text(60)
    side: Literal["right", "below", "left", "above"] = "right"
    arrow: bool = True


Action = Annotated[
    Draw
    | Reveal
    | Erase
    | Highlight
    | PointAt
    | Animate
    | Clock
    | SetVar
    | Section
    | Strike
    | Mark
    | Annotate,
    Field(discriminator="do"),
]


class Beat(_Model):
    """One spoken sentence and what happens while it is said."""

    say: _text(400)
    # at most ACTIONS_MAX actions are written (checked before the engines are expanded);
    # an engine becomes one action per piece
    do: list[Action] = Field(default_factory=list, max_length=EXPANDED_MAX)


# --- Questions ----------------------------------------------------------------------------


class NumberAnswer(_Model):
    """Number; tol is absolute (none: 1 % relative); expr: how it is computed (checked)."""

    type: Literal["number"]
    value: float
    tol: float | None = Field(None, ge=0)
    unit: _text(16) | None = None
    expr: Expr | None = None


class ExprAnswer(_Model):
    """Expression compared symbolically (SymPy); free symbols allowed."""

    type: Literal["expr"]
    value: Expr


class ChoiceAnswer(_Model):
    type: Literal["choice"]
    index: int = Field(ge=0)


class TextAnswer(_Model):
    type: Literal["text"]
    criteria: list[_text(200)] = Field(min_length=1, max_length=5)


Answer = Annotated[
    NumberAnswer | ExprAnswer | ChoiceAnswer | TextAnswer, Field(discriminator="type")
]


# Q4 (DECISIONS 12/12 22 h): `methode`, « À ton avis, on fait quoi ? » (3 approaches), asked
# in an exercise before the method is on the board; then the student computes (`calcul`)
GENRES = ("predire", "calcul", "qcm", "completer", "methode")
Genre = Literal["predire", "calcul", "qcm", "completer", "methode"]
GENRE_ALIASES = {
    "method": "methode",
    "question de methode": "methode",
    "demarche": "methode",
    "prediction": "predire",
    "predire la suite": "predire",
    "calculer": "calcul",
    "application": "calcul",
    "choix": "qcm",
    "quiz": "qcm",
    "completer le tableau": "completer",
    "completion": "completer",
    "complete": "completer",
}


def read_genre(value):
    """A genre written otherwise (« QCM », « prédire ») read; unknown: None."""
    if value is None:
        return None
    key = str(value).casefold().strip().replace("é", "e").replace("è", "e")
    key = GENRE_ALIASES.get(key, key)
    return key if key in GENRES else None


ERRORS_MAX = 3  # Q5: typical errors carried by a question


class TypicalError(_Model):
    """Q5 (DECISIONS 13/12 1 h 50, point 1): a typical wrong answer to a question: the answer
    or its form (`reponse`: a value, a choice, an expression), its cause in one sentence, the
    way to take it up in one sentence. Recognised by the code in the student's answer."""

    reponse: _text(120)
    cause: Annotated[str, StringConstraints(max_length=200)] = ""
    reprise: Annotated[str, StringConstraints(max_length=200)] = ""


def _errors_read(value):
    """Typical errors read without ever failing: each entry with a `reponse` text kept (texts
    cut to their length), the others dropped, 3 at most."""
    if not isinstance(value, list):
        return []
    out = []
    for item in value:
        if isinstance(item, TypicalError):
            out.append(item)
            continue
        if not isinstance(item, dict) or not isinstance(item.get("reponse"), str | int | float):
            continue
        reponse = str(item["reponse"]).strip()[:120]
        if not reponse:
            continue
        cause = item.get("cause") if isinstance(item.get("cause"), str) else ""
        reprise = item.get("reprise") if isinstance(item.get("reprise"), str) else ""
        out.append(TypicalError(reponse=reponse, cause=cause[:200], reprise=reprise[:200]))
    return out[:ERRORS_MAX]


class Question(_Model):
    ask: _text(300)
    at: Place | None = None  # none: next block of the text column (cahier)
    answer: Answer
    choices: list[_text(120)] | None = Field(None, min_length=2, max_length=6)
    hints: list[_text(300)] = Field(min_length=1, max_length=2)
    solution: list[Beat] = Field(min_length=1, max_length=8)
    # R7: the kind of a short question of the « Je participe » mode (predict what comes next,
    # a small calculation, a quick 3-choice MCQ, complete the board); absent: found by the code
    genre: Genre | None = None
    # Q5: 2 or 3 typical errors (the distractors of a QCM, the error struck by the solution);
    # unreadable entries dropped, never a refused step
    erreurs: list[TypicalError] = Field(default_factory=list, max_length=ERRORS_MAX)

    @field_validator("erreurs", mode="before")
    @classmethod
    def _errors_never_fail(cls, value):
        return _errors_read(value)

    @field_validator("genre", mode="before")
    @classmethod
    def _genre_never_fails(cls, value):
        """A genre written otherwise (« QCM », « prédire ») is read; unknown: dropped (the code
        finds it from the answer), never a refused step."""
        return read_genre(value)

    @model_validator(mode="after")
    def _choices(self):
        is_choice = self.answer.type == "choice"
        if is_choice and not self.choices:
            raise ValueError("a choice answer needs choices")
        if not is_choice and self.choices:
            raise ValueError("choices are only allowed with a choice answer")
        if is_choice and self.answer.index >= len(self.choices):
            raise ValueError(f"answer index {self.answer.index} is out of the choices")
        return self


# --- Boards, steps, header ---------------------------------------------------------------


class Zone(_Model):
    id: Id
    x: float = Field(ge=0)
    y: float = Field(ge=0)
    w: float = Field(gt=0)
    h: float = Field(gt=0)

    def rect(self) -> Rect:
        return Rect(self.x, self.y, self.w, self.h)

    @model_validator(mode="after")
    def _inside(self):
        if not self.rect().inside_board():
            raise ValueError(f"zone {self.id!r} goes outside the {BOARD.w:g}x{BOARD.h:g} board")
        return self


class NewBoard(_Model):
    """Open a new board at the start of the step; the previous one becomes a thumbnail."""

    id: Id
    zones: list[Zone] = Field(default_factory=list, max_length=12)


class Overlap(_Model):
    """A wanted overlap between two elements (everything else must not overlap)."""

    ids: tuple[Id, Id]
    why: _text(120)


class NewWord(_Model):
    """S14f: a new technical word of a step, pinned in the margin with its one-line definition."""

    term: _text(40)
    definition: _text(140)


class Step(_Model):
    """A self-contained step: refers only to the header and to previous steps."""

    id: Id
    kind: Kind
    board: NewBoard | None = None
    beats: list[Beat] = Field(min_length=1, max_length=20)
    question: Question | None = None
    # 20 asked of the model (prompt); G1: room for the contacts the code declares in a figure
    overlaps: list[Overlap] = Field(default_factory=list, max_length=40)
    word: NewWord | None = None  # S14f: optional, at most one per step (first appearance)
    # R48 (set by the code, never by the model): the beats at the head of the step that close
    # the step before it (Q5: the take-up of a wrong answer, « il fallait… »); the passage
    # through the plan plays after them, not before
    reprise: SkipJsonSchema[int] = Field(default=0, ge=0, le=20)

    @field_validator("word", mode="before")
    @classmethod
    def _word_never_fails(cls, value):
        """A new word that does not fit (too long, wrong shape) is dropped, never a failed step."""
        if value is None or isinstance(value, NewWord):
            return value
        try:
            return NewWord.model_validate(value)
        except ValidationError:
            return None

    @model_validator(mode="after")
    def _kind(self):
        if self.kind == "question" and self.question is None:
            raise ValueError("a question step needs a question")
        if self.kind == "explain" and self.question is not None:
            raise ValueError("an explain step cannot have a question")
        return self


class Var(_Model):
    """Animated variable."""

    name: Name
    unit: _text(12) | None = None
    init: float
    min: float
    max: float

    @model_validator(mode="after")
    def _bounds(self):
        if not self.min < self.max:
            raise ValueError("min must be lower than max")
        if not self.min <= self.init <= self.max:
            raise ValueError("init must be within [min, max]")
        return self


class Const(_Model):
    """Named constant of the problem (a = 1, b = -3...), usable in every expression."""

    name: Name
    value: float
    unit: _text(12) | None = None


class Def(_Model):
    """Named quantity computed from variables and earlier defs."""

    name: Name
    expr: Expr
    unit: _text(12) | None = None


_objet_rx = re.compile  # patterns only (no Python evaluation)
_OBJET = _objet_rx(r"^(nouveau|reprend):([a-z][a-z0-9_]{0,31})$")


class PlanItem(_Model):
    id: Id
    title: _text(80)
    kind: Kind
    dur: float = Field(gt=0, le=600)
    # Q4 (DECISIONS 12/12 22 h): the genre of the step's question declared in the plan (the
    # code checks `methode`); unknown: dropped, never a refused plan
    genre: Genre | None = None
    # Q4: the central object of an explanation step: `nouveau:<figure id>` (drawn there) or
    # `reprend:<figure id>` (a new drawing in a figure already on the board); unreadable:
    # dropped, never a refused plan
    objet: str | None = None

    @field_validator("genre", mode="before")
    @classmethod
    def _plan_genre_never_fails(cls, value):
        return read_genre(value)

    @field_validator("objet", mode="before")
    @classmethod
    def _objet_never_fails(cls, value):
        if not isinstance(value, str):
            return None
        key = value.strip().replace(" ", "")
        return key if _OBJET.fullmatch(key) else None


class Header(_Model):
    version: Literal[1]
    lang: Annotated[str, StringConstraints(pattern=r"^[a-z]{2}(-[A-Z]{2})?$")]
    # pages: fixed 1600 x 900 boards with zones; cahier: endless notebook, blocks laid out
    # by the code in two columns (texts, figures), figures with a local frame
    layout: Literal["pages", "cahier"] = "pages"
    title: _text(120)
    mode: Literal["exercise", "notion", "exam"]
    # S11d: target length chosen by the model from the difficulty (pace.TARGET_LENGTH);
    # absent: the target of the mode
    length: Literal["court", "moyen", "long"] | None = None
    # S13i: the student's level, found by the model from the statement and the document
    # (French curricula); licence and master raise the length (prompts.level_header)
    niveau: Literal["college", "lycee", "prepa_bts_but", "licence", "master"] | None = None

    @field_validator("niveau", mode="before")
    @classmethod
    def _level_in_words(cls, value: Any) -> Any:
        """R45: the model may name the level in its own words (« sup », « supérieur », « L2 »,
        « terminale »): read as one of the five, never refused nor lost for that."""
        if isinstance(value, str) and value not in LEVELS:
            return level_of(value) or value
        return value

    # S13p: the request completed by the model (4 to 7 sub-notions a good lesson of this level
    # covers, in order; for an exercise, what each question asks to know how to do): the plan
    # covers them, the tutor announces them
    objectifs: list[_text(80)] = Field(default_factory=list, max_length=8)
    # SN4: the plan steps that end a key notion: the player asks the student where they are
    # (confidence scale) after them; anything unreadable is dropped, never a refused header
    notions_cles: list[str] = Field(default_factory=list, max_length=3)

    @field_validator("notions_cles", mode="before")
    @classmethod
    def _key_steps_never_fail(cls, value):
        if not isinstance(value, list):
            return []
        ids = [v for v in value if isinstance(v, str) and 0 < len(v) <= 40]
        return list(dict.fromkeys(ids))[:3]

    # S13z2: a science exercise whose situation can be drawn (a ski jump, a circuit): its
    # first step draws the schema, the resolution goes on over it (check.py)
    schema_situation: bool = False
    # T4 (set by the code, never by the model): the board is laid out in four named zones
    # (`fil`, `visuel`, `programme`, `aparte`, layout.ZONE_NAMES); a step that no longer fits
    # the screen opens a blank zone under the others. Absent (old lessons): the S08n layout.
    quatre_zones: SkipJsonSchema[bool] = False
    # S13q: room for the 2 opening steps of the player and the mini-steps of the questions
    # (the model writes 4 to 10 steps, prompt rule); 20 stopped a long lesson with questions
    plan: list[PlanItem] = Field(min_length=1, max_length=STEPS_MAX)
    vars: list[Var] = Field(default_factory=list, max_length=12)
    consts: list[Const] = Field(default_factory=list, max_length=20)
    defs: list[Def] = Field(default_factory=list, max_length=20)
    zones: list[Zone] = Field(default_factory=list, max_length=12)
    symbols: list[Symbol] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def _names(self):
        _unique([s.name for s in self.symbols], "symbol name")
        _unique([p.id for p in self.plan], "plan id")
        _unique([z.id for z in self.zones], "zone id")
        names = [v.name for v in self.vars] + [c.name for c in self.consts]
        names += [d.name for d in self.defs]
        _unique(names, "variable, const or def name")
        for name in names:
            if name in RESERVED:
                raise ValueError(f"{name!r} is a reserved name")
        return self


class Scenario(_Model):
    header: Header
    steps: list[Step] = Field(min_length=1, max_length=STEPS_MAX)


def _unique(values: list[str], what: str) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise ValueError(f"duplicate {what} {value!r}")
        seen.add(value)
