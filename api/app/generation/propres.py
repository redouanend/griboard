"""M5: clean figures (trial run by Claude on 15/12, points 8 to 11).

What the trial showed: two balls (the still ball of step 1 kept when the moving one came),
the t axis stopping at 3 s while the fall lasts 3.03 s, two empty boxes in the diagram of the
double circulation, red arrows and strokes linked to nothing, « 75 % » struck three times, a
figure of a notion reduced to one red disc.

Checked by the code on the figures (dumped steps, never evaluated but by the restricted
`expr` evaluator), refused once then signalled, like M2 and M3 (`error`, one message):

- `figure_empty_node`: a closed shape (rect, circle, ellipse, polygon) linked to another one
  by an arrow (a node of a diagram) with no text inside it or against it;
- `figure_orphan`: an arrow or a segment far from every other drawing of its figure, without
  a label (axes, curves, dashed reference lines and drawings that move are left out);
- `figure_repeated`: the same label written more than twice in one figure;
- `figure_poor`: a figure of a notion drawn with a single drawing (texts aside);
- `axis_short`: axes drawn in an earlier step that stop before the time of a curve traced with
  it runs out (axes drawn in the step itself are widened by the code, `fix_raw`).

Repaired by the code before the step is read (`fix_raw`, each a fix, never told the model):

- a drawing bound to a variable that takes up a still drawing of the same figure (same name,
  `ball` / `ball_t`, or the same role, or the same symbol) erases it in the same beat, just
  before it is drawn (the trial: one ball, the moving one);
- axes drawn in the step that hold a curve traced with the time: their range covers the
  whole time of the animation, rounded up (3.03 s -> 3.1).
"""

from __future__ import annotations

import logging
import math
import re
import unicodedata
from collections import Counter
from collections.abc import Iterator
from typing import Any

from app.generation import visuel
from app.scenario import expr

log = logging.getLogger(__name__)

CHECKS = ("figure_empty_node", "figure_orphan", "figure_repeated", "figure_poor", "axis_short")
TOUCH = 20.0  # px: an end of an arrow this close to a shape's outline touches it
NEAR = 28.0  # px: a label this close to a shape (or a stroke) goes with it
FAR = 48.0  # px: a stroke farther than this from every drawing is linked to nothing
REPEAT_MAX = 2  # the same label at most twice in one figure
REPEAT_MIN_CHARS = 2  # shorter labels (« A », « + ») are not counted
NEAR_MISS = 0.8  # axes of time drawn up to this share of the time's bound: widened to it
CLOSED = frozenset({"rect", "circle", "ellipse", "polygon"})
STROKES = frozenset({"line", "arrow"})
TEXTS = frozenset({"text", "math", "list"})
ENGINES = frozenset(visuel.ENGINES)
ROUND = frozenset({"circle", "point", "ellipse"})
CHAR_W = 0.5  # width of a character, share of the font size
LINE_H = 1.25
SIZES_PX = {"s": 26, "m": 35, "l": 48, "xl": 66}  # cahier sizes (metrics.CAHIER_SIZES_PX)

Box = tuple[float, float, float, float]  # x0, y0, x1, y1


# --- reading the steps -----------------------------------------------------------------------


def _dump(model: Any) -> dict:
    if isinstance(model, dict):
        return model
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json", exclude_unset=True, by_alias=True)
    return {}


def _beats(step: dict) -> list[dict]:
    beats = [b for b in step.get("beats") or [] if isinstance(b, dict)]
    q = step.get("question")
    if isinstance(q, dict):
        beats += [b for b in q.get("solution") or [] if isinstance(b, dict)]
    return beats


def _acts(step: dict) -> Iterator[dict]:
    for beat in _beats(step):
        for act in beat.get("do") or []:
            if isinstance(act, dict):
                yield act


class _Fig:
    """The drawings of one figure (local frame), in drawing order, with the step they come
    from and the ids erased since."""

    def __init__(self, fid: str, step: str) -> None:
        self.id = fid
        self.step = step  # the step that drew the figure
        self.els: list[tuple[dict, str]] = []  # (element, step id)


def _figures(steps: list[dict]) -> dict[str, _Fig]:
    """Each figure of `steps` with its drawings still on the board (erased ones left out)."""
    figs: dict[str, _Fig] = {}
    erased: set[str] = set()
    for step in steps:
        sid = str(step.get("id") or "")
        for act in _acts(step):
            if act.get("do") == "erase":
                erased |= {str(i) for i in act.get("ids") or []}
                continue
            el = act.get("el")
            if act.get("do") != "draw" or not isinstance(el, dict):
                continue
            if el.get("type") == "figure":
                fig = figs.setdefault(str(el.get("id")), _Fig(str(el.get("id")), sid))
                fig.els += [(i, sid) for i in el.get("items") or [] if isinstance(i, dict)]
            elif isinstance(el.get("in"), str) and el["in"] in figs:
                figs[el["in"]].els.append((el, sid))
    for fig in figs.values():
        fig.els = [(e, s) for e, s in fig.els if str(e.get("id")) not in erased]
    return figs


# --- numbers and boxes -----------------------------------------------------------------------


def env_of(header: Any, values: dict[str, float] | None = None) -> dict[str, float]:
    """The variables at their initial value (or `values`), then the defs that compute."""
    head = _dump(header)
    env: dict[str, float] = {}
    for v in head.get("vars") or []:
        if isinstance(v, dict) and isinstance(v.get("name"), str):
            env[v["name"]] = float(v.get("init", v.get("min", 0)) or 0)
    env.update(values or {})
    for d in head.get("defs") or []:
        if isinstance(d, dict) and isinstance(d.get("name"), str):
            try:
                env[d["name"]] = expr.evaluate(str(d.get("expr")), env)
            except Exception:  # noqa: BLE001 - a def that does not compute is left out
                continue
    return env


def _num(value: Any, env: dict[str, float]) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return float(value)
    if isinstance(value, str):
        try:
            return float(expr.evaluate(value, env))
        except Exception:  # noqa: BLE001 - unknown: no judgement on it
            return None
    return None


def _box(points: list[tuple[float, float]]) -> Box | None:
    if not points:
        return None
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _grow(b: Box, d: float) -> Box:
    return b[0] - d, b[1] - d, b[2] + d, b[3] + d


def _union(boxes: list[Box]) -> Box | None:
    return _box([(b[0], b[1]) for b in boxes] + [(b[2], b[3]) for b in boxes]) if boxes else None


def _segment(el: dict, env: dict[str, float]) -> tuple[float, float, float, float] | None:
    if el.get("from") or el.get("to"):
        return None  # tied to anchors of a symbol: linked by construction
    pts = [_num(el.get(k, 0), env) for k in ("x1", "y1", "x2", "y2")]
    if any(p is None for p in pts):
        return None
    return pts[0], pts[1], pts[2], pts[3]  # type: ignore[return-value]


def _shape_box(el: dict, env: dict[str, float], axes: dict[str, Box]) -> Box | None:
    """The box of a drawing in its figure's frame; None when unknown (an expression that does
    not compute, an engine of unknown size)."""
    kind = el.get("type")
    n = lambda k, d=0.0: _num(el.get(k, d), env)  # noqa: E731
    if kind == "rect":
        x, y, w, h = n("x"), n("y"), n("w"), n("h")
        if None in (x, y, w, h):
            return None
        return min(x, x + w), min(y, y + h), max(x, x + w), max(y, y + h)  # type: ignore[operator]
    if kind in ("circle", "arc"):
        cx, cy, r = n("cx"), n("cy"), n("r")
        return None if None in (cx, cy, r) else (cx - r, cy - r, cx + r, cy + r)  # type: ignore[operator]
    if kind == "ellipse":
        cx, cy, rx, ry = n("cx"), n("cy"), n("rx"), n("ry")
        if None in (cx, cy, rx, ry):
            return None
        return cx - rx, cy - ry, cx + rx, cy + ry  # type: ignore[operator]
    if kind == "point":
        x, y, r = n("x"), n("y"), n("r", 5)
        if el.get("on") or None in (x, y, r):
            return axes.get(str(el.get("on"))) if el.get("on") else None
        return x - r, y - r, x + r, y + r  # type: ignore[operator]
    if kind == "polygon":
        if el.get("on"):
            return axes.get(str(el["on"]))
        pts = []
        for p in el.get("points") or []:
            if isinstance(p, list | tuple) and len(p) == 2:
                x, y = _num(p[0], env), _num(p[1], env)
                if x is None or y is None:
                    return None
                pts.append((x, y))
        return _box(pts)
    if kind in ("line", "arrow", "dimension", "guide", "brace"):
        if el.get("on"):
            return axes.get(str(el["on"]))
        seg = _segment(el, env)
        return None if seg is None else _box([(seg[0], seg[1]), (seg[2], seg[3])])
    if kind == "axes":
        x, y, w, h = n("x"), n("y"), n("w"), n("h")
        return None if None in (x, y, w, h) else (x, y, x + w, y + h)  # type: ignore[operator]
    if kind == "curve":
        return axes.get(str(el.get("on")))
    if kind == "waves":
        x, y, w = n("x"), n("y"), n("w")
        rows, gap = el.get("rows", 3), el.get("gap", 12)
        if None in (x, y, w):
            return None
        return x, y - 6, x + w, y + rows * gap  # type: ignore[operator]
    if kind == "path":
        nums = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", str(el.get("d") or ""))]
        pts = list(zip(nums[0::2], nums[1::2], strict=False))
        return _box(pts)
    if kind == "use":  # before expansion: the symbol's size is not known here
        x, y, s = n("x"), n("y"), float(el.get("scale") or 1)
        return None if None in (x, y) else (x - 40 * s, y - 40 * s, x + 40 * s, y + 40 * s)  # type: ignore[operator]
    if kind == "group":
        return _group_box(el, env, axes)
    return None


def _group_box(el: dict, env: dict[str, float], axes: dict[str, Box]) -> Box | None:
    inner = [_shape_box(i, env, axes) for i in el.get("items") or [] if isinstance(i, dict)]
    if not inner or any(b is None for b in inner):
        return None
    u = _union([b for b in inner if b is not None])
    dx, dy = _num(el.get("dx", 0), env), _num(el.get("dy", 0), env)
    rot, sc = _num(el.get("rotate", 0), env), _num(el.get("scale", 1), env)
    if u is None or None in (dx, dy, rot, sc):
        return None
    ox, oy = float(el.get("ox") or 0), float(el.get("oy") or 0)
    a = math.radians(rot or 0)
    pts = []
    for x, y in ((u[0], u[1]), (u[2], u[1]), (u[0], u[3]), (u[2], u[3])):
        x, y = ox + (x - ox) * sc, oy + (y - oy) * sc  # type: ignore[operator]
        x, y = (
            ox + (x - ox) * math.cos(a) - (y - oy) * math.sin(a),
            oy + (x - ox) * math.sin(a) + (y - oy) * math.cos(a),
        )
        pts.append((x + dx, y + dy))  # type: ignore[operator]
    return _box(pts)


def _text_of(el: dict) -> str:
    if el.get("type") == "list":
        return " ".join(str(i) for i in el.get("items") or [])
    return str(el.get("text") or el.get("tex") or "")


def _text_box(el: dict, boxes: dict[str, Box]) -> Box | None:
    """The approximate box of a text of a figure: centred on `at.center`, or next to the box of
    `at.near` on its side."""
    at = el.get("at") if isinstance(el.get("at"), dict) else {}
    px = SIZES_PX.get(str(el.get("size") or "m"), 35)
    raw = re.sub(r"\$|\\[a-z]+|[{}]|\*\*", "", _text_of(el))
    w, h = max(1, len(raw)) * px * CHAR_W, px * LINE_H
    if isinstance(at.get("center"), list | tuple) and len(at["center"]) == 2:
        cx, cy = float(at["center"][0]), float(at["center"][1])
        return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
    near = boxes.get(str(at.get("near") or ""))
    if near is None:
        return None
    gap = float(at.get("gap", 16) or 0)
    side = at.get("side") or "below"
    mx, my = (near[0] + near[2]) / 2, (near[1] + near[3]) / 2
    if side == "above":
        return mx - w / 2, near[1] - gap - h, mx + w / 2, near[1] - gap
    if side == "left":
        return near[0] - gap - w, my - h / 2, near[0] - gap, my + h / 2
    if side == "right":
        return near[2] + gap, my - h / 2, near[2] + gap + w, my + h / 2
    return mx - w / 2, near[3] + gap, mx + w / 2, near[3] + gap + h


def _point_box(p: tuple[float, float], b: Box) -> float:
    """Distance from a point to a box (0 inside)."""
    dx = max(b[0] - p[0], 0.0, p[0] - b[2])
    dy = max(b[1] - p[1], 0.0, p[1] - b[3])
    return math.hypot(dx, dy)


def _box_box(a: Box, b: Box) -> float:
    """Distance between two boxes (0 when they meet)."""
    dx = max(b[0] - a[2], 0.0, a[0] - b[2])
    dy = max(b[1] - a[3], 0.0, a[1] - b[3])
    return math.hypot(dx, dy)


def _to_outline(p: tuple[float, float], el: dict, b: Box) -> float:
    """Distance from a point to the outline of a closed shape (its box for a rect or a
    polygon; the circle or the ellipse itself); a point inside a small shape is on it."""
    w, h = b[2] - b[0], b[3] - b[1]
    if min(w, h) <= 2 * TOUCH:
        return _point_box(p, b)
    if el.get("type") in ("circle", "ellipse"):
        cx, cy, rx, ry = (b[0] + b[2]) / 2, (b[1] + b[3]) / 2, w / 2, h / 2
        k = math.hypot((p[0] - cx) / rx, (p[1] - cy) / ry)
        return abs(k - 1) * min(rx, ry)
    inside = b[0] <= p[0] <= b[2] and b[1] <= p[1] <= b[3]
    if not inside:
        return _point_box(p, b)
    return min(p[0] - b[0], b[2] - p[0], p[1] - b[1], b[3] - p[1])


def _seg_point(seg: tuple[float, float, float, float], p: tuple[float, float]) -> float:
    x1, y1, x2, y2 = seg
    dx, dy = x2 - x1, y2 - y1
    k = (
        0.0
        if dx == dy == 0
        else max(0.0, min(1.0, ((p[0] - x1) * dx + (p[1] - y1) * dy) / (dx * dx + dy * dy)))
    )
    return math.hypot(p[0] - x1 - k * dx, p[1] - y1 - k * dy)


def _seg_box(seg: tuple[float, float, float, float], b: Box) -> float:
    """Distance from a segment to a box (0 when it crosses it), sampled along the segment."""
    best = math.inf
    for i in range(21):
        k = i / 20
        p = (seg[0] + k * (seg[2] - seg[0]), seg[1] + k * (seg[3] - seg[1]))
        best = min(best, _point_box(p, b))
        if best == 0:
            break
    corners = ((b[0], b[1]), (b[2], b[1]), (b[0], b[3]), (b[2], b[3]))
    return min(best, *(_seg_point(seg, c) for c in corners))


def _key(text: str) -> str:
    flat = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9%=+\-]+", "", flat)


# --- the figure as the code sees it ----------------------------------------------------------


class _Scene:
    """The boxes of a figure's drawings (initial values of the variables)."""

    def __init__(self, fig: _Fig, header: dict, deps: dict[str, set[str]]) -> None:
        env = env_of(header)
        self.fig = fig
        self.moving: set[str] = set()
        self.boxes: dict[str, Box] = {}
        self.segs: dict[str, tuple[float, float, float, float]] = {}
        self.els: dict[str, dict] = {}
        self.unknown = False  # a drawing of unknown size (an engine): no orphan judged
        axes = {}
        for el, _ in fig.els:
            if el.get("type") == "axes":
                b = _shape_box(el, env, {})
                if b is not None:
                    axes[str(el.get("id"))] = b
        for el, _ in fig.els:
            eid = str(el.get("id") or "")
            self.els[eid] = el
            names: set[str] = set()
            for n in visuel.bound_names(el):
                names |= deps.get(n, set())
            if names:
                self.moving.add(eid)
            if el.get("type") in TEXTS:
                continue
            if el.get("type") in ENGINES:
                self.unknown = True
                continue
            b = _shape_box(el, env, axes)
            if b is not None:
                self.boxes[eid] = b
            if el.get("type") in STROKES and not el.get("on"):
                seg = _segment(el, env)
                if seg is not None:
                    self.segs[eid] = seg
        self.texts: dict[str, Box | None] = {}
        for el, _ in fig.els:
            if el.get("type") in TEXTS:
                eid = str(el.get("id") or "")
                self.els[eid] = el
                self.texts[eid] = _text_box(el, self.boxes)

    def labelled(self, sid: str) -> bool:
        """A text is in the shape `sid`, against it, or placed `near` it."""
        box = self.boxes[sid]
        for tid, tb in self.texts.items():
            at = self.els[tid].get("at") if isinstance(self.els[tid].get("at"), dict) else {}
            if at.get("near") == sid:
                return True
            if tb is not None and _box_box(tb, box) <= NEAR:
                return True
        return False

    def shapes_at(self, p: tuple[float, float], but: str) -> list[str]:
        out = []
        for eid, b in self.boxes.items():
            el = self.els[eid]
            if eid == but or el.get("type") not in CLOSED or eid in self.moving:
                continue
            if el.get("type") == "polygon" and el.get("closed") is False:
                continue
            if _to_outline(p, el, b) <= TOUCH:
                out.append(eid)
        return out

    def alone(self, sid: str) -> bool:
        """The stroke `sid` is far from every other drawing and text, and no text names it."""
        seg = self.segs[sid]
        for tid, tb in self.texts.items():
            at = self.els[tid].get("at") if isinstance(self.els[tid].get("at"), dict) else {}
            if at.get("near") == sid or (tb is not None and _seg_box(seg, tb) <= NEAR):
                return False
        for eid, b in self.boxes.items():
            if eid == sid:
                continue
            other = self.segs.get(eid)
            if other is not None:
                ends = [(other[0], other[1]), (other[2], other[3])]
                mine = [(seg[0], seg[1]), (seg[2], seg[3])]
                if (
                    min(_seg_point(seg, e) for e in ends) <= FAR
                    or min(_seg_point(other, e) for e in mine) <= FAR
                ):
                    return False
                continue
            if _seg_box(seg, b) <= FAR:
                return False
        return True


def _deps(header: dict) -> dict[str, set[str]]:
    return visuel._var_deps(header)


# --- the checks ------------------------------------------------------------------------------


def _new_here(fig: _Fig, sid: str) -> set[str]:
    return {str(e.get("id")) for e, s in fig.els if s == sid}


def _empty_nodes(scene: _Scene, here: set[str]) -> list[tuple[str, str]]:
    """(empty shape, arrow) for each arrow that links two closed shapes, one of them empty;
    only where the shape or the arrow is drawn by this step."""
    out: list[tuple[str, str]] = []
    for aid, seg in scene.segs.items():
        if scene.els[aid].get("type") != "arrow" or aid in scene.moving or scene.els[aid].get("of"):
            continue
        a = scene.shapes_at((seg[0], seg[1]), aid)
        b = scene.shapes_at((seg[2], seg[3]), aid)
        if not a or not b or set(a) == set(b):
            continue
        for node in dict.fromkeys(a + b):
            if (node in here or aid in here) and not scene.labelled(node):
                if node not in [n for n, _ in out]:
                    out.append((node, aid))
    return out


def _orphans(scene: _Scene, here: set[str]) -> list[str]:
    if scene.unknown:
        return []
    out = []
    for sid in scene.segs:
        el = scene.els[sid]
        if sid not in here or sid in scene.moving or el.get("dash") or el.get("on") or el.get("of"):
            continue
        if scene.alone(sid):
            out.append(sid)
    return out


def _repeated(fig: _Fig, here: set[str]) -> list[tuple[str, int]]:
    counts: Counter[str] = Counter()
    shown: dict[str, str] = {}
    new: set[str] = set()
    for el, _ in fig.els:
        if el.get("type") not in TEXTS or el.get("of"):
            continue  # a text laid out by an engine (the branches of a tree) is its own
        key = _key(_text_of(el))
        if len(key) < REPEAT_MIN_CHARS:
            continue
        counts[key] += 1
        shown.setdefault(key, _text_of(el))
        if str(el.get("id")) in here:
            new.add(key)
    return [(shown[k], n) for k, n in counts.items() if n > REPEAT_MAX and k in new]


def _weight(el: dict) -> int:
    """The drawings an element counts for (texts none, an engine is a whole diagram)."""
    kind = el.get("type")
    if kind in TEXTS:
        return 0
    if kind in ENGINES:
        return 2
    if kind == "group":
        return sum(_weight(i) for i in el.get("items") or [] if isinstance(i, dict))
    if kind == "use":
        return 2  # a symbol of the library: a whole drawing
    return 1


def _poor(fig: _Fig, sid: str) -> bool:
    return fig.step == sid and sum(_weight(e) for e, _ in fig.els) < 2


def _mode(header: dict) -> str:
    return str(header.get("mode") or "")


def error(header: Any, previous: list[Any], step: Any) -> str:
    """The problems of the figures touched by `step`, one line each ('' when none): refused
    once (the first answer), then signalled.

    R46 (review V5): this check never fails a step: an exception in the geometry is logged
    and counts as « no problem » (it made the step fail: a 500, a paid retry)."""
    try:
        return _error(header, previous, step)
    except Exception:  # noqa: BLE001 - the check never stops the writing
        log.exception("propres.error failed: the figures of the step are not checked")
        return ""


def _error(header: Any, previous: list[Any], step: Any) -> str:
    head = _dump(header)
    steps = [_dump(s) for s in previous] + [_dump(step)]
    sid = str(steps[-1].get("id") or "")
    deps = _deps(head)
    lines: list[str] = []
    for fig in _figures(steps).values():
        here = _new_here(fig, sid)
        if not here:
            continue
        scene = _Scene(fig, head, deps)
        for node, arrow in _empty_nodes(scene, here):
            lines.append(
                f"figure_empty_node: step `{sid}`, figure `{fig.id}`: the box `{node}` is "
                f"linked by `{arrow}` but nothing is written in it: put its name inside, a text "
                f'in the figure with "at": {{"near": "{node}", "side": "below"}} or '
                f'"at": {{"center": [x, y]}} inside it, in the same beat'
            )
        for orphan in _orphans(scene, here):
            lines.append(
                f"figure_orphan: step `{sid}`, figure `{fig.id}`: `{orphan}` starts and ends "
                "far from every drawing of the figure: make it link two drawings (from the "
                "edge of one to the edge of the other), label it, or leave it out"
            )
        for text, n in _repeated(fig, here):
            lines.append(
                f"figure_repeated: step `{sid}`, figure `{fig.id}`: « {text} » is written {n} "
                f"times: at most {REPEAT_MAX}; write it once and point at it (`point`, "
                "`circle`), or erase the old one before writing it again"
            )
        if _mode(head) == "notion" and _poor(fig, sid):
            lines.append(
                f"figure_poor: step `{sid}`, figure `{fig.id}` has a single drawing: a figure "
                "of a notion shows at least 2 drawings that the voice links (the object and "
                "what acts on it, two states side by side, the parts of a diagram)"
            )
    lines += _axes_short(head, steps)
    return "\n".join(lines)


HELD = ("figure_empty_node", "figure_orphan", "figure_repeated")


def held(header: Any, previous: list[Any], step: Any) -> bool:
    """F1: the beats written so far hold an empty box, a stroke linked to nothing or a label
    written 3 times: not published (the whole step follows, refused once). A figure still
    poor or an axis drawn before do not hold a beat back (the next beats may complete it)."""
    try:
        found = _error(header, previous, step)
    except Exception:  # noqa: BLE001 - the check never stops the writing
        return False
    return any(line.split(":")[0] in HELD for line in found.split("\n") if line)


# --- the time of the animation and its axes --------------------------------------------------


def _time_vars(header: dict) -> dict[str, dict]:
    from app.generation import anime

    names = set(anime.time_vars(header))
    return {
        str(v["name"]): v
        for v in header.get("vars") or []
        if isinstance(v, dict) and v.get("name") in names
    }


def time_reached(header: dict, steps: list[dict], var: str) -> float | None:
    """The highest value the time `var` takes in `steps` (an `animate`, a `set`; a running
    `clock` goes to its bound); None when it is not animated yet."""
    spec = _time_vars(header).get(var)
    if spec is None:
        return None
    top: float | None = None
    for step in steps:
        for act in _acts(step):
            if act.get("var") != var:
                continue
            if act.get("do") in ("animate", "set"):
                v = act.get("to") if act.get("do") == "animate" else act.get("value")
                if isinstance(v, int | float):
                    top = float(v) if top is None else max(top, float(v))
            elif act.get("do") == "clock" and isinstance(act.get("rate"), int | float):
                if act["rate"] > 0:
                    hi = float(spec.get("max", 0) or 0)
                    top = hi if top is None else max(top, hi)
    return top


def nice_ceil(value: float) -> float:
    """Rounded up to two significant digits (3.03 -> 3.1, 56.5 -> 57, 90 -> 90)."""
    if value <= 0:
        return value
    step = 10 ** (math.floor(math.log10(value)) - 1)
    out = math.ceil(value / step - 1e-9) * step
    return float(f"{out:.10g}")


def _time_curves(header: dict, steps: list[dict]) -> list[tuple[dict, str]]:
    """(curve, time variable) for each curve whose domain is traced with a time."""
    deps = _deps(header)
    times = _time_vars(header)
    out = []
    for step in steps:
        for act in _acts(step):
            el = act.get("el")
            if act.get("do") != "draw" or not isinstance(el, dict):
                continue
            for c in [el, *[i for i in el.get("items") or [] if isinstance(i, dict)]]:
                if c.get("type") != "curve" or c.get("fn") is None:
                    continue
                moved: set[str] = set()
                for n in visuel._names(c.get("domain")):
                    moved |= deps.get(n, set())
                for t in times:
                    if t in moved:
                        out.append((c, t))
    return out


def _domain_top(header: dict, curve: dict, var: str, top: float) -> float | None:
    dom = curve.get("domain")
    if not isinstance(dom, list | tuple) or len(dom) != 2:
        return None
    return _num(dom[1], env_of(header, {var: top}))


def _axes_in(step: dict) -> Iterator[dict]:
    for act in _acts(step):
        el = act.get("el")
        if act.get("do") != "draw" or not isinstance(el, dict):
            continue
        for a in [el, *[i for i in el.get("items") or [] if isinstance(i, dict)]]:
            if a.get("type") == "axes":
                yield a


def _needed(header: dict, steps: list[dict], axes: dict) -> tuple[float, str] | None:
    """The upper bound axes need on x: (value, time variable), from the curves traced on them
    with the time (the time reached so far, else its bound when the axes nearly reach it)."""
    aid = str(axes.get("id"))
    xr = axes.get("xr")
    if not isinstance(xr, list | tuple) or len(xr) != 2:
        return None
    best: tuple[float, str] | None = None
    times = _time_vars(header)
    for curve, var in _time_curves(header, steps):
        if curve.get("on") != aid:
            continue
        top = time_reached(header, steps, var)
        if top is None:
            hi = float(times[var].get("max", 0) or 0)
            dom = _domain_top(header, curve, var, hi)
            if dom is None or not (NEAR_MISS * dom <= float(xr[1]) < dom):
                continue
        else:
            dom = _domain_top(header, curve, var, top)
            if dom is None:
                continue
        if best is None or dom > best[0]:
            best = (dom, var)
    return best


def _axes_short(header: dict, steps: list[dict]) -> list[str]:
    """Axes drawn before this step that a curve traced with the time overruns now."""
    sid = str(steps[-1].get("id") or "")
    out = []
    for earlier in steps[:-1]:
        for axes in _axes_in(earlier):
            need = _needed(header, steps, axes)
            if need is None or float(axes["xr"][1]) >= need[0] - 1e-9:
                continue
            if need == _needed(header, steps[:-1], axes):
                continue  # already so before this step: told then
            xr = [axes["xr"][0], nice_ceil(need[0])]
            out.append(
                f"axis_short: step `{sid}`: the axes `{axes.get('id')}` stop at "
                f"{float(axes['xr'][1]):g} but `{need[1]}` runs to {need[0]:g}: erase "
                f'`{axes.get("id")}` and its curve and draw them again with "xr": {xr}, '
                "or animate the time no further than the axes"
            )
    return out


# --- repairs of the raw step (before it is read) ---------------------------------------------


def _family(el: dict) -> str:
    kind = str(el.get("type") or "")
    if kind in ROUND:
        return "round"
    if kind == "use":
        return f"sym:{str(el.get('symbol') or '').removeprefix('lib:')}"
    if kind == "group" and el.get("sym"):
        return f"sym:{el['sym']}"
    return kind


def _same_name(a: str, b: str) -> bool:
    from app.generation import anime

    return a == b or anime._same_name(a, b)


def _takes_up(new: dict, old: dict) -> bool:
    if _family(new) != _family(old) or old.get("type") in TEXTS | {"axes", "curve"}:
        return False
    if _same_name(str(new.get("id") or ""), str(old.get("id") or "")):
        return True
    role = new.get("role")
    return bool(role) and role == old.get("role")


def _referenced(raw: dict, eid: str) -> bool:
    """`eid` is named by an action of the raw step (a gesture, an erase, a label near it)."""
    for act in _acts(raw):
        if act.get("do") == "draw":
            el = act.get("el") if isinstance(act.get("el"), dict) else {}
            at = el.get("at") if isinstance(el.get("at"), dict) else {}
            if at.get("near") == eid or el.get("on") == eid:
                return True
            continue
        if act.get("id") == eid or eid in (act.get("ids") or []):
            return True
    return False


def _hide_doubles(raw: dict, header: dict, previous: list[dict]) -> list[tuple[str, str, str]]:
    sid = str(raw.get("id") or "")
    figs = _figures(previous)
    deps = _deps(header)
    fixes = []
    for beat in _beats(raw):
        acts = beat.get("do")
        if not isinstance(acts, list):
            continue
        k = 0
        while k < len(acts):
            act = acts[k]
            el = act.get("el") if isinstance(act, dict) else None
            fig = figs.get(str(el.get("in"))) if isinstance(el, dict) else None
            if act.get("do") != "draw" or fig is None:
                k += 1
                continue
            names: set[str] = set()
            for n in visuel.bound_names(el):
                names |= deps.get(n, set())
            olds = []
            if names:
                for old, _ in fig.els:
                    still = not any(deps.get(n) for n in visuel.bound_names(old))
                    oid = str(old.get("id") or "")
                    if still and _takes_up(el, old) and not _referenced(raw, oid):
                        olds.append(oid)
            if olds:
                acts.insert(k, {"do": "erase", "ids": olds})
                fig.els = [(e, s) for e, s in fig.els if str(e.get("id")) not in olds]
                fixes += [
                    (
                        sid,
                        o,
                        f"still drawing {o!r} taken up by the moving {el.get('id')!r}: "
                        "erased before it is drawn",
                    )
                    for o in olds
                ]
                k += 1
            k += 1
    return fixes


def _widen_axes(raw: dict, header: dict, previous: list[dict]) -> list[tuple[str, str, str]]:
    sid = str(raw.get("id") or "")
    steps = [*previous, raw]
    fixes = []
    for axes in _axes_in(raw):
        need = _needed(header, steps, axes)
        xr = axes.get("xr")
        if need is None or not isinstance(xr[1], int | float) or xr[1] >= need[0] - 1e-9:
            continue
        top = nice_ceil(need[0])
        fixes.append(
            (
                sid,
                str(axes.get("id")),
                f"axes xr [{xr[0]:g}, {xr[1]:g}] widened to "
                f"[{xr[0]:g}, {top:g}]: `{need[1]}` runs to {need[0]:g}",
            )
        )
        axes["xr"] = [xr[0], top]
    return fixes


def fix_raw(raw: Any, header: Any, previous: list[Any]) -> list[tuple[str, str, str]]:
    """Repair a raw step in place before it is read (still drawing taken up by a moving one,
    axes too short for the time); the fixes made."""
    if not isinstance(raw, dict):
        return []
    head = _dump(header)
    if not head.get("vars"):
        return []
    before = [_dump(s) for s in previous]
    try:
        return _hide_doubles(raw, head, before) + _widen_axes(raw, head, before)
    except Exception:  # noqa: BLE001 - a repair never stops a step (its check will speak)
        return []
