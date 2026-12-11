"""Board geometry shared by the schema, the validator (validate.py) and the player (S04).

Virtual board: 1600 x 900 virtual pixels, origin top-left, y pointing down.
"""

import re
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass

BOARD_W = 1600
BOARD_H = 900
MARGIN = 24


@dataclass(frozen=True)
class Rect:
    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    def intersects(self, other: "Rect") -> bool:
        """True when the interiors overlap (touching edges do not count)."""
        return (
            self.x < other.right
            and other.x < self.right
            and self.y < other.bottom
            and other.y < self.bottom
        )

    def contains_point(self, x: float, y: float) -> bool:
        return self.x < x < self.right and self.y < y < self.bottom

    def inside_board(self) -> bool:
        return self.x >= 0 and self.y >= 0 and self.right <= BOARD_W and self.bottom <= BOARD_H


BOARD = Rect(0, 0, BOARD_W, BOARD_H)

# Live subtitle pill: bottom 8 % of the board, on every board.
SUBTITLE_BAND = Rect(0, 828, BOARD_W, 72)
# Stack of previous boards (thumbnails): top-left corner, on every board except the first.
THUMBNAIL_CORNER = Rect(0, 0, 320, 180)
# Folded sticky notes (small tilted sheet with its title): top-right corner, on every board.
# 224 x 112 holds a 176 x 80 folded sheet tilted by 3 degrees, with room for a small stack.
NOTE_CORNER = Rect(1376, 0, 224, 112)

# Bottom of the drawable body (subtitle band top minus margin).
BODY_BOTTOM = SUBTITLE_BAND.y - MARGIN  # 804
_TOP = 128  # body top under the title band
_TOP_LATER = THUMBNAIL_CORNER.bottom + 16  # 196: left-side zones start under the thumbnails

# Default zones of the first board (id -> rect). Zones are alternatives and may overlap
# each other; what must not overlap is their content (checked by validate.py).
DEFAULT_ZONES_FIRST: dict[str, Rect] = {
    "title": Rect(MARGIN, MARGIN + 6, NOTE_CORNER.x - 2 * MARGIN, 84),  # 24..1352, y 30..114
    "left": Rect(MARGIN, _TOP, 752, BODY_BOTTOM - _TOP),
    "right": Rect(824, _TOP, 752, BODY_BOTTOM - _TOP),
    "aside": Rect(MARGIN, _TOP, 480, BODY_BOTTOM - _TOP),
    "scene": Rect(552, _TOP, 1024, BODY_BOTTOM - _TOP),
    "full": Rect(MARGIN, _TOP, 1552, BODY_BOTTOM - _TOP),
}

# Default zones of every later board: same, moved away from the thumbnail corner.
DEFAULT_ZONES_LATER: dict[str, Rect] = {
    **DEFAULT_ZONES_FIRST,
    "title": Rect(THUMBNAIL_CORNER.right + MARGIN, MARGIN + 6, 1008, 84),  # 344..1352
    "left": Rect(MARGIN, _TOP_LATER, 752, BODY_BOTTOM - _TOP_LATER),
    "aside": Rect(MARGIN, _TOP_LATER, 480, BODY_BOTTOM - _TOP_LATER),
    "full": Rect(MARGIN, _TOP_LATER, 1552, BODY_BOTTOM - _TOP_LATER),
}

# Local drawing box of a sticky note sketch (note-local coordinates). The unfolded note is
# drawn over the board on demand and is not part of the overlap checks.
NOTE_SKETCH_W = 280
NOTE_SKETCH_H = 180


def reserved_areas(board_index: int) -> list[tuple[str, Rect]]:
    """Areas where nothing may be drawn on the board at this index (0 = first board)."""
    areas = [("subtitle band", SUBTITLE_BAND), ("note corner", NOTE_CORNER)]
    if board_index > 0:
        areas.append(("thumbnail corner", THUMBNAIL_CORNER))
    return areas


def default_zones(board_index: int) -> dict[str, Rect]:
    return dict(DEFAULT_ZONES_FIRST if board_index == 0 else DEFAULT_ZONES_LATER)


# --- Placement of texts (rangement) ------------------------------------------------------------
# Shared with the player (S04). A text placed in a zone goes under the lowest element of that
# zone still visible on the board (or at the zone top), ZONE_GAP below it, aligned left.
# A text placed near an element is centred on its side (above, below) or vertically centred
# (left, right), `gap` away from the element's ink box; it follows the element if it moves.

ZONE_GAP = 16  # between two stacked elements of a zone
TEXT_PAD = 4  # around the ink of a text, a formula or a list
ANCHOR_MAX_W = 480  # wrapping width of a text placed near an element
# Texts of the `title` zone are written tilted (rotated about the center of their box, then
# slanted): the validator checks the rotated box. The title zone leaves room for it.
TITLE_TILT = -0.8  # degrees (negative: the right end goes up)
TITLE_SLANT = -6  # degrees of skewX
ASK_PAD = 16  # inside the "À toi" box of a question
ASK_LABEL = "À toi"
LIST_ITEM_GAP = 0.25  # between list items, in em
CHIP_PAD = 24  # inside a choice chip (left + right)
CHIP_GAP = 12  # between two choice chips


def content_size(el, max_w: float, live, sizes: dict | None = None) -> tuple[float, float]:
    """(w, h) of a text-like element with its padding; `live` fills {{expr}} placeholders;
    `sizes`: px of each text size (default SIZES_PX; S08n: CAHIER_SIZES_PX for the blocks)."""
    from .metrics import SIZES_PX as _PX
    from .metrics import line_height, measure_text, plain_width, tex_box

    SIZES_PX = sizes or _PX  # noqa: N806
    inner = max_w - 2 * TEXT_PAD
    kind = getattr(el, "type", "ask")
    if kind == "text":
        box = measure_text(live(el.text), SIZES_PX[el.size], inner, getattr(el, "bold", False))
        w, h = box.w, box.h
    elif kind == "math":
        w, h = tex_box(live(el.tex), SIZES_PX[el.size], True)
    elif kind == "list":
        px = SIZES_PX[el.size]
        mark = f"{el.start + len(el.items) - 1}. " if el.ordered else "• "
        indent = plain_width(mark, px)
        boxes = [
            measure_text(live(item), px, inner - indent, getattr(el, "bold", False))
            for item in el.items
        ]
        w = indent + max(b.w for b in boxes)
        h = sum(b.h for b in boxes) + LIST_ITEM_GAP * px * (len(boxes) - 1)
    else:  # a question's box: label, the question, its choices
        px = SIZES_PX["m"]
        width = inner - 2 * ASK_PAD
        ask = measure_text(live(el.ask), px, width)
        # Choices are chips "A. ...", side by side, wrapped into rows.
        rows, row_w, widest = 0, 0.0, ask.w
        for i, choice in enumerate(el.choices or []):
            text = f"{chr(65 + i)}. {live(choice)}"
            box = measure_text(text, px, width - CHIP_PAD)
            chip = box.w + CHIP_PAD
            extra_lines = box.lines - 1
            if extra_lines:  # a long choice takes a full row of its own
                rows, row_w = rows + box.lines, width
            elif rows == 0 or row_w + CHIP_GAP + chip > width:
                rows, row_w = rows + 1, chip
            else:
                row_w += CHIP_GAP + chip
            widest = max(widest, row_w)
        label = SIZES_PX["s"]
        w = max(plain_width(ASK_LABEL, label), widest) + 2 * ASK_PAD
        h = line_height(label) + ask.h + rows * (line_height(px) + CHIP_GAP) + 2 * ASK_PAD
    return w + 2 * TEXT_PAD, h + 2 * TEXT_PAD


def place_in_zone(zone: Rect, below: float | None, size: tuple[float, float]) -> Rect:
    """Box of a text stacked in a zone; `below`: bottom of the lowest visible item there."""
    y = zone.y if below is None else below + ZONE_GAP
    return Rect(zone.x, y, size[0], size[1])


def place_near(anchor: Rect, side: str, gap: float, size: tuple[float, float]) -> Rect:
    w, h = size
    cx, cy = anchor.x + anchor.w / 2, anchor.y + anchor.h / 2
    if side == "below":
        return Rect(cx - w / 2, anchor.bottom + gap, w, h)
    if side == "above":
        return Rect(cx - w / 2, anchor.y - gap - h, w, h)
    if side == "left":
        return Rect(anchor.x - gap - w, cy - h / 2, w, h)
    return Rect(anchor.right + gap, cy - h / 2, w, h)


# --- Cahier layout (S08d) -----------------------------------------------------------------------
# An endless notebook 1600 wide: the model writes blocks in order, the code lays them out in two
# columns and the player's camera follows. Texts (text, math, list, the "À toi" box, the
# solution's texts) go under the previous block of the text column; a figure goes in the figures
# column, top-aligned with the text block it goes with (`with`), else under the previous figure
# (never above the last text block); a large figure and a section title take the whole width
# under everything written so far. Erasing never moves the blocks below up.

# S08n: three zones across the width (the notebook is filled in width, not in a narrow column):
# `calculs` (left: texts, formulas, lists, the "À toi" box), `figures` (centre), `marge` (right:
# aside cards, sticky notes). Each one fills downwards on its own.
CAHIER_W = BOARD_W
ZONE_GAP_X = 24.0  # between two zones
TEXT_COL = (MARGIN, 624.0)  # (x, w) of the `calculs` zone: 24..648
FIGURE_COL = (TEXT_COL[0] + TEXT_COL[1] + ZONE_GAP_X, 560.0)  # `figures`: 672..1232
MARGE_COL = (FIGURE_COL[0] + FIGURE_COL[1] + ZONE_GAP_X, 320.0)  # `marge`: 1256..1576
WIDE_COL = (FIGURE_COL[0], MARGE_COL[0] + MARGE_COL[1] - FIGURE_COL[0])  # figures + marge: 904
FULL_COL = (MARGIN, BOARD_W - 2 * MARGIN)  # 24..1576 (sections, `"large": "plein"` figures)
# A column figure is drawn at most FIGURE_COL wide; up to 600 (the S08d column) it stays valid
# and is shown reduced to the zone (old lessons). A large figure up to WIDE_COL[1] goes in
# figures + marge; wider, or `"large": "plein"`, it takes the whole width.
FIGURE_MAX_W = 600.0
FIGURE_MAX_LARGE_W = FULL_COL[1]
FIGURE_MAX_H = 560.0  # a figure fits the screen with a line of text and the subtitle
# S08l: drawings too large for the largest figure are all reduced by one factor (`fit`, set by
# the code, at least FIGURE_FIT_MIN): the local frame grows, the figure is shown at most this big.
FIGURE_FIT_MIN = 0.7
# S08o: plain points of a drawing may start this far left of / above the local frame (the
# geometry then moves the origin of the frame, `shift`, if the figure can hold them)
FIGURE_SHIFT_MAX = 200.0
FIGURE_ITEMS_MAX = 40
BLOCK_GAP = ZONE_GAP  # between two blocks of a column
SECTION_GAP = 32  # above a section title (below: BLOCK_GAP)
SECTION_SIZE = "l"
# Camera: a 1600 x 900 view; the last written line stays above the subtitle band.
VIEW_H = BOARD_H
VIEW_BOTTOM_ROOM = SUBTITLE_BAND.h + MARGIN  # 96
# Highest span a written block and its figures may take to share one view (S08f): beyond, the
# figures glide down next to the block.
FOLLOW_ROOM = VIEW_H - VIEW_BOTTOM_ROOM - MARGIN  # 780
# Room kept above the block written in a view (S08g): the line before is not cut at the edge.
VIEW_TOP_ROOM = 60.0
# S08f2: figures that evolve with a text and do not fit stacked next to it go side by side in a
# full-width row under the block in progress, reduced by one factor (at least ROW_SCALE_MIN).
ROW_GAP = 32.0
ROW_SCALE_MIN = 0.75


# T4 (docs/recherche/tableau-design.md, section 2): the four named zones of the board, reserved
# from the header (`Header.quatre_zones`): `fil` (left column: title, key idea, lines,
# question), `visuel` (centre: figures, a text the model puts there), `programme` (top right:
# the « Au programme » post-it, written by the code only) and `aparte` (right, under the
# programme: answers and remarks, the aside cards). (x, w) of each column; `programme` also has
# its height, from the plan of the header (`programme_box`).
ZONE_NAMES = ("fil", "visuel", "programme", "aparte")
ZONE_COLS: dict[str, tuple[float, float]] = {
    "fil": TEXT_COL,
    "visuel": FIGURE_COL,
    "programme": MARGE_COL,
    "aparte": MARGE_COL,
}
PROGRAMME_ID = "g_prog"  # the player's « Au programme » list (web/src/lib/lesson/opening.ts)
# T4: a step that does not fit what is left of the screen it would start on opens a blank zone
# under everything written (the camera glides there): at most this much of a screen is used
PAGE_ROOM = FOLLOW_ROOM


def written_zone(el) -> str:
    """T4: the zone a written block goes in: `aparte` for an aside, else its `zone`, else
    `fil` (a figure: `visuel`)."""
    if getattr(el, "type", "") == "figure":
        return getattr(el, "zone", None) or "visuel"
    if getattr(el, "aside", False):
        return "aparte"
    return getattr(el, "zone", None) or "fil"


def figure_zone(w: float, fit: float, large: bool | str) -> tuple[str, float]:
    """Zone of a figure (S08n) and the factor it is shown reduced by: "figures" (a column
    figure wider than the zone is reduced to it), "wide" (figures + marge) for a large figure
    that fits it, "full" for `"large": "plein"` or a large figure wider than figures + marge."""
    if large == "plein":
        return "full", fit
    if large:
        return ("wide" if w * fit <= WIDE_COL[1] + 0.01 else "full"), fit
    return "figures", min(fit, FIGURE_COL[1] / w)


# S13m: the annex boards. A mini-step of an intervention (`q1`, not the rest `q1t`) is laid out
# apart from the notebook, with room at its top for its title (« Ta question », « Autrement »…)
# written by the player.
# A2 (DECISIONS 11/12 03 h 05, « tableau sans fin »): no more page far below the notebook. The
# mini-step is written on the lesson's board, in an answer zone to the right of the notebook
# (from ANNEX_X0, the notebook's own width), level with the element it explains (`anchor`), else
# with the step being played, else under the zones already there: nothing of the notebook is
# ever covered, and the notebook's flow never moves. The camera glides there and back.
ANNEX_RE = r"q\d+"
ANNEX_Y0 = 100_000.0  # S13m: first annex page of an old layout (kept to read old boards)
ANNEX_X0 = CAHIER_W + 160.0  # A2: left edge of the answer zones (a strip of paper between)
ANNEX_TITLE_H = 110.0  # room for the title at the top of a zone
ANNEX_GAP = 2 * 900.0  # S13m: between two annex pages of an old layout
ZONE_GAP_Y = 96.0  # A2: between two answer zones stacked to the right of the notebook


def is_annex(step_id: str) -> bool:
    return re.fullmatch(ANNEX_RE, step_id) is not None


# R18 (DECISIONS 10/12 23 h 15): a question asked while an answer is being written is answered
# in the same zone, under it: its mini-step (`q2`) goes on the zone of `q1`. The lesson « au fil »
# says which zone each such mini-step is written on (mini-step -> first step of the zone);
# without it every mini-step has a zone of its own. A2: `anchors`: the first step of a zone ->
# the element of the notebook it explains (the zone is written level with it).
_PAGES: ContextVar[dict[str, str] | None] = ContextVar("annex_pages", default=None)
_ANCHORS: ContextVar[dict[str, str] | None] = ContextVar("annex_anchors", default=None)


def annex_root(step_id: str) -> str:
    """The first step of the zone `step_id` is written on (itself when it opens one)."""
    pages = _PAGES.get() or {}
    return pages.get(step_id, step_id)


def annex_pages() -> dict[str, str]:
    return dict(_PAGES.get() or {})


def annex_anchor(step_id: str) -> str | None:
    """A2: the element of the notebook the zone opened by `step_id` explains, if known."""
    return (_ANCHORS.get() or {}).get(step_id)


@contextmanager
def on_pages(pages: dict[str, str] | None, anchors: dict[str, str] | None = None) -> Iterator[None]:
    """Lay out inside this block with these mini-steps written on the zone of another one, and
    these zones level with these elements (A2)."""
    clean = {
        str(k)[:40]: str(v)[:40]
        for k, v in (pages or {}).items()
        if is_annex(str(k)) and is_annex(str(v)) and k != v
    }
    near = {
        str(k)[:40]: str(v)[:60]
        for k, v in (anchors or {}).items()
        if is_annex(str(k)) and isinstance(v, str) and v
    }
    token = _PAGES.set(clean or None)
    token2 = _ANCHORS.set(near or None)
    try:
        yield
    finally:
        _ANCHORS.reset(token2)
        _PAGES.reset(token)


# A2: the left edge of the part of the board the camera is on (0: the notebook; ANNEX_X0: the
# answer zones); the views below are computed there.
_LEFT: ContextVar[float] = ContextVar("view_left", default=0.0)
VIEW_LEFT = _LEFT


class CahierFlow:
    """Cursors of the three zones (S08n): where the next block of each one goes. S13m: `top`:
    where the page starts (an annex page)."""

    def __init__(self, top: float = 0.0, left: float = 0.0) -> None:
        self.left = left  # A2: x of the notebook's left edge (an answer zone: ANNEX_X0)
        self.text_y = top + MARGIN  # next free y of `calculs`
        self.fig_y = top + MARGIN  # next free y of `figures`
        self.side_y = top + MARGIN  # next free y of `marge`
        self.last_text: Rect | None = None  # last block of `calculs`
        self.started = False
        self.placed: dict[str, Rect] = {}  # figure, card or note -> where it is now (it glides)
        self.large: set[str] = set()  # full-width figures
        self.wide: set[str] = set()  # figures on figures + marge (S08n)
        self.size: dict[str, tuple[float, float]] = {}  # figure or note -> its own (w, h)
        self.scale: dict[str, float] = {}  # figure -> its reduction now (S08f2: in a row)
        self.fit: dict[str, float] = {}  # figure -> its own reduction (S08l `fit`, S08n zone)
        self.open_aside: str | None = None  # aside card that the next aside block joins (S08i)
        self.page_top = top  # T4: top of the blank zone being filled (a screen from there)
        self.blanks: list[float] = []  # T4: the tops of the blank zones opened
        # R23: under the « Au programme » post-it (a board in four zones only: 0 otherwise); a
        # section title does not wait under it for a figure or an aside of its step
        self.programme_y = 0.0

    @property
    def bottom(self) -> float:
        """Height of the notebook so far (bottom margin included)."""
        return max(self.text_y, self.fig_y, self.side_y) - BLOCK_GAP + MARGIN

    @property
    def lowest(self) -> float:
        return max(self.text_y, self.fig_y, self.side_y)

    def text(self, size: tuple[float, float]) -> Rect:
        box = Rect(self.left + TEXT_COL[0], self.text_y, size[0], size[1])
        self.text_y = box.bottom + BLOCK_GAP
        self.last_text = box
        self.started = True
        return box

    def visual_text(self, size: tuple[float, float]) -> Rect:
        """T4: a text the model puts in `visuel`: under the lowest block of that zone, not above
        the text being written."""
        top = self.last_text.y if self.last_text is not None else self.fig_y
        box = Rect(self.left + FIGURE_COL[0], max(self.fig_y, top), size[0], size[1])
        self.fig_y = box.bottom + BLOCK_GAP
        self.started = True
        return box

    def fits_page(self, h: float) -> bool:
        """T4: a step `h` tall (its title and its `fil`) still fits the screen it starts on."""
        if not self.started:
            return True
        y = max(self.text_y, self.page_top)
        return y + SECTION_GAP + h <= self.page_top + PAGE_ROOM

    def blank(self) -> float:
        """T4: open a blank zone under everything written: the three columns start level there
        (`fil`, `visuel`, `aparte`); returns its top."""
        y = self.lowest + SECTION_GAP - BLOCK_GAP
        self.text_y = self.fig_y = self.side_y = y
        self.page_top = y
        self.last_text = None
        self.open_aside = None
        self.blanks.append(y)
        return y

    def section(self, size: tuple[float, float], need: tuple[str, float] | None = None) -> Rect:
        """A section title (full width allowed): under the last block of `calculs` and of the
        zones its line reaches; under the lowest of the three zones only when its first figure
        or aside would not fit next to the text it goes with (S08n). `need`: the zone of that
        figure or aside, and how far below the title that text starts."""
        self.open_aside = None
        right = FULL_COL[0] + size[0]
        on_fig, on_side = right > FIGURE_COL[0], right > MARGE_COL[0]
        y = max(
            self.text_y,
            self.fig_y if on_fig else 0.0,
            self.side_y if on_side else 0.0,
        )
        gap = SECTION_GAP - BLOCK_GAP if self.started else 0.0
        if self.blanks and abs(y - self.page_top) < 0.5:
            gap = 0.0  # T4: the first line of a blank zone
        if need is not None:
            # R23: the programme's post-it is reserved (`programme`, top right): the title and its
            # text go on under the board's title; the figure (or the aside) goes under the post-it
            side = (
                0.0
                if self.programme_y and abs(self.side_y - self.programme_y) < 0.5
                else self.side_y
            )
            cursors = {
                "figures": [self.fig_y],
                "wide": [self.fig_y, side],
                "marge": [side],
                "full": [self.fig_y, side],
            }[need[0]]
            start = y + gap + size[1] + BLOCK_GAP + need[1]  # the text it goes with
            if max(cursors) > start + 0.5:
                y = self.lowest
        box = Rect(self.left + FULL_COL[0], y + gap, size[0], size[1])
        below = box.bottom + BLOCK_GAP
        self.text_y = below
        self.fig_y = below if on_fig else max(self.fig_y, box.y)
        self.side_y = below if on_side else max(self.side_y, box.y)
        self.last_text = None
        self.started = True
        return box

    def figure(
        self,
        w: float,
        h: float,
        large: bool | str,
        with_box: Rect | None,
        fid: str = "",
        fit: float = 1.0,
        column: str = "visuel",
    ) -> Rect:
        """Place a figure; `w`, `h` its local frame, shown reduced by `fit` (S08l) or to its
        zone (S08n, `figure_zone`). Returns the box where it is shown."""
        self.open_aside = None
        zone, shown = figure_zone(w, fit, large)
        if column == "fil" and not large:  # T4: a small figure in the left column
            zone, shown = "fil", min(fit, TEXT_COL[1] / w)
        w, h = w * shown, h * shown
        top = with_box if with_box is not None else self.last_text
        if zone == "fil":
            box = Rect(self.left + TEXT_COL[0], self.text_y, w, h)
            self.text_y = box.bottom + BLOCK_GAP
        elif zone == "full" and (beside := self._beside_programme(w, shown)) is not None:
            # R26: next to the « Au programme » post-it, reduced to the free width on its left,
            # right under the text of the step (no blank under the post-it)
            y, s = beside
            w, h, shown = w * s, h * s, shown * s
            box = Rect(self.left + FULL_COL[0], y, w, h)
            below = box.bottom + BLOCK_GAP
            self.text_y, self.fig_y = max(self.text_y, below), max(self.fig_y, below)
            self.side_y = max(self.side_y, below)
            self.last_text = None
            if fid:
                self.large.add(fid)
        elif zone == "full":
            box = Rect(self.left + FULL_COL[0], self.lowest, w, h)
            self.text_y = self.fig_y = self.side_y = box.bottom + BLOCK_GAP
            self.last_text = None
            if fid:
                self.large.add(fid)
        elif zone == "wide":  # next to `calculs`, top-aligned with the text being written
            y = max(self.fig_y, self.side_y, top.y if top is not None else 0.0)
            box = Rect(self.left + WIDE_COL[0], y, w, h)
            self.fig_y = self.side_y = box.bottom + BLOCK_GAP
            if fid:
                self.wide.add(fid)
        else:
            # under the lowest figure of the zone (one that glided down included)
            y = max(self.fig_y, top.y if top is not None else self.fig_y)
            box = Rect(self.left + FIGURE_COL[0], y, w, h)
            self.fig_y = box.bottom + BLOCK_GAP
        self.started = True
        if fid:
            self.placed[fid] = box
            self.size[fid] = (w, h)
            self.scale[fid] = self.fit[fid] = shown
        return box

    def _beside_programme(self, w: float, shown: float) -> tuple[float, float] | None:
        """R26: a full-width figure that would wait under the reserved « Au programme » post-it
        (a board in four zones, nothing written in `marge` since) goes right under the text,
        reduced to the free width on the post-it's left. Returns its top and its extra
        reduction, or None (old lessons, post-it passed, or reduced below FIGURE_FIT_MIN)."""
        if not self.programme_y or abs(self.side_y - self.programme_y) > 0.5:
            return None
        y = max(self.text_y, self.fig_y)
        if y >= self.programme_y - BLOCK_GAP:
            return None  # already under the post-it: full width as before
        room = MARGE_COL[0] - ZONE_GAP_X - FULL_COL[0]
        s = min(1.0, room / w)
        if shown * s < FIGURE_FIT_MIN - 1e-9:
            return None
        return y, s

    def _marge(self, w: float, h: float, fid: str) -> Rect:
        """A card or a sticky note in `marge`, top-aligned with the text being written."""
        top = self.last_text
        y = max(self.side_y, top.y if top is not None else self.side_y)
        box = Rect(self.left + MARGE_COL[0], y, w, h)
        self.side_y = box.bottom + BLOCK_GAP
        self.started = True
        if fid:
            self.placed[fid] = box
            self.size[fid] = (w, h)
            self.scale[fid] = self.fit[fid] = 1.0
        return box

    def aside(self, size: tuple[float, float], aid: str) -> tuple[Rect, str]:
        """An aside text or list (S08i): a card of `marge` (S08n), top-aligned with the text
        being written. An aside written right after another one (no figure or section between,
        the text not lower than the card) goes on the same card, which grows. Returns the box of
        its text (inside the card) and the card's id (the first aside block of the card)."""
        owner = self.open_aside
        if owner is not None:
            card = self.placed[owner]
            top = self.last_text.y if self.last_text is not None else card.y
            if top <= card.bottom + BLOCK_GAP:
                box = Rect(
                    card.x + ASIDE_PAD, card.bottom - ASIDE_PAD + ASIDE_GAP, size[0], size[1]
                )
                grown = self.placed[owner] = Rect(
                    card.x, card.y, card.w, box.bottom + ASIDE_PAD - card.y
                )
                self.size[owner] = (grown.w, grown.h)
                self.side_y = max(self.side_y, grown.bottom + BLOCK_GAP)
                return box, owner
        card = self._marge(ASIDE_W, size[1] + 2 * ASIDE_PAD, aid)
        self.open_aside = aid
        return Rect(card.x + ASIDE_PAD, card.y + ASIDE_PAD, size[0], size[1]), aid

    def note(self, h: float, nid: str = "", w: float | None = None) -> Rect:
        """A sticky note in cahier: in `marge` (S08n), top-aligned with the text being written;
        a note wider than the zone (`w`) goes in `figures`, like a small figure (S08e)."""
        self.open_aside = None
        if w is None or w <= MARGE_COL[1] + 0.5:
            return self._marge(MARGE_COL[1], h, nid)
        return self.figure(w, h, False, None, nid)

    def glide(self, ids: list[str], anchor: Rect) -> dict[str, Rect]:
        """Figures a beat is about (S08f), in drawing order, next to the block written at that
        beat (`anchor`). A figure glides down only when it is higher than the block and the two
        would not fit one camera view; it never goes up. Those that glide are stacked in their
        zone from the top of the block, in drawing order (a full-width figure goes under the
        block); they never land on another block of their zone (one that stays goes first).
        Returns the new boxes of the figures that moved."""
        need = [
            i
            for i in ids
            if i in self.placed
            and self.placed[i].y < anchor.y - 0.5
            and max(anchor.bottom, self.placed[i].bottom) - self.placed[i].y > FOLLOW_ROOM
        ]
        if not need:
            return {}
        others = [b for j, b in self.placed.items() if j not in need]
        moved: dict[str, Rect] = {}
        y = anchor.y
        for i in [i for i in need if i not in self.large] + [i for i in need if i in self.large]:
            b = self.placed[i]
            if i in self.large:  # under the block and what the zones hold next to it
                # S08h: and under every text already written (the anchor may be an evolving
                # text with other blocks below it: the full width would cover them)
                y = max(
                    [anchor.bottom + BLOCK_GAP, self.text_y]
                    + [o.bottom + BLOCK_GAP for o in others if o.bottom > anchor.y]
                )
            w, h = self.size.get(i, (b.w, b.h))  # back to its own size in its zone
            x = b.x if i in self.large else self.left + FIGURE_COL[0]
            ny = _free_y(max(b.y, y), h, others, x, w)
            nb = moved[i] = self.placed[i] = Rect(x, ny, w, h)
            self.scale[i] = self.fit.get(i, 1.0)
            others.append(nb)
            y = nb.bottom + BLOCK_GAP
            if i in self.large:
                self.text_y = max(self.text_y, nb.bottom + BLOCK_GAP)
            self.fig_y = max(self.fig_y, nb.bottom + BLOCK_GAP)
            if i in self.large or i in self.wide:
                self.side_y = max(self.side_y, nb.bottom + BLOCK_GAP)
        return moved

    def follow(self, ids: list[str], anchor: Rect) -> dict[str, Rect]:
        """Figures that evolve with a text at this beat (S08f2), in drawing order, `anchor` the
        text. Nothing moves when they already fit one view with it; else they glide down next
        to it, stacked in their zone (S08f); when two or more figures of `figures` cannot fit
        stacked next to the text, they go side by side in a row (`row`). Returns the new
        boxes."""
        ids = [i for i in ids if i in self.placed]
        if not ids:
            return {}
        boxes = [anchor] + [self.placed[i] for i in ids]
        if max(b.bottom for b in boxes) - min(b.y for b in boxes) <= FOLLOW_ROOM:
            return {}
        col = [i for i in ids if i not in self.large and i not in self.wide]
        stack = sum(self.size[i][1] for i in col) + BLOCK_GAP * (len(col) - 1)
        if len(col) < 2 or stack <= FOLLOW_ROOM:
            return self.glide(ids, anchor)
        moved = self.row(col, anchor)
        rest = [i for i in ids if i not in col]
        return {**moved, **(self.glide(rest, anchor) if rest else {})}

    def row(self, ids: list[str], anchor: Rect) -> dict[str, Rect]:
        """Figures side by side in a row (S08f2), in drawing order, top-aligned, reduced by one
        factor (never below ROW_SCALE_MIN). S08n: first next to the text, on figures + marge,
        when they fit there in one line and one view with it; else full width under the block
        in progress (the next blocks go under the row)."""
        others = [b for j, b in self.placed.items() if j not in ids]
        sizes = [self.size[i] for i in ids]
        gaps = ROW_GAP * (len(ids) - 1)
        tall = max(h for _, h in sizes)
        moved: dict[str, Rect] = {}
        s = min(1.0, (WIDE_COL[1] - gaps) / sum(w for w, _ in sizes), FOLLOW_ROOM / tall)
        if s >= ROW_SCALE_MIN:
            width = sum(w for w, _ in sizes) * s + gaps
            y = _free_y(anchor.y, tall * s, others, self.left + WIDE_COL[0], width)
            if y + tall * s - anchor.y <= FOLLOW_ROOM:
                x = self.left + WIDE_COL[0]
                for i, (w, h) in zip(ids, sizes, strict=True):
                    moved[i] = self.placed[i] = Rect(x, y, w * s, h * s)
                    self.scale[i] = s * self.fit.get(i, 1.0)
                    x += w * s + ROW_GAP
                self.fig_y = max(self.fig_y, y + tall * s + BLOCK_GAP)
                self.side_y = max(self.side_y, y + tall * s + BLOCK_GAP)
                return moved
        y = max(self.text_y, anchor.bottom + BLOCK_GAP)
        s = min(
            1.0,
            (FULL_COL[1] - gaps) / sum(w for w, _ in sizes),
            (FOLLOW_ROOM - (y - anchor.y)) / tall,
        )
        s = max(ROW_SCALE_MIN, s)
        line: list[tuple[str, float, float]] = []  # a second line when even 0.75 is too wide

        def put(y: float) -> float:
            h = max(hh for _, _, hh in line)
            y = _free_y(y, h * s, others, self.left + FULL_COL[0], FULL_COL[1])
            x = self.left + FULL_COL[0]
            for i, w, hh in line:
                moved[i] = self.placed[i] = Rect(x, y, w * s, hh * s)
                self.scale[i] = s * self.fit.get(i, 1.0)
                x += w * s + ROW_GAP
            line.clear()
            return y + h * s + BLOCK_GAP

        for i, (w, h) in zip(ids, sizes, strict=True):
            used = sum(ww * s + ROW_GAP for _, ww, _ in line)
            if line and used + w * s > FULL_COL[1] + 0.5:
                y = put(y)
            line.append((i, w, h))
        y = put(y)
        self.text_y = self.fig_y = self.side_y = max(self.lowest, y)
        self.last_text = None
        return moved


def _free_y(y: float, h: float, others: list[Rect], x: float, w: float) -> float:
    """First y >= `y` where a block of height h at x..x+w overlaps none of `others` (S08n: those
    of the zones it spans only)."""
    others = [o for o in others if o.x < x + w - 0.5 and x < o.right - 0.5]
    moved = True
    while moved:
        moved = False
        for o in others:
            if y < o.bottom + BLOCK_GAP and y + h + BLOCK_GAP > o.y:
                y, moved = o.bottom + BLOCK_GAP, True
    return y


NOTE_COL_W = 560.0  # width of a sticky note too wide for `marge` (laid out in `figures`)
ASIDE_W = MARGE_COL[1]  # width of an aside card (S08i; S08n: the whole `marge` zone)
ASIDE_PAD = 16.0  # between the card and its text
ASIDE_GAP = 8.0  # between two blocks of the same card
ASIDE_TEXT_W = ASIDE_W - 2 * ASIDE_PAD  # wrapping width of an aside text (padding included)
VIEW_ZOOM_MAX = 1.4  # closest zoom on a figure (S08e: 1.3; S08f: livelier)
# farthest zoom out: a text with its figures, the end of a section (S08f: 0.7; S08m: 0.85, the
# text stayed too small on 02-cone; beyond, the written block first and a look at the figure)
VIEW_ZOOM_OUT = 0.85
SECTION_ZOOM = 0.9  # the step back at the end of a section is at least this far
VIEW_ZOOM_MIN = 1.05  # below this, a zoom is not worth the move


def _shows(view: Rect, focus: Rect) -> bool:
    """The focus is whole in a full-width view, above its subtitle band."""
    return (
        view.w >= CAHIER_W
        and focus.y >= view.y + MARGIN / 2
        and focus.bottom <= view.bottom - SUBTITLE_BAND.h
    )


def camera_view(focus: Rect, prev: Rect | None = None) -> Rect:
    """The 1600 x 900 window the camera shows for a focus: its last line above the subtitle
    band, its top never cut. A focus already whole in the previous view keeps it (S08e: the
    camera moves only when it must, so it does not go back up for a short line)."""
    if prev is not None and _shows(prev, focus):
        return prev
    low = focus.bottom + VIEW_BOTTOM_ROOM - VIEW_H  # its last line above the subtitle band
    fits = focus.h + VIEW_TOP_ROOM + VIEW_BOTTOM_ROOM <= VIEW_H  # room above it, if it fits
    y = min(focus.y - (VIEW_TOP_ROOM if fits else MARGIN), low)
    return Rect(_LEFT.get(), max(0.0, y), CAHIER_W, VIEW_H)


def zoom_view(fig: Rect) -> Rect | None:
    """A closer 16:9 view on a figure that is explained or animated alone (S08e), at most
    VIEW_ZOOM_MAX, the figure whole above the subtitle band (which keeps its size on screen);
    None when the figure already fills the screen."""
    room_h = VIEW_H - SUBTITLE_BAND.h  # 828: screen height above the band
    s = min(
        VIEW_ZOOM_MAX,
        CAHIER_W / (fig.w + 2 * MARGIN),
        room_h / (fig.h + 2 * MARGIN),
    )
    if s < VIEW_ZOOM_MIN:
        return None
    w, h = CAHIER_W / s, VIEW_H / s
    left = _LEFT.get()
    x = min(max(left, fig.x + fig.w / 2 - w / 2), left + CAHIER_W - w)
    y = max(0.0, fig.y + fig.h / 2 - room_h / s / 2)
    return Rect(x, y, w, h)


def shows(view: Rect, focus: Rect) -> bool:
    """The focus is whole in a view of any zoom, above the subtitle band (which keeps its size
    on screen) and not against the top edge."""
    s = CAHIER_W / view.w
    return (
        focus.x >= view.x - 0.5
        and focus.right <= view.right + 0.5
        and focus.y >= view.y + MARGIN / 2 / s - 0.5
        and focus.bottom <= view.bottom - SUBTITLE_BAND.h / s + 0.5
    )


def _scaled(s: float, cy: float, keep: Rect | None = None) -> Rect:
    """A 16:9 view at zoom s (< 1: zoomed out), centred on the width of the notebook, the
    middle of its room above the subtitle band at cy; `keep` stays whole in it."""
    w, h = CAHIER_W / s, VIEW_H / s
    room = (VIEW_H - SUBTITLE_BAND.h) / s
    y = max(0.0, cy - room / 2)  # nothing to show above the notebook
    if keep is not None:  # whole, above the band
        top = max(MARGIN / s, min(VIEW_TOP_ROOM, room - keep.h - MARGIN / s))  # if it fits
        y = min(max(y, keep.bottom + MARGIN / s - room), keep.y - top)
    return Rect(_LEFT.get() + CAHIER_W / 2 - w / 2, y, w, h)


def fit_zoom(focus: Rect) -> float:
    """Zoom at which a focus fits a view whole, with margins, above the subtitle band."""
    room = VIEW_H - SUBTITLE_BAND.h - MARGIN
    # (S08g: VIEW_TOP_ROOM above it, the line before is not cut at the edge)
    return min(CAHIER_W / (focus.w + 2 * MARGIN), room / (focus.h + MARGIN + VIEW_TOP_ROOM))


def overview_view(focus: Rect, written: Rect, prev: Rect | None = None) -> Rect:
    """A text block with the figures it talks about (S08f): the view that shows them all,
    zoomed out if needed down to VIEW_ZOOM_OUT; beyond, the written block first. A view that
    already shows everything is kept; a focus that fits the screen gets a full-width view."""
    if prev is not None and CAHIER_W / prev.w >= VIEW_ZOOM_OUT - 1e-6 and shows(prev, focus):
        return prev
    s = fit_zoom(focus)
    if s >= 1:
        return camera_view(focus)
    keep = focus if s >= VIEW_ZOOM_OUT else written
    return _scaled(max(VIEW_ZOOM_OUT, s), focus.y + focus.h / 2, keep)


def section_view(content: Rect) -> Rect:
    """The step back at the end of a section (S08f): the whole section, zoomed out between
    SECTION_ZOOM and VIEW_ZOOM_OUT; a taller section shows its end."""
    s = min(SECTION_ZOOM, max(VIEW_ZOOM_OUT, fit_zoom(content)))
    room = (VIEW_H - SUBTITLE_BAND.h) / s
    cy = content.y + content.h / 2
    if content.h + 2 * MARGIN / s > room:  # too tall: its end, above the band
        cy = content.bottom + MARGIN / s - room / 2
    return _scaled(s, cy)
