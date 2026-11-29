"""Lesson scenario, schema v1: the single source of truth (exported to JSON Schema and TS).

Structure only. Context checks (references, zones, reserved areas) live in check.py;
geometry (placement, overlaps, reserved areas over time) in validate.py.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from .expr import EXPR_MAX_LEN, EXPR_PATTERN, RESERVED
from .layout import BOARD, Rect

SCHEMA_VERSION = 1
PATH_PATTERN = r"^[MLHVCSQTAZmlhvcsqtaz0-9 ,.\-]+$"


class _Model(BaseModel):
    model_config = ConfigDict(extra="forbid")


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


def _text(max_len: int):
    return Annotated[str, StringConstraints(min_length=1, max_length=max_len)]


# --- Placement of texts (never coordinates) -----------------------------------------


class InZone(_Model):
    """Stacked top to bottom by the code inside a named zone."""

    zone: Id


class Anchor(_Model):
    """Placed by the code next to another element."""

    near: Id
    side: Literal["above", "below", "left", "right"] = "below"
    gap: float = Field(16, ge=0, le=200)


Place = InZone | Anchor


# --- Text-like elements -----------------------------------------------------------------


class _Ink(_Model):
    color: Color | None = None
    role: Role | None = None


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
    """Handwritten text; inline LaTeX between $...$; {{expr}} shows a live value."""

    type: Literal["text"]
    id: Id
    text: _text(300)
    at: Place
    size: Size = "m"


class Math(_Written):
    """Display formula (MathJax)."""

    type: Literal["math"]
    id: Id
    tex: _text(400)
    at: Place
    size: Size = "m"


class ListEl(_Written):
    type: Literal["list"]
    id: Id
    items: list[_text(200)] = Field(min_length=1, max_length=8)
    at: Place
    ordered: bool = False
    size: Size = "m"


# --- Drawings (free coordinates) -----------------------------------------------------


class _Stroke(_Ink):
    width: float = Field(3, gt=0, le=16)
    dash: bool = False


class _Filled(_Stroke):
    fill: Color | None = None
    fill_opacity: float = Field(1, ge=0, le=1)


class Line(_Stroke):
    type: Literal["line"]
    id: Id
    x1: Num
    y1: Num
    x2: Num
    y2: Num
    on: Id | None = None


class Arrow(_Stroke):
    type: Literal["arrow"]
    id: Id
    x1: Num
    y1: Num
    x2: Num
    y2: Num
    head: Literal["end", "both"] = "end"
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


class Group(_Model):
    """Drawings moved together: translate (dx, dy), rotate (degrees) and scale about (ox, oy)."""

    type: Literal["group"]
    id: Id
    items: list["Shape"] = Field(min_length=1, max_length=32)
    dx: Num = 0
    dy: Num = 0
    rotate: Num = 0
    scale: Num = 1
    ox: float = 0
    oy: float = 0


Shape = Annotated[
    Line | Arrow | Path | Circle | Ellipse | RectEl | Polygon | Dot | Axes | Curve | Brace | Group,
    Field(discriminator="type"),
]
Group.model_rebuild()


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
    | Group,
    Field(discriminator="type"),
]

TEXT_TYPES = frozenset({"text", "math", "list"})


# --- Actions and beats ------------------------------------------------------------------


class Draw(_Model):
    """Write or trace an element (fade: appear at once instead)."""

    do: Literal["draw"]
    el: Element
    fade: bool = False


class Erase(_Model):
    do: Literal["erase"]
    ids: list[Id] = Field(min_length=1, max_length=32)


class Highlight(_Model):
    do: Literal["highlight"]
    id: Id
    color: Color | None = None


class PointAt(_Model):
    """Gribou points at an element."""

    do: Literal["point"]
    id: Id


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


Action = Annotated[
    Draw | Erase | Highlight | PointAt | Animate | Clock | SetVar, Field(discriminator="do")
]


class Beat(_Model):
    """One spoken sentence and what happens while it is said."""

    say: _text(400)
    do: list[Action] = Field(default_factory=list, max_length=12)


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


class Question(_Model):
    ask: _text(300)
    at: Place
    answer: Answer
    choices: list[_text(120)] | None = Field(None, min_length=2, max_length=6)
    hints: list[_text(300)] = Field(min_length=1, max_length=2)
    solution: list[Beat] = Field(min_length=1, max_length=8)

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


class Step(_Model):
    """A self-contained step: refers only to the header and to previous steps."""

    id: Id
    kind: Kind
    board: NewBoard | None = None
    beats: list[Beat] = Field(min_length=1, max_length=20)
    question: Question | None = None
    overlaps: list[Overlap] = Field(default_factory=list, max_length=20)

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


class PlanItem(_Model):
    id: Id
    title: _text(80)
    kind: Kind
    dur: float = Field(gt=0, le=600)


class Header(_Model):
    version: Literal[1]
    lang: Annotated[str, StringConstraints(pattern=r"^[a-z]{2}(-[A-Z]{2})?$")]
    title: _text(120)
    mode: Literal["exercise", "notion", "exam"]
    plan: list[PlanItem] = Field(min_length=1, max_length=20)
    vars: list[Var] = Field(default_factory=list, max_length=12)
    consts: list[Const] = Field(default_factory=list, max_length=20)
    defs: list[Def] = Field(default_factory=list, max_length=20)
    zones: list[Zone] = Field(default_factory=list, max_length=12)

    @model_validator(mode="after")
    def _names(self):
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
    steps: list[Step] = Field(min_length=1, max_length=20)


def _unique(values: list[str], what: str) -> None:
    seen = set()
    for value in values:
        if value in seen:
            raise ValueError(f"duplicate {what} {value!r}")
        seen.add(value)
