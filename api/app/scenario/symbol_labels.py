"""R3: a library symbol stands only for the object it shows (a battery for a battery), never
for an idea by image (a USB stick for a decision tree, a router for the k nearest neighbours).

`label_warnings` is a light check, never a refusal: a text placed next to a `lib:` symbol
(`at.near` = the symbol, or one of its anchor points) whose words share nothing with the
symbol's name and aliases is reported as a warning (`Report.warnings`, logged with the step and
listed by the comparisons). V1: `validate.free_symbols` then repairs the step by code, never a
call: the symbol becomes a plain box, else it goes. A label with a number or a formula is data
written on the object (« 0,5 m³/min », « R = 10 Ω »): never reported. Symbols meant to be
named or to stand for an idea are never checked: a character (`personnage`, labelled « Louis
XVI »), the pictograms, and the humanities (a dove for peace, a city labelled « Paris », a flag
« France »).
"""

import re
import unicodedata
from typing import Any

from app.scenario.library import PICTO_DOMAIN, library

MIN_WORD = 3  # shorter words are ignored (« de », « la », « a »)
STEM = 5  # two words match when one starts with the first STEM letters of the other
FREE_DOMAINS = {"humanites", PICTO_DOMAIN}  # symbols that may stand for an idea, or a place
FREE_SYMBOLS = {"personnage"}  # a character carries a person's name


def checked(name: str) -> bool:
    """A symbol whose labels are checked: an object of a technical domain."""
    sym = library().get(name)
    return bool(sym) and name not in FREE_SYMBOLS and sym["domain"] not in FREE_DOMAINS


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"[a-z]+", _plain(text)) if len(w) >= MIN_WORD}


def _same(a: str, b: str) -> bool:
    return a.startswith(b[:STEM]) or b.startswith(a[:STEM])


def symbol_words(name: str) -> set[str]:
    """The words a label of the symbol `name` may use: its name, its aliases (French and
    English) and the names of the symbols merged into it."""
    sym = library().get(name, {})
    texts = [name.replace("_", " ")]
    for values in (sym.get("alias") or {}).values():
        texts += list(values)
    texts += list(sym.get("compat", {}).get("noms", []))
    return set().union(*(_words(t) for t in texts))


def _walk(node: Any):
    if isinstance(node, dict):
        yield node
        for value in node.values():
            yield from _walk(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk(value)


def _symbol_of(el: dict) -> str | None:
    """The library symbol an element is: a `use` of `lib:<name>` (before the expansion), or
    the group it was expanded into (`sym`)."""
    if el.get("type") == "use":
        symbol = str(el.get("symbol") or "")
        return symbol[4:] if symbol.startswith("lib:") else None
    if el.get("type") == "group" and el.get("sym"):
        return str(el["sym"])
    return None


def _is_data(text: str) -> bool:
    return bool(re.search(r"\d|\$|=", text))


def mislabelled(step: Any) -> list[tuple[str, str, str]]:
    """(symbol id, symbol name, label) of the labels of `step` (a dict, or a model: dumped)
    that name something else than the library symbol they are placed next to."""
    if hasattr(step, "model_dump"):
        step = step.model_dump(mode="json", by_alias=True, exclude_none=True, warnings=False)
    symbols: dict[str, str] = {}
    texts: list[tuple[str, str]] = []
    for el in _walk(step):
        el_id = el.get("id")
        name = _symbol_of(el)
        if isinstance(el_id, str) and name and checked(name):
            symbols[el_id] = name
        at = el.get("at")
        if el.get("type") == "text" and isinstance(at, dict) and isinstance(at.get("near"), str):
            texts.append((at["near"].split(".")[0], str(el.get("text") or "")))
    out: list[tuple[str, str, str]] = []
    for target, label in texts:
        name = symbols.get(target)
        if not name or _is_data(label):
            continue
        said = {w for w in _words(label.replace("*", "")) if len(w) >= 4}
        if not said:
            continue
        known = symbol_words(name)
        if any(_same(w, k) for w in said for k in known):
            continue
        out.append((target, name, label))
    return out


def label_warnings(step: Any) -> list[str]:
    """Warnings for the labels of `step` that name something else than the library symbol
    they are placed next to (`mislabelled`)."""
    return [
        f"symbol_label: `lib:{name}` ({target}) is labelled « {label.strip()[:60]} »: a"
        " `lib:` symbol stands only for the object it shows, never for an idea by image;"
        " draw simple shapes instead (a small tree, points and their neighbours) or nothing"
        for target, name, label in mislabelled(step)
    ]
