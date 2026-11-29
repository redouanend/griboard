"""Colors: WCAG contrast on the light and dark boards, automatic dark versions.

The model picks colors freely (one color per element, never two). The code checks them:
- on the light board, a text (or a repère, whose labels are text) needs 4.5:1 and a stroke
  3:1; a fill carries meaning only when it has the same color as its stroke (a solid
  shape): then it needs 3:1, mixed with the board according to `fill_opacity`. Other fills
  are decorative (the stroke draws the shape): no minimum;
- a color that fails on the light board is darkened in OKLCH (same hue, lightness lowered,
  chroma reduced only to stay in the sRGB gamut): an automatic fix when the change stays
  small (the color is still recognisable), otherwise a `contrast` error with the suggested
  color;
- on the dark board, every color that fails gets a dark version, computed the same way
  (lightness raised); a decorative fill gets a dark version with the same contrast as on the
  light board, so a pastel stays discreet. The table of dark versions goes with the report:
  the player uses it in the dark theme.
"""

import math
from dataclasses import dataclass

LIGHT_BOARD = "#FAFAF7"  # off-white (identity: bright whiteboard)
DARK_BOARD = "#1E232A"  # anthracite, slightly blue
TEXT_MIN = 4.5
STROKE_MIN = 3.0
MARGIN = 0.1  # computed colors aim a little above the minimum (hex rounding)
MAX_SHIFT = 0.25  # largest OKLCH lightness change of an automatic fix
MIN_CHROMA_KEPT = 0.5  # an automatic fix keeps at least half of the chroma


# --- Conversions -------------------------------------------------------------------------------


def parse_hex(color: str) -> tuple[float, float, float]:
    h = color.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i : i + 2], 16) / 255 for i in (0, 2, 4))


def to_hex(rgb: tuple[float, float, float]) -> str:
    return "#" + "".join(f"{round(min(1.0, max(0.0, c)) * 255):02X}" for c in rgb)


def _linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gamma(c: float) -> float:
    return 12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055


def luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = (_linear(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: tuple[float, float, float], b: tuple[float, float, float]) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def blend(fg, bg, alpha: float):
    return tuple(alpha * f + (1 - alpha) * b for f, b in zip(fg, bg, strict=True))


def to_oklch(rgb) -> tuple[float, float, float]:
    r, g, b = (_linear(c) for c in rgb)
    l_ = math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b)
    m_ = math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b)
    s_ = math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b)
    lab_l = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    lab_a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    lab_b = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return lab_l, math.hypot(lab_a, lab_b), math.atan2(lab_b, lab_a)


def _oklch_to_linear(lch) -> tuple[float, float, float]:
    lab_l, c, h = lch
    a, b = c * math.cos(h), c * math.sin(h)
    l_ = (lab_l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (lab_l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (lab_l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def from_oklch(lch) -> tuple[float, float, float]:
    """sRGB of an OKLCH color, chroma reduced (same hue and lightness) to fit the gamut."""
    lab_l, c, h = lch
    lab_l = min(1.0, max(0.0, lab_l))

    def fits(chroma: float) -> bool:
        return all(-1e-6 <= v <= 1 + 1e-6 for v in _oklch_to_linear((lab_l, chroma, h)))

    if not fits(c):
        lo, hi = 0.0, c
        for _ in range(24):
            mid = (lo + hi) / 2
            lo, hi = (mid, hi) if fits(mid) else (lo, mid)
        c = lo
    return tuple(_gamma(min(1.0, max(0.0, v))) for v in _oklch_to_linear((lab_l, c, h)))


# --- Adjustments -------------------------------------------------------------------------------


def ratio(color: str, board: str, alpha: float = 1.0) -> float:
    bg = parse_hex(board)
    return contrast(blend(parse_hex(color), bg, alpha), bg)


def _search(color: str, board: str, target: float, alpha: float, darker: bool) -> str | None:
    """Closest color of the same hue (lightness moved one way) reaching `target` on `board`."""
    lab_l, c, h = to_oklch(parse_hex(color))
    end = 0.0 if darker else 1.0

    def ok(lightness: float) -> bool:
        return ratio(to_hex(from_oklch((lightness, c, h))), board, alpha) >= target

    if not ok(end):
        return None
    near, far = lab_l, end
    for _ in range(30):
        mid = (near + far) / 2
        near, far = (near, mid) if ok(mid) else (mid, far)
    return to_hex(from_oklch((far, c, h)))


def _match(color: str, board: str, target: float, alpha: float) -> str:
    """Color of the same hue whose contrast on a dark board is about `target` (decorative)."""
    lab_l, c, h = to_oklch(parse_hex(color))
    lo, hi = to_oklch(parse_hex(board))[0], 1.0
    for _ in range(30):
        mid = (lo + hi) / 2
        if ratio(to_hex(from_oklch((mid, c, h))), board, alpha) < target:
            lo = mid
        else:
            hi = mid
    return to_hex(from_oklch((hi, c, h)))


@dataclass(frozen=True)
class LightCheck:
    ratio: float
    need: float
    fixed: str | None = None  # the darkened color (None: no darker color reaches `need`)
    fixable: bool = False  # the change is small enough to be made by the code

    @property
    def ok(self) -> bool:
        return self.ratio >= self.need


def check_light(color: str, need: float, alpha: float = 1.0) -> LightCheck:
    r = ratio(color, LIGHT_BOARD, alpha)
    if r >= need:
        return LightCheck(r, need)
    fixed = _search(color, LIGHT_BOARD, need + MARGIN, alpha, darker=True)
    if fixed is None:
        return LightCheck(r, need)
    l0, c0, _ = to_oklch(parse_hex(color))
    l1, c1, _ = to_oklch(parse_hex(fixed))
    kept = c1 / c0 if c0 > 0.02 else 1.0
    return LightCheck(r, need, fixed, l0 - l1 <= MAX_SHIFT and kept >= MIN_CHROMA_KEPT)


FILL_DARK_L = (0.62, 0.80)  # OKLCH lightness of a decorative fill on the dark board


def dark_fill(color: str) -> str:
    """Decorative fill on the dark board: same hue and saturation (chroma / lightness), a
    medium lightness: bright pastel, never muddy."""
    lab_l, c, h = to_oklch(parse_hex(color))
    lo, hi = FILL_DARK_L
    target = min(hi, max(lo, lab_l))
    if abs(target - lab_l) < 1e-3:
        return color.upper() if len(color) == 7 else to_hex(parse_hex(color))
    chroma = c * target / lab_l if lab_l > 0 else c
    return to_hex(from_oklch((target, chroma, h)))


def dark_version(color: str, need: float | None, alpha: float = 1.0) -> str:
    """Color used on the dark board (the color itself when it already passes).

    `need` None: decorative fill, given the contrast it has on the light board.
    """
    if need is None:
        return dark_fill(color)
    if ratio(color, DARK_BOARD, alpha) >= need:
        return color.upper() if len(color) == 7 else to_hex(parse_hex(color))
    found = _search(color, DARK_BOARD, need + MARGIN, alpha, darker=False)
    return found or "#FFFFFF"
