"""R36 (R35 point 5, essai du 13/12 19 h, point 4): a point, a line or an object named in the
voice of a step with a figure is drawn in a figure (« les points A et B » said, a vector AB
drawn without placing A and B). Read by the code: the names said (« le point M », « les points
A et B », « le vecteur AB », « la droite (d) », « le segment [AB] ») against the labels written
in the figures of the board (this step and the steps before). Refused once (a targeted
message), then signalled only (never a step lost for a label)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from typing import Any

_rx = re.compile  # patterns only (no Python evaluation anywhere)

_LETTER = r"[A-Z](?:['′’]|_?\d)?"
# « le point A », « les points A, B et C », « des points A et B »
_POINTS = _rx(rf"\bpoints?\s+({_LETTER}(?:\s*(?:,|et)\s*{_LETTER})*)(?![A-Za-z0-9])")
# « le vecteur AB », « la droite (AB) », « le segment [AB] », « la demi-droite [AB) »
_PAIR = _rx(
    r"\b(?:vecteurs?|droites?|segments?|demi-droites?)\s+[(\[]?([A-Z])([A-Z])[)\]]?(?![a-zA-Z])"
)
# « la droite (d) », « la droite d1 »
_LINE = _rx(r"\bdroites?\s+\(([a-z]\d?)\)")
_ONE = _rx(_LETTER)
# a label: « A », « $A$ », « A(1 ; 2) », « $(d)$ », « B' »
_CLEAN = _rx(r"[$\\{}\s]|mathrm|text|vec|overrightarrow")
_LABEL_MAX = 16


def named(say: str) -> list[str]:
    """The points and lines named in a sentence, in order, without repeats."""
    found: list[str] = []
    for m in _POINTS.finditer(say):
        found += _ONE.findall(m.group(1))
    for m in _PAIR.finditer(say):
        found += [m.group(1), m.group(2)]
    for m in _LINE.finditer(say):
        found.append(f"({m.group(1)})")
    return list(dict.fromkeys(found))


def _figure_labels(dumped: dict) -> tuple[bool, set[str]]:
    """(the step draws in a figure, the short labels written in figures)."""
    has_figure = False
    labels: set[str] = set()

    def label(el: dict) -> None:
        raw = el.get("text") if el.get("type") == "text" else el.get("tex")
        if not isinstance(raw, str):
            return
        clean = _CLEAN.sub("", raw)
        if clean and len(clean) <= _LABEL_MAX:
            labels.add(clean)

    def walk(el: Any, inside: bool) -> None:
        nonlocal has_figure
        if isinstance(el, list):
            for x in el:
                walk(x, inside)
            return
        if not isinstance(el, dict):
            return
        kind = el.get("type")
        if kind == "figure":
            has_figure = True
            walk(el.get("items", []), True)
            return
        if kind in ("text", "math") and (inside or el.get("in")):
            label(el)
        if kind == "group":
            walk(el.get("items", []), inside or bool(el.get("in")))

    for beat in dumped.get("beats", []):
        for act in beat.get("do", []):
            if act.get("do") == "draw":
                el = act.get("el") or {}
                if el.get("in"):
                    has_figure = True
                walk(el, False)
    return has_figure, labels


def _placed(name: str, labels: Iterable[str]) -> bool:
    for lab in labels:
        if lab == name or (lab.startswith(name) and lab[len(name) : len(name) + 1] in "(=:,;"):
            return True
    return False


def _dump(step: Any) -> dict:
    if hasattr(step, "model_dump"):
        return step.model_dump(mode="json", exclude_none=True, by_alias=True)
    return step if isinstance(step, dict) else {}


def missing(before: Iterable[Any], step: Any) -> list[str]:
    """The names said in the voice of `step` (a step with a figure) never written as a label
    in a figure of the board; [] when the step has no figure."""
    dumped = _dump(step)
    has_figure, labels = _figure_labels(dumped)
    if not has_figure:
        return []
    for old in before:
        labels |= _figure_labels(_dump(old))[1]
    said = " ".join(str(b.get("say") or "") for b in dumped.get("beats", []))
    return [n for n in named(said) if not _placed(n, labels)]


def named_error(before: Iterable[Any], step: Any) -> str:
    """The targeted refusal ("" when every name said is drawn)."""
    gone = missing(before, step)
    if not gone:
        return ""
    sid = _dump(step).get("id", "")
    names = ", ".join(gone)
    return (
        f"step `{sid}`: the voice names {names} but no figure shows it: draw each named point "
        "(a `point` with its label, in the figure) or line (with its label) before or while it "
        "is said, or stop naming it"
    )
