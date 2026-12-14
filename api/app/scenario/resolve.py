"""Resolved layout for the player (S04): where every text-like element goes, line by line.

The browser never re-flows a text: it draws what this module computed with the validator's
own rules (layout.py, metrics.py, validate._Pass), then re-checks the real boxes.

Bound values are taken with the "static" values of the variables the player uses before
animations exist (S04): the initial values, changed only by `set` actions met so far.

Output (JSON), every rectangle as [x, y, w, h] in virtual pixels:
  {"boards": [{"id", "zones": {zone: rect}}],
   "els": {id: {...}}}            # texts, formulas, lists, ask boxes, notes, axes
A text-like element: {"kind", "board", "step", "box", "px", "lines" | "items" | ...};
"near": {"id", "side", "gap", "vars"} when it is placed next to an element ("vars": the
values of the variables its box was computed with; the player moves the text by as much as
the element's ink moves from there, S05).

Cahier layout (S08d), on top of that:
  {"boards": [], "els": {...},
   "cahier": {"height", "columns": {"text", "figures", "full": [x, w]},
              "camera": [{"step", "beat", "focus": rect, "view": rect}]}}
A figure: {"kind": "figure", "box", "large", "with"}; its drawings (and axes) keep the local
frame of the figure ("in": <figure id>): the player translates them by the figure's box. Texts
are always in notebook coordinates; a block of the text column has "block": "text", a section
title "block": "section" and "section": <step id> (that step of the plan is in progress; it is
checked at the end of the step). "camera": for each beat, the last block written (or struck,
highlighted, pointed at) with the figure that goes with it ("focus"), and the 1600 x 900 view
that shows it above the subtitle band ("view"); a beat that touches nothing keeps the view.
"""

from typing import Any

from . import expr as ex
from .follow import beat_labels
from .layout import (
    ANCHOR_MAX_W,
    ANNEX_X0,
    ASK_LABEL,
    ASK_PAD,
    BLOCK_GAP,
    BOARD_W,
    CAHIER_W,
    CHIP_GAP,
    CHIP_PAD,
    FIGURE_COL,
    FULL_COL,
    LIST_ITEM_GAP,
    MARGE_COL,
    MARGIN,
    NOTE_CORNER,
    NOTE_SKETCH_H,
    NOTE_SKETCH_W,
    PROGRAMME_ID,
    TEXT_COL,
    TEXT_PAD,
    TITLE_SLANT,
    TITLE_TILT,
    VIEW_H,
    VIEW_LEFT,
    VIEW_TOP_ROOM,
    VIEW_ZOOM_OUT,
    WIDE_COL,
    Rect,
    camera_view,
    fit_zoom,
    is_annex,
    overview_view,
    place_near,
    section_view,
    shows,
    zoom_view,
)
from .marks import as_json as mark_json
from .marks import mark_key
from .metrics import (
    SIZES_PX,
    _token_height,
    _token_width,
    bold_words,
    glue,
    line_height,
    plain_width,
    tex_box,
)
from .models import (
    TEXT_TYPES,
    Draw,
    Header,
    Highlight,
    Mark,
    PointAt,
    Question,
    Scenario,
    Section,
    SetVar,
    Strike,
)
from .shapes import LABEL_GAP, LABEL_PX, TICK, AxesMap, nice_ticks
from .timeline import header_env_partial

# Sticky notes: folded sheet in the note corner, unfolded sheet over the board (top right).
NOTE_FOLDED = (176, 80)
NOTE_STACK = 14  # vertical offset between two folded notes of a board
NOTE_W = 560  # width of an unfolded note
NOTE_PAD = 24
NOTE_TITLE = "m"
NOTE_LINES = "s"


def _union(a: Rect, b: Rect) -> Rect:
    x, y = min(a.x, b.x), min(a.y, b.y)
    return Rect(x, y, max(a.right, b.right) - x, max(a.bottom, b.bottom) - y)


def _union_all(rects: list[Rect]) -> Rect:
    out = rects[0]
    for r in rects[1:]:
        out = _union(out, r)
    return out


def _rect(r: Rect) -> list[float]:
    return [round(r.x, 2), round(r.y, 2), round(r.w, 2), round(r.h, 2)]


def _words(text: str) -> list[str]:
    """Words split at spaces; neither $...$ nor {{...}} is ever split (same as metrics)."""
    words, cur, in_tex, depth = [], [], False, 0
    i = 0
    while i < len(text):
        ch = text[i]
        if text.startswith("{{", i):
            depth += 1
        elif text.startswith("}}", i) and depth:
            depth -= 1
            cur.append("}}")
            i += 2
            continue
        if ch == "$" and not depth:
            in_tex = not in_tex
        if ch == " " and not in_tex and not depth:
            if cur:
                words.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
        i += 1
    if cur:
        words.append("".join(cur))
    return bold_words(glue(words))


def wrap(
    text: str, px: float, max_w: float | None, live, bold: bool = False
) -> list[dict[str, Any]]:
    """Lines of a text as metrics.measure_text wraps it once its {{expr}} are at their widest.

    Each line: {"text" (original words, placeholders kept; every word closes its bold marks
    "**...**"), "y" (offset), "h", "w"}.
    """
    words = _words(text) or [""]
    space = plain_width(" ", px)
    lines: list[list[str]] = [[]]
    widths = [0.0]
    for word in words:
        ww = _token_width(live(word), px, bold)
        extra = ww + (space if lines[-1] else 0)
        if max_w is not None and lines[-1] and widths[-1] + extra > max_w:
            lines.append([word])
            widths.append(ww)
        else:
            lines[-1].append(word)
            widths[-1] += extra
    out, y = [], 0.0
    for line, w in zip(lines, widths, strict=True):
        h = max([_token_height(live(word), px) for word in line] or [line_height(px)])
        out.append({"text": " ".join(line), "y": round(y, 2), "h": round(h, 2), "w": round(w, 2)})
        y += h
    return out


def _lines_h(lines: list[dict]) -> float:
    return lines[-1]["y"] + lines[-1]["h"] if lines else 0.0


def note_body(el, live, width: float = NOTE_W) -> dict[str, Any]:
    """Lines of a sticky note in its sheet (`width` wide: NOTE_W, S08n: the `marge` zone in
    cahier) and the sheet's height `h`; `live(px)` gives the widths of the live values."""
    inner = width - 2 * NOTE_PAD
    y = NOTE_PAD
    title = None
    if el.title:
        tpx = SIZES_PX[NOTE_TITLE]
        title = {"px": tpx, "y": y, "lines": wrap(el.title, tpx, inner, live(tpx))}
        y += _lines_h(title["lines"]) + 8
    lpx = SIZES_PX[NOTE_LINES]
    lines = []
    for line in el.lines:
        wrapped = wrap(line, lpx, inner, live(lpx))
        lines.append({"y": round(y, 2), "lines": wrapped})
        y += _lines_h(wrapped)
    sketch = None
    if el.sketch:
        y += 8
        sketch = [round((width - NOTE_SKETCH_W) / 2, 2), round(y, 2)]
        y += NOTE_SKETCH_H
    return {"title": title, "px": lpx, "lines": lines, "sketch": sketch, "h": y + NOTE_PAD}


PROGRAMME_HEAD = "g_prog_t"  # T4: the title « Au programme » that opens the post-it's card


class _Resolver:
    def __init__(self, scenario: Scenario):
        from .validate import _Pass, _Shared  # validator internals: one layout for both

        self.s = scenario
        self.header: Header = scenario.header
        self.p = _Pass(scenario, len(scenario.steps), _Shared())
        self.envs: dict[str, dict[str, float]] = {}
        self._static_envs()

    def _static_envs(self) -> None:
        """Env of each element when drawn: initial values, changed by `set` only."""
        values = {v.name: v.init for v in self.header.vars}

        def beats(beats_):
            for beat in beats_:
                for act in beat.do:
                    if isinstance(act, SetVar):
                        values[act.var] = act.value
                    elif isinstance(act, Draw):
                        self.envs[act.el.id] = header_env_partial(self.header, dict(values))

        for step in self.s.steps:
            beats(step.beats)
            if step.question is not None:
                self.envs[f"ask:{step.id}"] = header_env_partial(self.header, dict(values))
                beats(step.question.solution)

    def live(self, px: float):
        return lambda t: self.p.live(t, px)

    def run(self) -> dict[str, Any]:
        boards = []
        for step, zones in zip(
            (s for s in self.s.steps if s.board is not None), self.p.zones, strict=True
        ):
            boards.append({"id": step.board.id, "zones": {k: _rect(r) for k, r in zones.items()}})
        els: dict[str, Any] = {}
        notes_per_board: dict[int, int] = {}
        for d in sorted(self.p.drawn.values(), key=lambda d: d.order):
            el = d.el
            base = {"board": d.board, "step": self.s.steps[d.step].id, "beat": d.beat}
            if isinstance(el, Question):
                els[d.id] = {**base, **self._ask(d)}
            elif el.type in TEXT_TYPES:
                els[d.id] = {**base, **self._text(d)}
            elif el.type == "note":
                k = notes_per_board.get(d.board, 0)
                notes_per_board[d.board] = k + 1
                els[d.id] = {**base, **self._note(el, k, d.id)}
            elif el.type == "axes":
                els[d.id] = {**base, **self._axes(el)}
            elif el.type == "figure":
                els[d.id] = {
                    **base,
                    "kind": "figure",
                    "box": _rect(self.p.figures[d.id]),
                    "large": el.large,
                    "with": el.with_,
                    **self._glides(d.id),
                }
                if el.shift != (0.0, 0.0):  # S08o: the local origin moved in the figure
                    box = self.p.figures[d.id]
                    els[d.id]["origin"] = [
                        round(box.x + el.shift[0], 2),
                        round(box.y + el.shift[1], 2),
                    ]
            if d.id in self.p.fig_of and d.id in els:
                els[d.id]["in"] = self.p.fig_of[d.id]
            if d.id in self.p.tl.sections and d.id in els:
                els[d.id]["section"] = self.p.tl.sections[d.id]
        out = {"boards": boards, "els": els}
        marks = self._marks()
        if marks:
            out["marks"] = marks
        if self.p.cahier:
            out["cahier"] = {
                "height": round(self.p.height, 2),
                # A2: the board's width, its answer zones included (the camera stays inside)
                "width": round(self.p.width, 2),
                "columns": {
                    "text": list(TEXT_COL),
                    "figures": list(FIGURE_COL),
                    "marge": list(MARGE_COL),
                    "wide": list(WIDE_COL),
                    "full": list(FULL_COL),
                },
                "camera": self._camera(),
                "blocks": self._blocks(els),
            }
            if getattr(self.s.header, "quatre_zones", False):  # T4: the four named zones
                out["cahier"]["zones"] = self._zones()
                out["cahier"]["vierges"] = [
                    {"step": sid, "y": round(y, 2)} for sid, y in self.p.blanks.items()
                ]
            if self.p.annexes:  # S13m: the annex pages, their title from the plan
                titles = {item.id: item.title for item in self.s.header.plan}
                out["cahier"]["annexes"] = [
                    {
                        "step": a["step"],
                        "title": titles.get(a["step"], "Ta question"),
                        # A2: an answer zone right of the notebook, level with what it explains
                        "box": _rect(Rect(ANNEX_X0, a["y"], CAHIER_W, max(a["h"], VIEW_H))),
                        # R18: every mini-step written on this page (the first one included)
                        "steps": list(a.get("steps") or [a["step"]]),
                    }
                    for a in self.p.annexes
                ]
        return out

    def _zones(self) -> dict[str, list[float]]:
        """T4: the four zones as [x, y, w, h] on the notebook: `fil`, `visuel` and `aparte` run
        down the whole notebook; `programme` is the post-it's card (the plan of the header),
        `aparte` starts under it."""
        bottom = max(self.p.height, VIEW_H)
        card = self.p.aside_cards.get(PROGRAMME_HEAD) or self.p.aside_cards.get(PROGRAMME_ID)
        if card is None:  # reserved from the header: its title and one line per step
            items = [x for x in self.s.header.plan if not is_annex(x.id)]
            card = Rect(MARGE_COL[0], MARGIN, MARGE_COL[1], 64.0 + 41.0 * min(8, len(items)))
        top = card.bottom + BLOCK_GAP
        out = {
            "fil": [TEXT_COL[0], 0.0, TEXT_COL[1], bottom],
            "visuel": [FIGURE_COL[0], 0.0, FIGURE_COL[1], bottom],
            "programme": _rect(card),
            "aparte": [MARGE_COL[0], round(top, 2), MARGE_COL[1], round(bottom - top, 2)],
        }
        return {k: [round(v, 2) for v in r] for k, r in out.items()}

    def _marks(self) -> dict[str, Any]:
        """Felt-pen marks (S08g), keyed by marks.mark_key: {"kind", "pieces", "in"?, "spans"?}."""
        out: dict[str, Any] = {}
        for i, label, actions in beat_labels(self.s):
            for act in actions:
                if isinstance(act, Mark) and mark_key(act) not in out:
                    lay = self.p.mark_layout(act, i, label)
                    if lay is not None:
                        out[mark_key(act)] = mark_json(act.do, lay)
        return out

    def _blocks(self, els: dict[str, Any]) -> list[dict[str, Any]]:
        """Every block of the notebook in drawing order, with its whole box (S08e): a text of
        the column (several lines), a section title, an "À toi" box, a figure (its drawings and
        labels inside), a sticky note. For the frame shown on hover and, later, the actions on
        an element (S13)."""
        out = []
        for d in sorted(self.p.drawn.values(), key=lambda d: d.order):
            e = els.get(d.id)
            if e is None or "in" in e:
                continue
            if e["kind"] in ("figure", "ask"):
                kind = e["kind"]
            elif e.get("block") in ("text", "section", "note"):
                kind = e["block"]
            else:
                continue  # a label placed `near` or `center` outside the figures
            box = e["unfolded"] if kind == "note" else e.get("final", e["box"])
            out.append({"id": d.id, "kind": kind, "box": box})
        return out

    def _glides(self, fid: str) -> dict[str, Any]:
        """Where a figure moves to (S08f: glides down; S08f2: into a row, reduced):
        [{"step", "beat", "x", "y", "scale"}], its last place `final` and its last `scale`."""
        glides = self.p.glides.get(fid, [])
        if not glides:
            return {}
        labels = beat_labels(self.s)
        end = len(labels)
        return {
            "glides": [
                {
                    "step": self.s.steps[labels[k][0]].id,
                    "beat": labels[k][1],
                    "x": round(b.x, 2),
                    "y": round(b.y, 2),
                    "scale": round(sc, 4),
                }
                for k, b, sc in glides
            ],
            "final": _rect(self.p.fig_box(fid, end)),
            "scale": round(self.p.fig_scale(fid, end), 4),
        }

    # -- cahier camera --
    def _block(self, el_id: str, k: int) -> Rect | None:
        """Box of the block an element belongs to at beat k: its figure (where it is then), or
        its own text box."""
        p = self.p
        fig = p.fig_of.get(el_id, el_id if el_id in p.figures else None)
        if fig is not None and fig in p.figures:
            return p.fig_box(fig, k)
        if el_id in p.notes:
            return p.notes[el_id]
        d = p.drawn.get(el_id)
        if d is None or not p._is_text(d):
            return None
        return self._box(d)

    def _partner(self, el_id: str, order: int, k: int) -> Rect | None:
        """The figure that goes with a text block (drawn by then), or the text of a figure."""
        p = self.p
        fig = p.fig_of.get(el_id, el_id if el_id in p.figures else None)
        if fig is not None:
            with_ = p.drawn[fig].el.with_
            return p.boxes.get(with_) if with_ else None
        for fid in p.figures:
            if p.drawn[fid].el.with_ == el_id and p.drawn[fid].order <= order:
                return p.fig_box(fid, k)
        return None

    def _camera(self) -> list[dict[str, Any]]:
        """A2: the views of an answer zone are computed in its part of the board."""
        token = VIEW_LEFT.set(0.0)
        try:
            return self._camera_views()
        finally:
            VIEW_LEFT.reset(token)

    def _camera_views(self) -> list[dict[str, Any]]:
        """One view per beat (S08e, S08f, S08f2: "like a teacher"). Figures stay in place and the
        camera goes to see them, then comes back to the text:
        - a beat that writes a block: the block, the figure that goes with it and the figures
          that evolve with it (`figures`) are whole in the view; the other figures the beat is
          about are added when everything fits (zoomed out down to 0.7); else `look`: a view of
          them the player shows first, before going down to write;
        - a beat that writes nothing: the figures it is about (animated, pointed at, drawn in),
          with the text that changes with them if any; one figure alone gets a closer view (up
          to 1.4, "zoom"); a looked-at text alone gets a full-width view;
        - one beat ahead: a view that can also show (zoom >= 0.7) the figures the next beat of
          the same step is about shows them already.
        A full-width view that already shows a text is kept (no move while a text is written).
        The last beat of each section also gives "overview": the step back over the section."""
        p = self.p
        touched: dict[tuple[int, str], list[str]] = {}
        for d in sorted(p.drawn.values(), key=lambda d: d.order):
            touched.setdefault((d.step, d.beat), []).append(d.id)
        labels = beat_labels(self.s)
        out: list[dict[str, Any]] = []
        view: Rect | None = None
        base: Rect | None = None  # last full-width view at zoom 1 (a text comes back to it)
        last = -1  # order of the last element drawn so far
        section: Rect | None = None  # what the current section shows so far
        pages = {a["step"]: a["y"] for a in p.annexes}
        # R18: a mini-step written on the page of another one: that page (where it was left)
        on_page = {s: a["step"] for a in p.annexes for s in a.get("steps") or [a["step"]]}
        left: dict[str, tuple] = {}  # R18: each page's views when it closed
        page: str | None = None  # S13m: the annex page being shown
        saved: tuple | None = None  # the notebook's views when the annex page opened
        for k, (i, label, actions) in enumerate(labels):
            sid = self.s.steps[i].id
            root = on_page.get(sid)
            if root is not None and root != page:  # an annex page opens: its top first
                if saved is None:
                    saved = (view, base, section)
                elif page is not None:
                    left[page] = (view, base, section)
                page, section = root, None
                view = base = Rect(ANNEX_X0, pages[root], CAHIER_W, VIEW_H)
                if root in left:  # R18: written on again: where it was left
                    view, base, section = left[root]
            elif root is None and saved is not None:  # back exactly where it was
                if page is not None:
                    left[page] = (view, base, section)
                (view, base, section), saved, page = saved, None, None
            VIEW_LEFT.set(ANNEX_X0 if page is not None else 0.0)  # A2: that part of the board
            blank = p.blanks.get(sid) if page is None else None
            if blank is not None and (k == 0 or labels[k - 1][0] != i):
                # T4: a blank zone opens: the camera glides to its top (never during a writing:
                # the player waits for the glide before the beat writes)
                view = base = Rect(0.0, max(0.0, blank - VIEW_TOP_ROOM), CAHIER_W, VIEW_H)
            drawn = touched.get((i, label), [])
            queue = iter(drawn)  # one drawn element per draw or section, in action order
            written = [] if actions else list(drawn)  # the "À toi" box of a question
            looked: list[str] = []
            struck: list[str] = []  # R2: lines of a list struck (the « Au programme »)
            for act in actions:
                if isinstance(act, Draw | Section):
                    written.append(next(queue, ""))
                elif isinstance(act, Strike) and act.items is not None:
                    struck += [x for x in act.ids if x in p.drawn]
                elif isinstance(act, Strike):
                    written += act.ids
                elif isinstance(act, Highlight | PointAt) and act.id in p.drawn:
                    looked.append(act.id)
                elif isinstance(act, Mark):  # a felt-pen mark: the camera looks at its target
                    looked += [x for x in (act.pieces or [act.id])[:1] if x in p.drawn]
            written = [x for x in written if x in p.drawn]
            last = max([last] + [p.drawn[x].order for x in written])
            box_of = {f: p.fig_box(f, k) for f in p.about[k]}
            evolve = [f for f in p.evolve[k] if f in box_of]
            ev = [box_of[f] for f in evolve]
            blocks = [x for x in written if x not in p.fig_of]  # blocks of the flow
            if any(isinstance(a, Section) for a in actions):
                section = None
            prev = view
            zoom = False
            look: Rect | None = None
            must: list[str] = []  # figures whole in the view
            if blocks:
                el_id = blocks[-1]
                block = self._block(el_id, k)
                partner = self._partner(el_id, last, k)
                main = _union_all([block] + ev)
                extra = ([partner] if partner is not None else []) + [
                    b for f, b in box_of.items() if f not in evolve
                ]
                whole = _union_all([main] + extra)
                must = evolve
                focus = whole if fit_zoom(whole) >= VIEW_ZOOM_OUT - 1e-6 else main
                if focus is block:
                    view = base = camera_view(block, base)
                else:
                    view = overview_view(focus, main, view)
                far = [b for b in extra if not shows(view, b)]
                if far and not (prev is not None and all(shows(prev, b) for b in far)):
                    look = self._look(far)
                # R2 (test of 10/12, point 30): the old « Au programme » struck far above:
                # the camera shows it being struck first, then comes down to write
                lists = [b for x in struck for b in [self._block(x, k)] if b is not None]
                if lists and look is None and not all(shows(view, b) for b in lists):
                    look = camera_view(_union_all(lists), None)
            else:
                texts = [
                    b
                    for x in looked
                    if x not in p.fig_of and x not in p.figures
                    for b in [self._block(x, k)]
                    if b is not None
                ]
                if evolve:  # a figure animated with a text that changes: both whole
                    changed = [p.boxes[t] for t in p.changing[k] if t in p.boxes][-1:]
                    focus = _union_all(ev + changed)
                    view = overview_view(focus, changed[0] if changed else focus, view)
                    must = evolve
                elif len(box_of) == 1 and not texts:  # the camera goes to see the figure
                    focus = next(iter(box_of.values()))
                    z = zoom_view(focus)
                    zoom = z is not None
                    view = z if z is not None else camera_view(focus, base)
                    must = list(box_of)
                elif box_of:
                    figs = list(box_of.values())
                    focus = _union_all(figs + texts)
                    view = overview_view(focus, figs[-1], view)
                    must = list(box_of)
                elif texts:
                    focus = texts[-1]
                    view = base = camera_view(focus, base)
                elif view is None:
                    continue
                else:  # nothing new: the view stays (zoom included)
                    focus = Rect(*out[-1]["focus"])
            if not zoom and look is None:  # one beat ahead
                add = [b for b in self._ahead(k, labels) if not shows(view, b)]
                cand = _union_all([focus] + add) if add else focus
                if add and fit_zoom(cand) >= VIEW_ZOOM_OUT - 1e-6:
                    view = overview_view(cand, focus, view)
                    focus = cand
            if CAHIER_W / view.w == 1 and view.x == VIEW_LEFT.get():
                base = view
            for b in [self._block(x, k) for x in written] + list(box_of.values()):
                if b is not None:
                    section = b if section is None else _union(section, b)
            entry = {
                "step": self.s.steps[i].id,
                "beat": label,
                "focus": _rect(focus),
                "view": _rect(view),
                **({"zoom": True} if zoom else {}),
                **({"look": _rect(look)} if look is not None else {}),
                **({"block": blocks[-1]} if blocks else {}),
                **({"figures": list(must)} if must else {}),
            }
            out.append(entry)
            ends = k + 1 == len(labels) or any(isinstance(a, Section) for a in labels[k + 1][2])
            if section is not None and ends:
                entry["overview"] = _rect(section_view(section))
        return out

    def _ahead(self, k: int, labels: list) -> list[Rect]:
        """Figures the next beat is about, where they are now, when it follows this one without
        a stop (same step and kind, not the "À toi" box)."""
        if k + 1 >= len(labels):
            return []
        (i, a, _), (j, b, _) = labels[k], labels[k + 1]
        if i != j or a == "question" or a.split("[")[0] != b.split("[")[0]:
            return []
        return [self.p.fig_box(f, k) for f in self.p.about[k + 1] if f in self.p.figures]

    @staticmethod
    def _look(boxes: list[Rect]) -> Rect:
        """A view of figures the camera shows before going down to write (S08f2)."""
        if len(boxes) == 1:
            z = zoom_view(boxes[0])
            if z is not None:
                return z
        u = _union_all(boxes)
        return overview_view(u, boxes[-1])

    # -- boxes --
    def _box(self, d) -> Rect:
        if d.id in self.p.boxes:
            return self.p.boxes[d.id]
        at = d.el.at
        env = self.envs.get(d.id) or header_env_partial(self.header, {})
        if at.box is not None:
            ox, oy = self.p.origin(at.near)  # the box is in the frame of its figure
            bx, by, bw, bh = at.box
            return place_near(Rect(bx + ox, by + oy, bw, bh), at.side, at.gap, self.p.sizes[d.id])
        anchor = self.p.ink(at.near, env, d.step, d.beat)
        if anchor is None or anchor.bbox is None:
            w, h = self.p.sizes[d.id]
            return Rect(0, 0, w, h)
        return place_near(anchor.bbox, at.side, at.gap, self.p.sizes[d.id])

    def _placed(self, d) -> tuple[dict[str, Any], Rect]:
        box = self._box(d)
        out: dict[str, Any] = {"box": _rect(box)}
        at = d.el.at
        if at is None or d.id in self.p.unanchored:  # cahier: a block laid out by the code
            out["block"] = "section" if d.id in self.p.tl.sections else "text"
            if d.id in self.p.aside_cards:  # the card of an aside block (S08i), drawn by its first
                out["aside"] = _rect(self.p.aside_cards[d.id])
        elif hasattr(at, "center"):
            out["center"] = True
        elif hasattr(at, "near"):
            env = self.envs.get(d.id) or {}
            names = [v.name for v in self.header.vars]
            out["near"] = {
                "id": at.near,
                "side": at.side,
                "gap": at.gap,
                "vars": {n: env[n] for n in names if n in env},
            }
        else:
            out["zone"] = at.zone
            if at.zone == "title":
                out["tilt"] = [TITLE_TILT, TITLE_SLANT]
        return out, box

    def _text(self, d) -> dict[str, Any]:
        with self.p.measure(d):  # S08n: a block of the notebook with the student's font
            return self._text_in(d)

    def _text_in(self, d) -> dict[str, Any]:
        el = d.el
        px = self.p.px(d)
        out, box = self._placed(d)
        out.update(kind=el.type, px=px)
        max_w = (ANCHOR_MAX_W if "near" in out else self._zone_w(d)) - 2 * TEXT_PAD
        live = self.live(px)
        bold = getattr(el, "bold", False)
        if bold:
            out["bold"] = True
        if el.type == "text":
            out["lines"] = wrap(el.text, px, max_w, live, bold)
        elif el.type == "math":
            w, h = tex_box(live(el.tex), px, True)
            out["tex"] = {"w": round(w, 2), "h": round(h, 2)}
        else:
            mark = f"{el.start + len(el.items) - 1}. " if el.ordered else "• "
            indent = plain_width(mark, px)
            items, y = [], 0.0
            for i, item in enumerate(el.items):
                lines = wrap(item, px, max_w - indent, live, bold)
                items.append(
                    {
                        "mark": f"{el.start + i}." if el.ordered else "•",
                        "y": round(y, 2),
                        "lines": lines,
                    }
                )
                y += _lines_h(lines) + LIST_ITEM_GAP * px
            out["indent"] = round(indent, 2)
            out["items"] = items
        return out

    def _zone_w(self, d) -> float:
        return self.p.text_width(d)

    def _ask(self, d) -> dict[str, Any]:
        with self.p.measure(d):  # S08n: a block of the notebook with the student's font
            return self._ask_in(d)

    def _ask_in(self, d) -> dict[str, Any]:
        q = d.el
        out, box = self._placed(d)
        px = self.p.px(d, "m")
        label_px = self.p.px(d, "s")
        max_w = ANCHOR_MAX_W if "near" in out else self._zone_w(d)
        width = max_w - 2 * TEXT_PAD - 2 * ASK_PAD
        live = self.live(px)
        x0 = TEXT_PAD + ASK_PAD
        y = TEXT_PAD + ASK_PAD
        label = {"text": ASK_LABEL, "x": x0, "y": y, "px": label_px, "h": line_height(label_px)}
        y += line_height(label_px)
        ask = wrap(q.ask, px, width, live)
        ask_y = y
        y += _lines_h(ask)
        chips = []
        rows, row_w = 0, 0.0
        lh = line_height(px)
        for i, choice in enumerate(q.choices or []):
            text = f"{chr(65 + i)}. {choice}"
            lines = wrap(text, px, width - CHIP_PAD, live)
            cw = max(line["w"] for line in lines) + CHIP_PAD
            if len(lines) > 1:
                cx, row = 0.0, rows
                rows, row_w = rows + len(lines), width
            elif rows == 0 or row_w + CHIP_GAP + cw > width:
                cx, row = 0.0, rows
                rows, row_w = rows + 1, cw
            else:
                cx, row = row_w + CHIP_GAP, rows - 1
                row_w += CHIP_GAP + cw
            chips.append(
                {
                    "index": i,
                    "x": round(x0 + cx, 2),
                    "y": round(y + row * (lh + CHIP_GAP), 2),
                    "w": round(cw, 2),
                    "h": round(len(lines) * lh, 2),
                    "lines": lines,
                }
            )
        out.update(
            kind="ask", px=px, label=label, ask={"x": x0, "y": ask_y, "lines": ask}, chips=chips
        )
        return out

    def _note(self, el, k: int, el_id: str = "") -> dict[str, Any]:
        fw, fh = NOTE_FOLDED
        folded = Rect(NOTE_CORNER.right - MARGIN - fw, 16 + k * NOTE_STACK, fw, fh)
        cahier = self.p.notes.get(el_id)  # cahier: laid out in its zone, never folded
        body = note_body(el, self.live, cahier.w if cahier is not None else NOTE_W)
        unfolded = Rect(BOARD_W - MARGIN - NOTE_W, MARGIN, NOTE_W, body.pop("h"))
        out: dict[str, Any] = {"kind": "note"}
        if cahier is not None:
            folded = unfolded = cahier
            out["block"] = "note"
        return {**out, "folded": _rect(folded), "unfolded": _rect(unfolded), **body}

    def _axes(self, ax) -> dict[str, Any]:
        lang = self.header.lang
        m = AxesMap(ax)
        lh = line_height(LABEL_PX)
        x0, y0, x1, y1 = ax.x, ax.y + ax.h, ax.x + ax.w, ax.y
        xt, yt = [], []
        if ax.ticks:
            for u in nice_ticks(*ax.xr):
                x, _ = m(u, ax.yr[0])
                xt.append({"at": round(x, 2), "label": ex.format_value(u, None, lang)})
            for v in nice_ticks(*ax.yr):
                _, y = m(ax.xr[0], v)
                yt.append({"at": round(y, 2), "label": ex.format_value(v, None, lang)})
        below = y0 + LABEL_GAP + (lh if ax.ticks else 0) + lh / 2
        return {
            "kind": "axes",
            "px": LABEL_PX,
            "tick": TICK,
            # label anchors: x labels centred at (at, xticks_y), y labels right-aligned
            "xticks_y": round(y0 + LABEL_GAP + lh / 2, 2),
            "yticks_x": round(x0 - LABEL_GAP - TICK, 2),
            "xticks": xt,
            "yticks": yt,
            "xlabel": [round(x1, 2), round(below, 2)] if ax.xlabel else None,
            "ylabel": [round(x0 + LABEL_GAP, 2), round(y1 - LABEL_GAP - lh / 2, 2)]
            if ax.ylabel
            else None,
        }


def resolve_layout(scenario: Scenario) -> dict[str, Any]:
    """Resolved layout of a structurally valid (and preferably fixed) scenario."""
    return _Resolver(scenario).run()


def font_metrics() -> dict[str, Any]:
    """Vertical metrics of the board fonts, in em, so the player puts baselines where the
    validator measured the lines (line height: the tallest font)."""
    from fontTools.ttLib import TTFont

    from .metrics import FONT_FILES, FONTS_DIR, _fonts

    fonts = {}
    for name in FONT_FILES:
        font = TTFont(FONTS_DIR / name, lazy=True)
        upem = font["head"].unitsPerEm
        hhea = font["hhea"]
        fonts[name.split("-")[0]] = {
            "ascent": round(hhea.ascent / upem, 4),
            "descent": round(-hhea.descent / upem, 4),
        }
        font.close()
    return {"line": round(_fonts().line, 4), "fonts": fonts}
