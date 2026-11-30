"""Ink of a drawing on the board: stroked segments and filled polygons, and their collisions.

Overlaps are checked on ink, not on bounding boxes: a text near a slanted line does not
collide with the line's box, only with the line itself. Circles, ellipses and curves are
approximated by polylines (fine enough for the 1600 x 900 board).
"""

import math
import re
from collections.abc import Callable
from dataclasses import dataclass, field

from .expr import ExprError, format_value
from .layout import Rect
from .metrics import SIZES_PX, line_height, measure_text, plain_width

Pt = tuple[float, float]
# x1, y1, x2, y2, half stroke width
Seg = tuple[float, float, float, float, float]

CIRCLE_SIDES = 32
CURVE_SAMPLES = 64
BEZIER_SAMPLES = 8
LABEL_PX = SIZES_PX["s"]  # axes labels and tick labels
TICK = 6  # tick mark half length
LABEL_GAP = 8  # between an axis and its labels


@dataclass
class Ink:
    segs: list[Seg] = field(default_factory=list)
    fills: list[list[Pt]] = field(default_factory=list)
    _bbox: Rect | None = None
    _seg_boxes: list[Rect] | None = None
    _fill_boxes: list[Rect] | None = None

    @property
    def bbox(self) -> Rect | None:
        if self._bbox is None:
            xs, ys = [], []
            for x1, y1, x2, y2, r in self.segs:
                xs += [x1 - r, x1 + r, x2 - r, x2 + r]
                ys += [y1 - r, y1 + r, y2 - r, y2 + r]
            for poly in self.fills:
                xs += [p[0] for p in poly]
                ys += [p[1] for p in poly]
            if xs:
                self._bbox = Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))
        return self._bbox

    def seg_boxes(self) -> list[Rect]:
        if self._seg_boxes is None:
            self._seg_boxes = [_seg_box(s) for s in self.segs]
        return self._seg_boxes

    def fill_boxes(self) -> list[Rect]:
        if self._fill_boxes is None:
            self._fill_boxes = [_poly_box(p) for p in self.fills]
        return self._fill_boxes

    def extend(self, other: "Ink") -> None:
        self.segs += other.segs
        self.fills += other.fills
        self._bbox = self._seg_boxes = self._fill_boxes = None

    def moved(self, dx: float, dy: float) -> "Ink":
        return Ink(
            [(a + dx, b + dy, c + dx, d + dy, r) for a, b, c, d, r in self.segs],
            [[(x + dx, y + dy) for x, y in poly] for poly in self.fills],
        )


def rect_poly(r: Rect) -> list[Pt]:
    return [(r.x, r.y), (r.right, r.y), (r.right, r.bottom), (r.x, r.bottom)]


def box_ink(r: Rect) -> Ink:
    return Ink([], [rect_poly(r)])


def polyline(points: list[Pt], half: float, closed: bool = False) -> list[Seg]:
    pts = points + [points[0]] if closed and len(points) > 2 else points
    return [(a[0], a[1], b[0], b[1], half) for a, b in zip(pts, pts[1:], strict=False)]


# --- Collisions --------------------------------------------------------------------------------


def _seg_dist(a: Seg, b: Seg) -> float:
    """Distance between two segments (0 when they cross)."""
    p1, p2, q1, q2 = (a[0], a[1]), (a[2], a[3]), (b[0], b[1]), (b[2], b[3])
    if _cross(p1, p2, q1, q2):
        return 0.0
    return min(_pt_seg(p1, q1, q2), _pt_seg(p2, q1, q2), _pt_seg(q1, p1, p2), _pt_seg(q2, p1, p2))


def _orient(a: Pt, b: Pt, c: Pt) -> float:
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def _cross(p1: Pt, p2: Pt, q1: Pt, q2: Pt) -> bool:
    d1, d2 = _orient(q1, q2, p1), _orient(q1, q2, p2)
    d3, d4 = _orient(p1, p2, q1), _orient(p1, p2, q2)
    return d1 * d2 < 0 and d3 * d4 < 0


def _pt_seg(p: Pt, a: Pt, b: Pt) -> float:
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = dx * dx + dy * dy
    t = 0.0 if n == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / n))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)


def _inside(p: Pt, poly: list[Pt]) -> bool:
    x, y, inside = p[0], p[1], False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi) + xi:
            inside = not inside
        j = i
    return inside


def _seg_box(s: Seg) -> Rect:
    x1, x2 = sorted((s[0], s[2]))
    y1, y2 = sorted((s[1], s[3]))
    return Rect(x1 - s[4], y1 - s[4], x2 - x1 + 2 * s[4], y2 - y1 + 2 * s[4])


def _poly_box(poly: list[Pt]) -> Rect:
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    return Rect(min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys))


def _edges(poly: list[Pt]) -> list[Seg]:
    return polyline(poly, 0.0, closed=True)


def _seg_poly(s: Seg, poly: list[Pt]) -> bool:
    if len(poly) < 3:
        return any(_seg_dist(s, e) < s[4] for e in polyline(poly, 0.0))
    if _inside((s[0], s[1]), poly) or _inside((s[2], s[3]), poly):
        return True
    return any(_seg_dist(s, e) < s[4] or _seg_dist(s, e) == 0 for e in _edges(poly))


def _poly_poly(a: list[Pt], b: list[Pt]) -> bool:
    if len(a) >= 3 and any(_inside(p, a) for p in b):
        return True
    if len(b) >= 3 and any(_inside(p, b) for p in a):
        return True
    return any(_seg_dist(e, f) == 0 for e in _edges(a) for f in _edges(b))


def intersects(a: Ink, b: Ink) -> bool:
    """True when the inks touch (strokes count with their width). Do not mutate inks after."""
    ba, bb = a.bbox, b.bbox
    if ba is None or bb is None or not ba.intersects(bb):
        return False
    b_segs = list(zip(b.segs, b.seg_boxes(), strict=True))
    b_fills = list(zip(b.fills, b.fill_boxes(), strict=True))
    for s, sb in zip(a.segs, a.seg_boxes(), strict=True):
        if not sb.intersects(bb):
            continue
        for t, tb in b_segs:
            if sb.intersects(tb) and _seg_dist(s, t) < s[4] + t[4]:
                return True
        for poly, pb in b_fills:
            if sb.intersects(pb) and _seg_poly(s, poly):
                return True
    for poly, pb in zip(a.fills, a.fill_boxes(), strict=True):
        if not pb.intersects(bb):
            continue
        for t, tb in b_segs:
            if pb.intersects(tb) and _seg_poly(t, poly):
                return True
        for other, ob in b_fills:
            if pb.intersects(ob) and _poly_poly(poly, other):
                return True
    return False


# --- Drawings -> ink ---------------------------------------------------------------------------

Value = Callable[[object], float]  # evaluates a Num (number or expression) in the current env


def nice_ticks(lo: float, hi: float, target: int = 5) -> list[float]:
    """Tick values of an axis: steps of 1, 2 or 5 times a power of ten (shared with S04)."""
    raw = (hi - lo) / target
    mag = 10 ** math.floor(math.log10(raw))
    step = next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)
    first = math.ceil(lo / step - 1e-9) * step
    ticks, v = [], first
    while v <= hi + 1e-9 * step:
        ticks.append(round(v, 10))
        v += step
    return ticks


class AxesMap:
    """Maps data coordinates of an axes to board coordinates."""

    def __init__(self, ax):
        self.ax = ax

    def __call__(self, u: float, v: float) -> Pt:
        a = self.ax
        x = a.x + (u - a.xr[0]) / (a.xr[1] - a.xr[0]) * a.w
        y = a.y + a.h - (v - a.yr[0]) / (a.yr[1] - a.yr[0]) * a.h
        return x, y

    def contains(self, u: float, v: float) -> bool:
        a = self.ax
        return a.xr[0] <= u <= a.xr[1] and a.yr[0] <= v <= a.yr[1]


def _label_box(text: str, x: float, y: float, align: str) -> list[Pt]:
    """Box of an axes label: (x, y) is its anchor (align: 'center', 'right' or 'left').

    Inline $...$ formulas are rendered as in a text line (the player's axes labels too)."""
    if "$" in text:
        tb = measure_text(text, LABEL_PX)
        w, h = tb.w, max(tb.h, line_height(LABEL_PX))
    else:
        w, h = plain_width(text, LABEL_PX), line_height(LABEL_PX)
    left = {"center": x - w / 2, "right": x - w, "left": x}[align]
    return rect_poly(Rect(left, y - h / 2, w, h))


def _head(x1: float, y1: float, x2: float, y2: float, width: float) -> list[Seg]:
    """Arrow head at (x2, y2)."""
    ang = math.atan2(y2 - y1, x2 - x1)
    size = 12 + 2 * width
    out = []
    for da in (math.radians(155), math.radians(-155)):
        out.append(
            (x2, y2, x2 + size * math.cos(ang + da), y2 + size * math.sin(ang + da), width / 2)
        )
    return out


def axes_ink(ax, lang: str = "fr") -> Ink:
    half = ax.width / 2
    x0, y0, x1, y1 = ax.x, ax.y + ax.h, ax.x + ax.w, ax.y
    ink = Ink([(x0, y0, x1, y0, half), (x0, y0, x0, y1, half)])
    ink.segs += _head(x0, y0, x1 + 0.0, y0, ax.width) + _head(x0, y0, x0, y1, ax.width)
    lh = line_height(LABEL_PX)
    if ax.grid:
        ink.fills.append(rect_poly(Rect(ax.x, ax.y, ax.w, ax.h)))
    if ax.ticks:
        m = AxesMap(ax)
        for u in nice_ticks(*ax.xr):
            x, _ = m(u, ax.yr[0])
            ink.segs.append((x, y0 - TICK, x, y0 + TICK, half))
            ink.fills.append(
                _label_box(format_value(u, None, lang), x, y0 + LABEL_GAP + lh / 2, "center")
            )
        for v in nice_ticks(*ax.yr):
            _, y = m(ax.xr[0], v)
            ink.segs.append((x0 - TICK, y, x0 + TICK, y, half))
            ink.fills.append(
                _label_box(format_value(v, None, lang), x0 - LABEL_GAP - TICK, y, "right")
            )
    below = y0 + LABEL_GAP + (lh if ax.ticks else 0) + lh / 2
    if ax.xlabel:
        ink.fills.append(_label_box(ax.xlabel, x1, below, "right"))
    if ax.ylabel:
        ink.fills.append(_label_box(ax.ylabel, x0 + LABEL_GAP, y1 - LABEL_GAP - lh / 2, "left"))
    return ink


def _ellipse_points(cx: float, cy: float, rx: float, ry: float) -> list[Pt]:
    return [
        (
            cx + rx * math.cos(2 * math.pi * i / CIRCLE_SIDES),
            cy + ry * math.sin(2 * math.pi * i / CIRCLE_SIDES),
        )
        for i in range(CIRCLE_SIDES)
    ]


def _brace_points(x1: float, y1: float, x2: float, y2: float) -> list[Pt]:
    length = math.hypot(x2 - x1, y2 - y1) or 1.0
    bulge = min(18.0, 4 + length / 8)
    nx, ny = (y2 - y1) / length, -(x2 - x1) / length  # left of the direction (y down)
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    q1 = (x1 + (mx - x1) * 0.1 + nx * bulge / 2, y1 + (my - y1) * 0.1 + ny * bulge / 2)
    q2 = (x2 + (mx - x2) * 0.1 + nx * bulge / 2, y2 + (my - y2) * 0.1 + ny * bulge / 2)
    return [(x1, y1), q1, (mx + nx * bulge, my + ny * bulge), q2, (x2, y2)]


ROUGH = 2.0  # margin added to every stroke for the hand-drawn wobble of the player (rough.ts)


def drawing_ink(el, val: Value, axes: Callable[[str], AxesMap], lang: str = "fr") -> Ink:
    """Ink of a drawing in board coordinates, hand-drawn margin included."""
    ink = _drawing_ink(el, val, axes, lang)
    if el.type not in ("group", "point"):
        ink.segs = [(a, b, c, d, h + ROUGH) for a, b, c, d, h in ink.segs]
    return ink


# --- Geometry shared with web/src/lib/board/shapes.ts ---------------------------------------


def side_normal(x1: float, y1: float, x2: float, y2: float) -> Pt:
    """Unit normal to the left of the direction (x1, y1) -> (x2, y2) on screen."""
    n = math.hypot(x2 - x1, y2 - y1) or 1.0
    return (y2 - y1) / n, -(x2 - x1) / n


def dimension_lines(x1, y1, x2, y2, offset) -> list[tuple[Pt, Pt]]:
    """Main line (first) and extension lines of a dimension."""
    nx, ny = side_normal(x1, y1, x2, y2)
    a, b = (x1 + nx * offset, y1 + ny * offset), (x2 + nx * offset, y2 + ny * offset)
    out = [(a, b)]
    if abs(offset) >= 12:
        sg = 1 if offset > 0 else -1
        for px, py in ((x1, y1), (x2, y2)):
            out.append(
                (
                    (px + nx * sg * 6, py + ny * sg * 6),
                    (px + nx * (offset + sg * 8), py + ny * (offset + sg * 8)),
                )
            )
    return out


def wave_rows(x, y, w, rows, amp, length, gap) -> list[list[Pt]]:
    step = length / 8
    n = max(2, math.ceil(w / step))
    out = []
    for r in range(rows):
        yr = y + r * gap
        out.append(
            [
                (x + w * i / n, yr + amp * math.sin(2 * math.pi * (w * i / n) / length + r * 1.3))
                for i in range(n + 1)
            ]
        )
    return out


def arc_points(cx, cy, r, start, end) -> list[Pt]:
    n = max(8, math.ceil(abs(end - start) / 6))
    return [
        (
            cx + r * math.cos(math.radians(start + (end - start) * i / n)),
            cy + r * math.sin(math.radians(start + (end - start) * i / n)),
        )
        for i in range(n + 1)
    ]


def solid_head(x1: float, y1: float, x2: float, y2: float, width: float) -> list[Pt]:
    """Filled triangle head of a force arrow, tip at (x2, y2)."""
    ang = math.atan2(y2 - y1, x2 - x1)
    size = 12 + 2 * width
    return [(x2, y2)] + [
        (x2 + size * math.cos(ang + da), y2 + size * math.sin(ang + da))
        for da in (math.radians(155), math.radians(-155))
    ]


def _drawing_ink(el, val: Value, axes: Callable[[str], AxesMap], lang: str = "fr") -> Ink:
    t = el.type
    if t == "group":
        return _group_ink(el, val, axes, lang)
    half = getattr(el, "width", 3) / 2
    on = getattr(el, "on", None)
    to_board = axes(on) if on else (lambda u, v: (u, v))

    if t in ("line", "arrow"):
        (x1, y1), (x2, y2) = to_board(val(el.x1), val(el.y1)), to_board(val(el.x2), val(el.y2))
        ink = Ink([(x1, y1, x2, y2, half)])
        if t == "arrow" and el.style == "force":
            ink.fills.append(solid_head(x1, y1, x2, y2, el.width))
            if el.head == "both":
                ink.fills.append(solid_head(x2, y2, x1, y1, el.width))
        elif t == "arrow":
            ink.segs += _head(x1, y1, x2, y2, el.width)
            if el.head == "both":
                ink.segs += _head(x2, y2, x1, y1, el.width)
        return ink
    if t == "dimension":
        lines = dimension_lines(val(el.x1), val(el.y1), val(el.x2), val(el.y2), el.offset)
        ink = Ink([(a[0], a[1], b[0], b[1], half) for a, b in lines])
        (ax, ay), (bx, by) = lines[0]
        ink.segs += _head(ax, ay, bx, by, el.width) + _head(bx, by, ax, ay, el.width)
        return ink
    if t == "guide":
        return Ink([(val(el.x1), val(el.y1), val(el.x2), val(el.y2), half)])
    if t == "waves":
        ink = Ink()
        for row in wave_rows(val(el.x), val(el.y), el.w, el.rows, el.amp, el.length, el.gap):
            ink.segs += polyline(row, half)
        return ink
    if t == "arc":
        pts = arc_points(val(el.cx), val(el.cy), el.r, el.start, el.end)
        ink = Ink(polyline(pts, half))
        if el.head in ("end", "both"):
            ink.segs += _head(*pts[-2], *pts[-1], el.width)
        if el.head == "both":
            ink.segs += _head(*pts[1], *pts[0], el.width)
        return ink
    if t == "brace":
        pts = _brace_points(val(el.x1), val(el.y1), val(el.x2), val(el.y2))
        return Ink(polyline(pts, half))
    if t == "rect":
        x, y, w, h = val(el.x), val(el.y), val(el.w), val(el.h)
        return _outline(rect_poly(Rect(x, y, w, h)), half, el.fill)
    if t == "circle":
        r = val(el.r)
        return _outline(_ellipse_points(val(el.cx), val(el.cy), r, r), half, el.fill)
    if t == "ellipse":
        return _outline(
            _ellipse_points(val(el.cx), val(el.cy), val(el.rx), val(el.ry)), half, el.fill
        )
    if t == "polygon":
        pts = [to_board(val(x), val(y)) for x, y in el.points]
        if el.closed:
            return _outline(pts, half, el.fill)
        return Ink(polyline(pts, half))
    if t == "point":
        x, y = to_board(val(el.x), val(el.y))
        return Ink([], [_ellipse_points(x, y, el.r, el.r)[::2]])
    if t == "axes":
        return axes_ink(el, lang)
    if t == "curve":
        return _curve_ink(el, val, axes(el.on), half)
    if t == "path":
        return _path_ink(el.d, half, el.fill)
    raise ValueError(f"no ink for {t!r}")


def _outline(pts: list[Pt], half: float, fill) -> Ink:
    ink = Ink(polyline(pts, half, closed=True))
    if fill:
        ink.fills.append(pts)
    return ink


def _curve_ink(el, val: Value, m: AxesMap, half: float) -> Ink:
    try:
        a, b = val(el.domain[0]), val(el.domain[1])
    except ExprError:
        return Ink()
    if b <= a:
        return Ink()
    ink, run = Ink(), []
    for i in range(CURVE_SAMPLES + 1):
        u = a + (b - a) * i / CURVE_SAMPLES
        try:
            if el.fn is not None:
                du, dv = u, val((el.fn, {el.var: u}))
            else:
                du, dv = val((el.px, {el.var: u})), val((el.py, {el.var: u}))
        except ExprError:
            du = None
        if du is None or not m.contains(du, dv):
            ink.segs += polyline(run, half)
            run = []
            continue
        run.append(m(du, dv))
    ink.segs += polyline(run, half)
    if len(ink.segs) == 0 and run:
        ink.fills.append(_ellipse_points(run[0][0], run[0][1], half, half)[::4])
    return ink


def _group_ink(el, val: Value, axes, lang: str) -> Ink:
    dx, dy, rot, sc = val(el.dx), val(el.dy), math.radians(val(el.rotate)), val(el.scale)
    cos, sin, ox, oy = math.cos(rot), math.sin(rot), el.ox, el.oy

    def tr(p: Pt) -> Pt:
        x, y = (p[0] - ox) * sc, (p[1] - oy) * sc
        return ox + x * cos - y * sin + dx, oy + x * sin + y * cos + dy

    ink = Ink()
    for child in el.items:
        c = drawing_ink(child, val, axes, lang)
        for x1, y1, x2, y2, r in c.segs:
            a, b = tr((x1, y1)), tr((x2, y2))
            ink.segs.append((a[0], a[1], b[0], b[1], r * abs(sc)))
        ink.fills += [[tr(p) for p in poly] for poly in c.fills]
    return ink


# --- SVG path data -------------------------------------------------------------------------------

_PATH_TOKEN = r"[MLHVCSQTAZmlhvcsqtaz]|-?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


def _bezier(pts: list[Pt]) -> list[Pt]:
    out = []
    for i in range(1, BEZIER_SAMPLES + 1):
        t = i / BEZIER_SAMPLES
        cur = list(pts)
        while len(cur) > 1:
            cur = [
                ((1 - t) * a[0] + t * b[0], (1 - t) * a[1] + t * b[1])
                for a, b in zip(cur, cur[1:], strict=False)
            ]
        out.append(cur[0])
    return out


def _arc(
    p0: Pt, rx: float, ry: float, phi_deg: float, large: float, sweep: float, p1: Pt
) -> list[Pt]:
    """SVG elliptical arc, endpoint parametrization -> sampled points (SVG spec, F.6.5)."""
    if rx == 0 or ry == 0 or p0 == p1:
        return [p1]
    rx, ry, phi = abs(rx), abs(ry), math.radians(phi_deg)
    c, s = math.cos(phi), math.sin(phi)
    hx, hy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1p, y1p = c * hx + s * hy, -s * hx + c * hy
    lam = (x1p / rx) ** 2 + (y1p / ry) ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx * rx * ry * ry - rx * rx * y1p * y1p - ry * ry * x1p * x1p
    den = rx * rx * y1p * y1p + ry * ry * x1p * x1p
    k = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        k = -k
    cxp, cyp = k * rx * y1p / ry, -k * ry * x1p / rx
    cx = c * cxp - s * cyp + (p0[0] + p1[0]) / 2
    cy = s * cxp + c * cyp + (p0[1] + p1[1]) / 2

    def angle(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = angle(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = angle((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dt > 0:
        dt -= 2 * math.pi
    elif sweep and dt < 0:
        dt += 2 * math.pi
    n = max(4, int(abs(dt) / (math.pi / 12)))
    out = []
    for i in range(1, n + 1):
        a = t1 + dt * i / n
        out.append(
            (
                cx + rx * math.cos(a) * c - ry * math.sin(a) * s,
                cy + rx * math.cos(a) * s + ry * math.sin(a) * c,
            )
        )
    return out


def path_points(d: str) -> list[list[Pt]]:
    """Subpaths of SVG path data as sampled polylines (closed subpaths repeat their start)."""
    tokens = re.findall(_PATH_TOKEN, d)
    subpaths: list[list[Pt]] = []
    cur: Pt = (0.0, 0.0)
    start: Pt = cur
    last_ctrl: Pt | None = None
    cmd = None
    i = 0
    while i < len(tokens):
        if tokens[i].isalpha():
            cmd = tokens[i]
            i += 1
            if cmd in "Zz":
                if subpaths:
                    subpaths[-1].append(start)
                cur, last_ctrl = start, None
                continue
        if cmd is None:
            raise ValueError("path data must start with a command")
        n = _ARGS[cmd.upper()]
        args = [float(t) for t in tokens[i : i + n]]
        if len(args) < n or any(isinstance(t, str) and t.isalpha() for t in tokens[i : i + n]):
            raise ValueError(f"path command {cmd!r} needs {n} numbers")
        i += n
        rel = cmd.islower()
        up = cmd.upper()
        ox, oy = cur if rel else (0.0, 0.0)

        def p(k: int, _ox=ox, _oy=oy, _args=args) -> Pt:
            return (_args[k] + _ox, _args[k + 1] + _oy)

        if up == "M":
            cur = start = p(0)
            subpaths.append([cur])
            cmd = "l" if rel else "L"
            last_ctrl = None
            continue
        if not subpaths:
            subpaths.append([cur])
        line = subpaths[-1]
        if up == "L" or up == "T":
            nxt = p(0)
            line.append(nxt)
            last_ctrl = None
        elif up == "H":
            nxt = (args[0] + (cur[0] if rel else 0), cur[1])
            line.append(nxt)
        elif up == "V":
            nxt = (cur[0], args[0] + (cur[1] if rel else 0))
            line.append(nxt)
        elif up == "C":
            c1, c2, nxt = p(0), p(2), p(4)
            line += _bezier([cur, c1, c2, nxt])
            last_ctrl = c2
        elif up == "S":
            c1 = (2 * cur[0] - last_ctrl[0], 2 * cur[1] - last_ctrl[1]) if last_ctrl else cur
            c2, nxt = p(0), p(2)
            line += _bezier([cur, c1, c2, nxt])
            last_ctrl = c2
        elif up == "Q":
            c1, nxt = p(0), p(2)
            line += _bezier([cur, c1, nxt])
            last_ctrl = None
        else:  # A
            nxt = (args[5] + ox, args[6] + oy)
            line += _arc(cur, args[0], args[1], args[2], args[3], args[4], nxt)
            last_ctrl = None
        cur = nxt
    return subpaths


def _path_ink(d: str, half: float, fill) -> Ink:
    ink = Ink()
    for sub in path_points(d):
        ink.segs += polyline(sub, half)
        if fill and len(sub) >= 3:
            ink.fills.append(sub)
    return ink
