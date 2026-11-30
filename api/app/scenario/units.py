"""Known units (SI and common, with prefixes, products, quotients and powers).

Shared by the answer checks (`answers.py`) and the line breaking (`metrics.glue`).
"""

import re

_PREFIXES = ("da", "Y", "Z", "E", "P", "T", "G", "M", "k", "h", "d", "c", "m", "µ", "μ", "u",
             "n", "p", "f")  # fmt: skip
_PREFIXABLE = frozenset({
    "m", "g", "s", "L", "l", "mol", "K", "N", "J", "W", "Pa", "V", "A", "Ω", "Hz", "C", "F",
    "T", "Wb", "H", "lx", "cd", "Bq", "Gy", "Sv", "eV", "Wh", "bar", "o", "B", "bit", "cal",
    "t",
})  # fmt: skip
_UNITS = _PREFIXABLE | frozenset({
    "min", "h", "j", "jour", "jours", "an", "ans", "année", "années", "mois", "semaine",
    "semaines", "day", "days", "week", "weeks", "year", "years", "month", "months", "hr", "sec",
    "°", "°C", "°F", "rad", "sr", "tr", "rpm", "ohm", "ha", "a", "atm", "mmHg", "psi", "ft",
    "in", "mi", "yd", "lb", "oz", "gal", "mph", "kn", "kt", "nmi", "%", "‰", "€", "$", "£",
    "dB", "px", "pt", "pts", "point", "points", "octet", "octets", "bits", "kWh", "cv",
    "ch", "HP", "hp", "km/h",
})  # fmt: skip
_POWER = r"(\^-?\d+|[²³⁴]|⁻[¹²³])?"
_SEP = r"\s*[/*·⋅.]\s*|\s+"


def _base_known(base: str) -> bool:
    if base in _UNITS:
        return True
    return any(base.startswith(p) and base[len(p) :] in _PREFIXABLE for p in _PREFIXES)


def unit_known(unit: str) -> bool:
    """A unit built from known units, prefixes, products (· * . space), quotients, powers."""
    unit = unit.strip()
    if not unit:
        return False
    for factor in re.split(_SEP, unit):
        if not factor:
            return False
        m = re.fullmatch(r"(.+?)" + _POWER, factor)
        if m is None or not _base_known(m.group(1)):
            return False
    return True
