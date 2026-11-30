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
"""

from typing import Any

from . import expr as ex
from .layout import (
    ANCHOR_MAX_W,
    ASK_LABEL,
    ASK_PAD,
    BOARD_W,
    CHIP_GAP,
    CHIP_PAD,
    LIST_ITEM_GAP,
    MARGIN,
    NOTE_CORNER,
    NOTE_SKETCH_H,
    NOTE_SKETCH_W,
    TEXT_PAD,
    TITLE_SLANT,
    TITLE_TILT,
    Rect,
    place_near,
)
from .metrics import (
    SIZES_PX,
    _token_height,
    _token_width,
    glue,
    line_height,
    plain_width,
    tex_box,
)
from .models import TEXT_TYPES, Draw, Header, Question, Scenario, SetVar
from .shapes import LABEL_GAP, LABEL_PX, TICK, AxesMap, nice_ticks
from .timeline import header_env

# Sticky notes: folded sheet in the note corner, unfolded sheet over the board (top right).
NOTE_FOLDED = (176, 80)
NOTE_STACK = 14  # vertical offset between two folded notes of a board
NOTE_W = 560  # width of an unfolded note
NOTE_PAD = 24
NOTE_TITLE = "m"
NOTE_LINES = "s"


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
    return glue(words)


def wrap(text: str, px: float, max_w: float | None, live) -> list[dict[str, Any]]:
    """Lines of a text as metrics.measure_text wraps it once its {{expr}} are at their widest.

    Each line: {"text" (original words, placeholders kept), "y" (offset), "h", "w"}.
    """
    words = _words(text) or [""]
    space = plain_width(" ", px)
    lines: list[list[str]] = [[]]
    widths = [0.0]
    for word in words:
        ww = _token_width(live(word), px)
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
                        self.envs[act.el.id] = header_env(self.header, dict(values))

        for step in self.s.steps:
            beats(step.beats)
            if step.question is not None:
                self.envs[f"ask:{step.id}"] = header_env(self.header, dict(values))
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
                els[d.id] = {**base, **self._note(el, k)}
            elif el.type == "axes":
                els[d.id] = {**base, **self._axes(el)}
        return {"boards": boards, "els": els}

    # -- boxes --
    def _box(self, d) -> Rect:
        if d.id in self.p.boxes:
            return self.p.boxes[d.id]
        at = d.el.at
        env = self.envs.get(d.id) or header_env(self.header, {})
        if at.box is not None:
            return place_near(Rect(*at.box), at.side, at.gap, self.p.sizes[d.id])
        anchor = self.p.ink(at.near, env, d.step, d.beat)
        if anchor is None or anchor.bbox is None:
            w, h = self.p.sizes[d.id]
            return Rect(0, 0, w, h)
        return place_near(anchor.bbox, at.side, at.gap, self.p.sizes[d.id])

    def _placed(self, d) -> tuple[dict[str, Any], Rect]:
        box = self._box(d)
        out: dict[str, Any] = {"box": _rect(box)}
        at = d.el.at
        if hasattr(at, "center"):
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
        el = d.el
        px = SIZES_PX[el.size]
        out, box = self._placed(d)
        out.update(kind=el.type, px=px)
        max_w = (ANCHOR_MAX_W if "near" in out else self._zone_w(d)) - 2 * TEXT_PAD
        live = self.live(px)
        if el.type == "text":
            out["lines"] = wrap(el.text, px, max_w, live)
        elif el.type == "math":
            w, h = tex_box(live(el.tex), px, True)
            out["tex"] = {"w": round(w, 2), "h": round(h, 2)}
        else:
            mark = f"{len(el.items)}. " if el.ordered else "• "
            indent = plain_width(mark, px)
            items, y = [], 0.0
            for i, item in enumerate(el.items):
                lines = wrap(item, px, max_w - indent, live)
                items.append(
                    {"mark": f"{i + 1}." if el.ordered else "•", "y": round(y, 2), "lines": lines}
                )
                y += _lines_h(lines) + LIST_ITEM_GAP * px
            out["indent"] = round(indent, 2)
            out["items"] = items
        return out

    def _zone_w(self, d) -> float:
        if hasattr(d.el.at, "center"):
            return d.el.at.w
        return self.p.zones[d.board][d.el.at.zone].w

    def _ask(self, d) -> dict[str, Any]:
        q = d.el
        out, box = self._placed(d)
        px = SIZES_PX["m"]
        label_px = SIZES_PX["s"]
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

    def _note(self, el, k: int) -> dict[str, Any]:
        fw, fh = NOTE_FOLDED
        folded = Rect(NOTE_CORNER.right - MARGIN - fw, 16 + k * NOTE_STACK, fw, fh)
        inner = NOTE_W - 2 * NOTE_PAD
        y = NOTE_PAD
        title = None
        if el.title:
            tpx = SIZES_PX[NOTE_TITLE]
            title = {"px": tpx, "y": y, "lines": wrap(el.title, tpx, inner, self.live(tpx))}
            y += _lines_h(title["lines"]) + 8
        lpx = SIZES_PX[NOTE_LINES]
        lines = []
        for line in el.lines:
            wrapped = wrap(line, lpx, inner, self.live(lpx))
            lines.append({"y": round(y, 2), "lines": wrapped})
            y += _lines_h(wrapped)
        sketch = None
        if el.sketch:
            y += 8
            sketch = [round((NOTE_W - NOTE_SKETCH_W) / 2, 2), round(y, 2)]
            y += NOTE_SKETCH_H
        h = y + NOTE_PAD
        unfolded = Rect(BOARD_W - MARGIN - NOTE_W, MARGIN, NOTE_W, h)
        return {
            "kind": "note",
            "folded": _rect(folded),
            "unfolded": _rect(unfolded),
            "title": title,
            "px": lpx,
            "lines": lines,
            "sketch": sketch,
        }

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
