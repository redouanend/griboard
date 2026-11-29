"""Board geometry shared by the schema, the validator (validate.py) and the player (S04).

Virtual board: 1600 x 900 virtual pixels, origin top-left, y pointing down.
"""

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


def content_size(el, max_w: float, live) -> tuple[float, float]:
    """(w, h) of a text-like element with its padding; `live` fills {{expr}} placeholders."""
    from .metrics import SIZES_PX, line_height, measure_text, plain_width, tex_box

    inner = max_w - 2 * TEXT_PAD
    kind = getattr(el, "type", "ask")
    if kind == "text":
        box = measure_text(live(el.text), SIZES_PX[el.size], inner)
        w, h = box.w, box.h
    elif kind == "math":
        w, h = tex_box(live(el.tex), SIZES_PX[el.size], True)
    elif kind == "list":
        px = SIZES_PX[el.size]
        mark = f"{len(el.items)}. " if el.ordered else "• "
        indent = plain_width(mark, px)
        boxes = [measure_text(live(item), px, inner - indent) for item in el.items]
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
