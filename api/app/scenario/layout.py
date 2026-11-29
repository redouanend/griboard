"""Board geometry shared by the schema, the validator (S03) and the player (S04).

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

# Bottom of the drawable body (subtitle band top minus margin).
BODY_BOTTOM = SUBTITLE_BAND.y - MARGIN  # 804
_TOP = 128  # body top under the title band
_TOP_LATER = THUMBNAIL_CORNER.bottom + 16  # 196: left-side zones start under the thumbnails

# Default zones of the first board (id -> rect). Zones are alternatives and may overlap
# each other; what must not overlap is their content (checked in S03).
DEFAULT_ZONES_FIRST: dict[str, Rect] = {
    "title": Rect(MARGIN, MARGIN, 1552, 88),
    "left": Rect(MARGIN, _TOP, 752, BODY_BOTTOM - _TOP),
    "right": Rect(824, _TOP, 752, BODY_BOTTOM - _TOP),
    "aside": Rect(MARGIN, _TOP, 480, BODY_BOTTOM - _TOP),
    "scene": Rect(552, _TOP, 1024, BODY_BOTTOM - _TOP),
    "full": Rect(MARGIN, _TOP, 1552, BODY_BOTTOM - _TOP),
}

# Default zones of every later board: same, moved away from the thumbnail corner.
DEFAULT_ZONES_LATER: dict[str, Rect] = {
    **DEFAULT_ZONES_FIRST,
    "title": Rect(THUMBNAIL_CORNER.right + MARGIN, MARGIN, 1232, 88),
    "left": Rect(MARGIN, _TOP_LATER, 752, BODY_BOTTOM - _TOP_LATER),
    "aside": Rect(MARGIN, _TOP_LATER, 480, BODY_BOTTOM - _TOP_LATER),
    "full": Rect(MARGIN, _TOP_LATER, 1552, BODY_BOTTOM - _TOP_LATER),
}

# Local drawing box of a sticky note sketch (note-local coordinates).
NOTE_SKETCH_W = 280
NOTE_SKETCH_H = 180


def reserved_areas(board_index: int) -> list[tuple[str, Rect]]:
    """Areas where nothing may be drawn on the board at this index (0 = first board)."""
    areas = [("subtitle band", SUBTITLE_BAND)]
    if board_index > 0:
        areas.append(("thumbnail corner", THUMBNAIL_CORNER))
    return areas


def default_zones(board_index: int) -> dict[str, Rect]:
    return dict(DEFAULT_ZONES_FIRST if board_index == 0 else DEFAULT_ZONES_LATER)
