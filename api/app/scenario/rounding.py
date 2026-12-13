"""Q5 (DECISIONS 13/12 1 h 50, point 6): the rounding a question asks (« arrondi au dixième »,
« à l'unité », « 2 chiffres significatifs »), as a number of decimals. Patterns only."""

from __future__ import annotations

import math
import re

_PLACES = {"l'unité": 0, "l’unité": 0, "dixième": 1, "centième": 2, "millième": 3}
_rx = re.compile  # patterns only
_FIGURES = _rx(r"(\d)\s*chiffres?\s*significatifs?", re.I)


def asked_places(ask: str, value: float) -> int | None:
    """The decimals of the rounding `ask` asks for (significant figures read at `value`);
    None when it asks none."""
    low = (ask or "").casefold()
    for word, places in _PLACES.items():
        if re.search(rf"\b(?:arrondie?s?|à|au)\s+(?:l[’']unité|{word})", low) or (
            word in low and "arrondi" in low
        ):
            return places
    m = _FIGURES.search(low)
    if m and value:
        return max(0, int(m.group(1)) - 1 - math.floor(math.log10(abs(value))))
    return None


def written_places(value: float) -> int:
    """The decimals written in `value` (0.22 → 2, 588 → 0)."""
    if float(value).is_integer():
        return 0
    text = repr(float(value))
    if "e" in text or "." not in text:
        return 6
    return len(text.split(".")[1])


def rounds_to(exact: float, value: float, places: int | None) -> bool:
    """`value` is `exact` rounded to `places` decimals (a rounding half way either side)."""
    if places is None or not math.isfinite(exact):
        return False
    unit = 10.0**-places
    return abs(exact - value) <= 0.5 * unit + 1e-9 * max(1.0, abs(value))
