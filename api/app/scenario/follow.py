"""Figures a beat is about (cahier, S08f, S08f2).

A figure is *concerned* by a beat when the beat draws in it (`in`), animates a variable it
uses, points at it or highlights something in it, or writes a text `with` it or a text whose
live value `{{...}}` uses a variable it draws. The camera (resolve._camera) goes to look at a
concerned figure, then comes back to the text: figures stay in place, like on a teacher's board
(S08f2). A figure *evolves with a text* when the beat animates a variable it uses while a
visible text changes with it (a live value of that variable) or a text is written: only then
does the layout (validate._place_cahier, CahierFlow.follow) bring it next to the text.
"""

import re

from . import expr as ex
from .models import Animate, Clock, Draw, Erase, Header, Highlight, Mark, PointAt, Scenario


def mentions(text: str, name: str) -> bool:
    """`name` appears as a whole identifier in `text` (an expression or a JSON dump)."""
    return re.search(rf"(?<![A-Za-z0-9_]){re.escape(name)}(?![A-Za-z0-9_])", text) is not None


def beat_labels(scenario: Scenario) -> list[tuple[int, str, list]]:
    """Every beat of the lesson in order: (step index, label, actions). The "À toi" box of a
    question is a beat without actions ("question")."""
    out: list[tuple[int, str, list]] = []
    for i, step in enumerate(scenario.steps):
        out += [(i, f"beats[{b}]", beat.do) for b, beat in enumerate(step.beats)]
        if step.question is not None:
            out.append((i, "question", []))
            out += [(i, f"solution[{b}]", beat.do) for b, beat in enumerate(step.question.solution)]
    return out


class Concern:
    """Which figures a beat is about, from its actions and what the figures draw."""

    def __init__(self, header: Header):
        self.vars = [v.name for v in header.vars]
        self.base: dict[str, set[str]] = {}  # def -> the variables it is computed from
        for d in header.defs:  # in order: a def may use an earlier one
            used = {v for v in self.vars if mentions(d.expr, v)}
            for n, b in self.base.items():
                if mentions(d.expr, n):
                    used |= b
            self.base[d.name] = used
        self.fig_vars: dict[str, set[str]] = {}  # figure -> variables its drawings use
        self.erased: set[str] = set()
        self.with_: dict[str, str] = {}  # figure -> the text block it goes with
        self.live_texts: dict[str, set[str]] = {}  # visible text of the flow -> its live vars
        self.evolve: list[str] = []  # last beat: figures that evolve with a text (S08f2)
        self.changing: list[str] = []  # last beat: visible texts whose live values change

    def names(self, text: str) -> set[str]:
        """Variables mentioned in a text, directly or through a def."""
        out = {v for v in self.vars if mentions(text, v)}
        for n, b in self.base.items():
            if mentions(text, n):
                out |= b
        return out

    def live_vars(self, text: str) -> set[str]:
        """Variables of the live values {{...}} of a text."""
        out: set[str] = set()
        for m in re.finditer(ex.PLACEHOLDER, text):
            out |= self.names(m.group(1))
        return out

    def drawn(self, fig: str, el) -> None:
        """An element drawn in a figure: the figure uses its variables from now on."""
        dump = el.model_dump_json(exclude_defaults=True)
        self.fig_vars.setdefault(fig, set()).update(self.names(dump))

    def of_beat(self, actions: list, figures: list[str], fig_of: dict[str, str]) -> list[str]:
        """Figures (among `figures`, drawn before the beat, in drawing order) the beat is
        about. `fig_of`: element -> its figure, this beat's elements included."""
        live = [f for f in figures if f not in self.erased]
        hit: set[str] = set()
        anim: set[str] = set()  # variables animated at this beat
        wrote = False  # a text of the flow is written at this beat
        for act in actions:
            if isinstance(act, Draw):
                el = act.el
                fig = fig_of.get(el.id)
                if fig is not None:
                    hit.add(fig)
                    continue
                if getattr(el, "type", "") in ("text", "math", "list"):
                    used = self.live_vars(el.model_dump_json(exclude_defaults=True))
                    hit |= {f for f in live if self.fig_vars.get(f, set()) & used}
                    if getattr(el, "at", None) is None:  # a block of the text column
                        self.live_texts[el.id] = used
                        wrote = True
                hit |= {f for f in live if self.with_.get(f) == el.id}
            elif isinstance(act, Highlight | PointAt):
                hit.add(fig_of.get(act.id, act.id))
            elif isinstance(act, Mark):  # a felt-pen mark in a figure (S08g)
                for i in act.pieces or [act.id]:
                    hit.add(fig_of.get(i, i))
            elif isinstance(act, Animate | Clock):
                hit |= {f for f in live if act.var in self.fig_vars.get(f, set())}
                anim.add(act.var)
        self.changing = [
            t for t, used in self.live_texts.items() if used & anim and t not in self.erased
        ]
        moving = [f for f in live if self.fig_vars.get(f, set()) & anim]
        self.evolve = moving if (self.changing or wrote) else []
        for act in actions:
            if isinstance(act, Erase):
                self.erased |= {i for i in act.ids if isinstance(i, str)}
        return [f for f in live if f in hit]

    def figure(self, fig: str, with_: str | None) -> None:
        """A new figure (and the text block it goes with)."""
        if with_:
            self.with_[fig] = with_
        self.fig_vars.setdefault(fig, set())
