"""R5 (essai du 10/12, point 46): a step refused only for its layout is kept without the
elements at fault, never a failed lesson.

The code repairs what it can first (`validate.py`: labels moved, figures grown, overlaps of
drawings declared). When a step is still refused only for placement errors (`overlap`,
`out_of_figure`...) or for a structure error (`schema`) that touches one element of a figure,
those elements are left out of the step: a drawing, a label of a drawing, a figure item, or
the whole figure when leaving its elements out is not enough. What is said and the texts of
the text column stay (never left out: a text block, a formula, the question). Each element
left out is told (`dropped`): journal of the lesson and `/cout`.
"""

import copy
import re
from dataclasses import dataclass, field
from typing import Any

from .models import Header, Step
from .report import Problem
from .slips import REF_KEYS
from .validate import Report, validate_step

# placement errors: the step is right, its drawings do not find their place
PLACEMENT = frozenset(
    {"overlap", "out_of_figure", "out_of_board", "reserved", "zone_overflow", "column", "mark"}
)
# T4 (DECISIONS 11/12, 12 h 45): refused again after the new request to the model, the code
# leaves out the element at fault (the second occurrence, the bare graph): never asked first
T4_LAST = frozenset({"duplicate", "axes"})
TEXT_TYPES = ("text", "math", "list")
ROUNDS = 6
ELEMENTS_MAX = 6  # more elements of a figure at fault: the figure goes
_PATH_ID = r"\{([a-z][a-z0-9_]{0,31})\}"


@dataclass
class Gutted:
    """D2: the step as it was before R11 took its damaged figures out whole (validated, the
    figures half drawn), with what was left out until then: the figures may be drawn again."""

    step: dict
    figures: list[str]
    dropped: list[str]
    whole: list[str]
    said: list[str]


@dataclass
class Kept:
    """A step kept without some of its elements."""

    report: Report
    dropped: list[str] = field(default_factory=list)  # ids left out, in order
    figures: list[str] = field(default_factory=list)  # whole figures left out
    reasons: list[Problem] = field(default_factory=list)  # the errors that made them go
    said: list[str] = field(default_factory=list)  # V1: sentences cut from what is said
    gutted: Gutted | None = None  # D2: before the damaged figures went whole
    why: dict[str, str] = field(default_factory=dict)  # T4: id -> `duplicate` or `axes`
    animated: set[str] = field(default_factory=set)  # M1: ids bound to `vars` / `defs`

    def lines(self) -> list[str]:
        """One line per element left out, for the journal (M1: `[animated]` after an element
        bound to a variable, or a figure holding one)."""
        mark = {i: " [animated]" for i in self.animated}
        out = [f"figure {f!r} left out{mark.get(f, '')}" for f in self.figures]
        out += [
            f"{i!r} left out" + (f" ({self.why[i]})" if i in self.why else "") + mark.get(i, "")
            for i in self.dropped
            if i not in self.figures
        ]
        out += [f"sentence cut: {t!r}" for t in self.said]
        return out


# --- the elements of a raw step ---------------------------------------------------------


@dataclass
class _Def:
    el: dict
    parent: str | None  # the figure or group holding it (items), else None
    container: list
    action: dict | None  # the `draw` action that writes it (None for an item)


def _actions(step: dict) -> list[list]:
    """The lists of actions of a step (its beats and the beats of its solution)."""
    beats = list(step.get("beats") or [])
    question = step.get("question")
    if isinstance(question, dict):
        beats += list(question.get("solution") or [])
    return [b["do"] for b in beats if isinstance(b, dict) and isinstance(b.get("do"), list)]


def _items(el: dict, parent: str, out: dict[str, _Def]) -> None:
    items = el.get("items")
    if el.get("type") not in ("figure", "group") or not isinstance(items, list):
        return
    for item in items:
        if isinstance(item, dict) and isinstance(item.get("id"), str):
            out.setdefault(item["id"], _Def(item, parent, items, None))
            _items(item, item["id"], out)


def definitions(step: dict) -> dict[str, _Def]:
    """Element id -> its definition in the raw step."""
    out: dict[str, _Def] = {}
    for acts in _actions(step):
        for act in acts:
            el = act.get("el") if isinstance(act, dict) else None
            if act.get("do") == "draw" and isinstance(el, dict) and isinstance(el.get("id"), str):
                out.setdefault(el["id"], _Def(el, None, acts, act))
                _items(el, el["id"], out)
    return out


def _base(ref: Any) -> str:
    return ref.split(".", 1)[0] if isinstance(ref, str) else ""


def figure_of(defs: dict[str, _Def], el_id: str, seen: frozenset = frozenset()) -> str | None:
    """The figure an element is drawn in (an item, `in`, or a label near a drawing of it)."""
    d = defs.get(el_id)
    if d is None or el_id in seen:
        return None
    seen = seen | {el_id}
    if d.el.get("type") == "figure":
        return el_id
    if d.parent is not None:
        return figure_of(defs, d.parent, seen)
    if isinstance(d.el.get("in"), str):
        return figure_of(defs, d.el["in"], seen) or None
    at = d.el.get("at")
    if isinstance(at, dict) and isinstance(at.get("near"), str):
        return figure_of(defs, _base(at["near"]), seen)
    return None


def droppable(defs: dict[str, _Def], el_id: str) -> bool:
    """An element the code may leave out: a drawing, a figure, or a label (a text placed near
    an element or on a point); never a text of the text column or of a zone."""
    d = defs.get(el_id)
    if d is None:
        return False
    el = d.el
    if el.get("type") in TEXT_TYPES:
        at = el.get("at")
        return isinstance(at, dict) and ("near" in at or "center" in at)
    return el.get("type") != "note"


# --- which elements are at fault --------------------------------------------------------


def _schema_target(defs: dict[str, _Def], problem: Problem, step_id: str) -> str | None:
    """The element of a figure a structure error is about (the last one named in its path)."""
    path = problem.msg.split(": ", 1)[0]
    for el_id in reversed(re.findall(_PATH_ID, path)):
        if el_id == step_id:
            continue
        if el_id in defs and droppable(defs, el_id) and figure_of(defs, el_id) is not None:
            return el_id
        return None  # the innermost element named is not a figure element
    return None


def targets(
    step: dict, errors: list[Problem], t4: bool = False, why: dict[str, str] | None = None
) -> list[str] | None:
    """The elements to leave out for `errors`; None when one error is not of that kind (an
    error of content, or a placement error of a text of the column). `t4`: a `duplicate` or
    an `axes` refusal names its element (the second occurrence, the bare graph), told in `why`."""
    defs = definitions(step)
    sid = step.get("id") if isinstance(step.get("id"), str) else ""
    out: list[str] = []
    for problem in errors:
        if problem.type in T4_LAST:
            el_id = problem.ids[0] if t4 and problem.ids else None
            if el_id is None or el_id not in defs:
                return None
            if why is not None:
                why.setdefault(el_id, problem.type)
            out.append(el_id)
            continue
        if problem.type == "schema":
            got = _schema_target(defs, problem, sid)
            if got is None:
                return None
            out.append(got)
            continue
        if problem.type not in PLACEMENT:
            return None
        ids = [i for i in problem.ids if droppable(defs, i)]
        if not ids:
            return None
        # the label rather than the drawing, else the one drawn last
        order = list(defs)
        labels = [i for i in ids if defs[i].el.get("type") in TEXT_TYPES]
        pick = labels or ids
        out.append(max(pick, key=order.index))
    return list(dict.fromkeys(out))


# --- leaving elements out ---------------------------------------------------------------


def _refs(node: Any) -> list[str]:
    """The element ids an action or an element refers to (not its own id)."""
    out: list[str] = []
    if isinstance(node, dict):
        for key, v in node.items():
            if key == "id" and isinstance(node.get("type"), str):
                continue
            if key in REF_KEYS and isinstance(v, str):
                out.append(_base(v))
            elif key in REF_KEYS and isinstance(v, list):
                out += [_base(x) for x in v if isinstance(x, str)]
            elif key == "at" and isinstance(v, dict) and isinstance(v.get("near"), str):
                out.append(_base(v["near"]))
            elif key in ("points_to",) and isinstance(v, str):
                out.append(v)
            elif key not in ("items", "el"):
                out += _refs(v)
    elif isinstance(node, list):
        for v in node:
            out += _refs(v)
    return out


def _closure(defs: dict[str, _Def], ids: set[str]) -> set[str]:
    """`ids` and every element that hangs on them (items, labels near them, lines from them)."""
    gone = set(ids)
    changed = True
    while changed:
        changed = False
        for el_id, d in defs.items():
            if el_id in gone:
                continue
            hangs = d.parent in gone or any(r in gone for r in _refs(d.el))
            if d.el.get("type") == "figure":  # a figure only refers to its text (`with`)
                hangs = False
            if hangs:
                gone.add(el_id)
                changed = True
    return gone


def leave_out(step: dict, ids: set[str], said: list[str] | None = None) -> list[str]:
    """Leave `ids` out of the raw step (in place) with what hangs on them; the ids left out.
    Gestures towards them go too (or lose them, for a list of ids). V1: the sentences said
    that cite an element left out are cut (`trim_says`; the sentences cut go to `said`)."""
    defs = definitions(step)
    gone = _closure(defs, {i for i in ids if i in defs})
    touched = _touched_beats(step, gone)
    removed = {i: defs[i].el for i in gone}
    for el_id in gone:
        d = defs[el_id]
        if d.action is not None:
            d.container[:] = [a for a in d.container if a is not d.action]
        else:
            d.container[:] = [x for x in d.container if x is not d.el]
    for acts in _actions(step):
        keep = []
        for act in acts:
            if not isinstance(act, dict) or act.get("do") == "draw":
                if isinstance(act, dict) and isinstance(act.get("el"), dict):
                    el = act["el"]
                    if el.get("type") == "figure" and _base(el.get("with")) in gone:
                        el.pop("with", None)
                keep.append(act)
                continue
            if isinstance(act.get("ids"), list):
                act["ids"] = [x for x in act["ids"] if _base(x) not in gone]
                if not act["ids"]:
                    continue
            if any(r in gone for r in _refs(act)):
                continue
            keep.append(act)
        acts[:] = keep
    overlaps = step.get("overlaps")
    if isinstance(overlaps, list):
        step["overlaps"] = [
            o
            for o in overlaps
            if not (isinstance(o, dict) and any(_base(x) in gone for x in o.get("ids") or []))
        ]
    question = step.get("question")
    if isinstance(question, dict):
        at = question.get("at")
        if isinstance(at, dict) and _base(at.get("near")) in gone:
            question.pop("at", None)
    # a group or a figure emptied by the removal goes too (a group needs one item)
    empty = [
        i
        for i, d in definitions(step).items()
        if d.el.get("type") == "group" and not d.el.get("items")
    ]
    order = [i for i in defs if i in gone]
    cut = trim_says(step, removed, touched)
    if said is not None:
        said += cut
    if empty:
        order += leave_out(step, set(empty), said)
    return order


# --- V1: a sentence that cites an element left out ---------------------------------------

_pattern = re.compile  # patterns only (no Python evaluation anywhere)

# the words a tutor uses for a drawing of each kind (« regarde la flèche »)
NOUNS: dict[str, tuple[str, ...]] = {
    "arrow": ("flèche", "flèches", "vecteur", "vecteurs"),
    "line": ("droite", "droites", "segment", "segments", "trait", "traits", "ligne"),
    "circle": ("cercle", "cercles", "disque", "rond"),
    "ellipse": ("ellipse", "ovale"),
    "rect": ("rectangle", "rectangles", "boîte"),
    "polygon": ("triangle", "triangles", "polygone", "losange", "trapèze"),
    "point": ("point", "points"),
    "axes": ("axe", "axes", "repère", "graphique"),
    "curve": ("courbe", "courbes", "graphe"),
    "path": ("tracé", "chemin", "courbe"),
    "brace": ("accolade",),
    "dimension": ("cote",),
    "arc": ("arc",),
    "waves": ("onde", "ondes", "vague", "vagues"),
    "tree": ("arbre",),
    "flow": ("schéma",),
    "timeline": ("frise",),
    "figure": ("figure", "schéma", "dessin"),
}
_DET = r"(?:la|le|les|l'|l’|cette|ce|cet|ces|notre|ta|ton|tes|du|des|au|aux)"
# a sentence that shows something on the board, only in a beat that lost an element
_DEICTIC = _pattern(r"\b(?:regarde[rz]?|vois|voyez|observe[rz]?|ici|voilà|voici|juste là)\b", re.I)
_SENTENCE = _pattern(r"(?<=[.!?…])\s+")
# R11: what a beat says when every sentence of it was about a figure left out whole
WITHOUT_FIGURE = "Je te l'explique simplement, sans dessin."


def _drawn_and_aimed(acts: list) -> set[str]:
    """The ids a list of actions draws (with the items of its figures) or points at."""
    out: set[str] = set()
    for act in acts:
        if not isinstance(act, dict):
            continue
        el = act.get("el")
        if act.get("do") == "draw" and isinstance(el, dict):
            if isinstance(el.get("id"), str):
                out.add(el["id"])
            nested: dict[str, _Def] = {}
            _items(el, str(el.get("id", "")), nested)
            out |= set(nested)
        else:
            out |= set(_refs(act))
            ids = act.get("ids")
            if isinstance(ids, list):
                out |= {_base(x) for x in ids if isinstance(x, str)}
    return out


def _beats(step: dict) -> list[dict]:
    beats = [b for b in step.get("beats") or [] if isinstance(b, dict)]
    question = step.get("question")
    if isinstance(question, dict):
        beats += [b for b in question.get("solution") or [] if isinstance(b, dict)]
    return beats


def _touched_beats(step: dict, gone: set[str]) -> list[int]:
    """The beats (rank in `_beats`) that draw or point at an element of `gone`."""
    return [
        i
        for i, beat in enumerate(_beats(step))
        if isinstance(beat.get("do"), list) and _drawn_and_aimed(beat["do"]) & gone
    ]


def _label_text(el: dict) -> str:
    """The words of a label left out (« vitesse v », « F_1 »), '' when too short or a formula."""
    text = el.get("text") if isinstance(el.get("text"), str) else ""
    text = re.sub(r"\*+", "", text).strip()
    if "\\" in text or "$" in text or len(text) < 3 or not re.search(r"[A-Za-zÀ-ÿ]{3}", text):
        return ""
    return text


_LABEL_WORD = _pattern(r"[^\W\d_]{4,}")
# words of a label too common to name it (« sur les groupes » names nothing alone)
_LABEL_COMMON = frozenset(
    "avec dans pour sans sous entre chaque tous toutes leur leurs elle elles nous vous plus "
    "moins tres donc puis alors etape valeur".split()
)


def _label_words(text: str) -> set[str]:
    """Q3: the content words of a label (4 letters or more, accents kept)."""
    return {w.casefold() for w in _LABEL_WORD.findall(text)} - _LABEL_COMMON


def _cites(sentence: str, nouns: set[str], labels: list[str], deictic: bool) -> bool:
    low = sentence.casefold()
    for noun in nouns:
        # « du point de vue », « à la ligne »: not a drawing
        if re.search(
            rf"\b{_DET}\s*(?:\w+\s+)?{re.escape(noun)}\b(?! de vue)", low
        ) and not re.search(rf"\bà la {re.escape(noun)}\b", low):
            return True
    if any(re.search(rf"(?<!\w){re.escape(t.casefold())}(?!\w)", low) for t in labels):
        return True
    # Q3 (info-sup-sql s7 of 12/12): « 4. HAVING : sur les groupes » left out, « HAVING agit
    # sur les groupes » said: every content word of the label (2 at least) in the sentence
    said = _label_words(sentence)
    for t in labels:
        words = _label_words(t)
        if len(words) >= 2 and words <= said:
            return True
    return deictic and _DEICTIC.search(sentence) is not None


def trim_says(step: dict, removed: dict[str, dict], touched: list[int]) -> list[str]:
    """V1 (DECISIONS 10/12 17 h 50): a sentence said that cites an element left out
    (« regarde la flèche ») is cut by the code, never a call. A sentence cites it when it
    names its kind (« la flèche ») while no drawing of that kind stays in the step, or the
    words of its label; in a beat that drew or pointed at it, a sentence that shows
    (« regarde », « ici ») too. What is said is never emptied: a beat whose every sentence
    cites it keeps its first one. The sentences cut, for the journal. Q11 (bench Haiku of
    14/12, cuve s5: the intuition « La surface de l'eau est large… » cut with its text): when
    only texts are left out, nothing said is cut (what is said but no longer written is
    judged by the concordance of Q8, never cut)."""
    if not removed:
        return []
    if all(el.get("type") in TEXT_TYPES for el in removed.values()):
        return []  # Q11: a text left out alone never cuts what is said (Q8 judges it)
    figure = any(el.get("type") == "figure" for el in removed.values())
    kept_types = {d.el.get("type") for d in definitions(step).values()}
    nouns: set[str] = set()
    for el in removed.values():
        for noun in NOUNS.get(str(el.get("type")), ()):
            if not any(noun in NOUNS.get(str(t), ()) for t in kept_types):
                nouns.add(noun)
    labels = [
        t for el in removed.values() if el.get("type") in TEXT_TYPES if (t := _label_text(el))
    ]
    cut: list[str] = []
    gone: list[int] = []  # Q3: beats with nothing left to say, taken out after the loop
    for i, beat in enumerate(_beats(step)):
        say = beat.get("say")
        if not isinstance(say, str) or not say.strip():
            continue
        parts = [p for p in _SENTENCE.split(say.strip()) if p]
        keep = [p for p in parts if not _cites(p, nouns, labels, i in touched)]
        if len(keep) == len(parts):
            continue
        if not keep and figure and i > 0:  # R11, Q3: a figure gone whole: its beat goes too
            cut += parts
            gone.append(i)
            continue
        if not keep:  # never an empty first beat: its first sentence stays
            keep = parts[:1]
        cut += [p for p in parts if p not in keep]
        beat["say"] = " ".join(keep)
    _without_beats(step, [_beats(step)[i] for i in gone])
    return cut


def _without_beats(step: dict, gone: list[dict]) -> None:
    """Q3 (bench of 12/12: « Je te l'explique simplement, sans dessin. » left alone): the beats
    that only spoke of a figure left out go, their actions joined to the beat before; a list
    of beats is never emptied (the last one says `WITHOUT_FIGURE`)."""
    question = step.get("question")
    lists = [step.get("beats")]
    if isinstance(question, dict):
        lists.append(question.get("solution"))
    for beats in lists:
        if not isinstance(beats, list):
            continue
        for beat in [b for b in beats if any(b is g for g in gone)]:
            k = next(n for n, b in enumerate(beats) if b is beat)
            if len(beats) < 2:
                beat["say"] = WITHOUT_FIGURE
                continue
            acts = beat.get("do") or []
            other = beats[k - 1] if k > 0 else beats[k + 1]
            other["do"] = (
                [*(other.get("do") or []), *acts]
                if k > 0
                else [
                    *acts,
                    *(other.get("do") or []),
                ]
            )
            del beats[k]


# --- the last resort --------------------------------------------------------------------


def _dump(step: Step) -> dict:
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def _animated(defs: dict[str, _Def], header: Header) -> set[str]:
    """M1: the elements whose geometry uses a name of `vars` or `defs`, and their figures."""
    from app.generation.visuel import bound_names

    names = {v.name for v in header.vars or []} | {d.name for d in header.defs or []}
    out = {i for i, d in defs.items() if bound_names(d.el) & names}
    return out | {f for i in out if (f := figure_of(defs, i)) is not None}


def keep_without(
    raw: Any,
    header: Header,
    previous: list[Step],
    report: Report,
    *,
    figures: bool = True,
    max_elements: int | None = None,
    t4: bool = False,
) -> Kept | None:
    """The step of `report` (refused) kept without the elements at fault, validated again;
    None when an error is not a placement error (or a structure error of a figure element),
    or when the step is still refused. `figures`: a whole figure may go when its elements
    are not enough; `max_elements`: at most so many elements left out (figures excepted);
    `t4`: a `duplicate` or `axes` refusal is a last resort too (after the new request)."""
    if report.ok or not isinstance(raw, dict):
        return None
    # geometry: the step as the code fixed it (the ids of the errors are its ids)
    step = _dump(report.step) if report.step is not None else copy.deepcopy(raw)
    dropped: list[str] = []
    whole: list[str] = []
    reasons: list[Problem] = []
    said: list[str] = []
    errors = list(report.errors)
    first = definitions(step)  # R11: the elements as they were, before any removal
    linked = _animated(first, header)  # M1: measured by the visual bench
    why: dict[str, str] = {}  # T4: the elements left out for `duplicate` or `axes`
    for _ in range(ROUNDS):
        aim = targets(step, errors, t4, why)
        if not aim:
            return None
        reasons += [e for e in errors if e not in reasons]
        defs = definitions(step)
        tried = copy.deepcopy(step)
        cut: list[str] = []
        gone = leave_out(tried, set(aim), cut)
        again = validate_step(tried, header, previous)
        stuck = not again.ok and (
            targets(tried, again.errors, t4) is None or len(dropped) + len(gone) > ELEMENTS_MAX
        )
        if stuck:  # leaving the elements out is not enough: their whole figures
            figs = {f for i in aim if (f := figure_of(defs, i)) is not None}
            if not figs or not figures:
                return None
            tried = copy.deepcopy(step)
            cut = []
            gone = leave_out(tried, figs, cut)
            again = validate_step(tried, header, previous)
        whole += [i for i in gone if defs[i].el.get("type") == "figure" and i not in whole]
        if not figures and whole:
            return None
        dropped += [i for i in gone if i not in dropped]
        said += cut
        if max_elements is not None and len(dropped) > max_elements:
            return None
        if again.ok:
            broken = broken_figures(first, dropped, _dump(again.step))
            if broken:  # R11: never a figure gutted, never an arrow toward nothing
                figs = [f for f in broken if f in first and first[f].el.get("type") == "figure"]
                if figs and not figures:
                    return None
                tried = _dump(again.step)
                gutted = None
                if figs:  # D2: the figures may be drawn again (the lone arrows still go)
                    g_step, g_said = copy.deepcopy(tried), list(said)
                    g_gone = leave_out(g_step, {b for b in broken if b not in figs}, g_said)
                    g_dropped = dropped + [i for i in g_gone if i not in dropped]
                    gutted = Gutted(g_step, figs, g_dropped, list(whole), g_said)
                cut = []
                gone = leave_out(tried, set(broken), cut)
                again = validate_step(tried, header, previous)
                if not again.ok:
                    return None
                whole += [f for f in figs if f not in whole]
                dropped += [i for i in gone if i not in dropped]
                said += cut
                if max_elements is not None and not figs and len(dropped) > max_elements:
                    return None
                return Kept(again, dropped, whole, reasons, said, gutted, why, linked)
            return Kept(again, dropped, whole, reasons, said, why=why, animated=linked)
        step = _dump(again.step) if again.step is not None else tried
        errors = list(again.errors)
    return None


# --- R11: a figure gutted or an arrow left toward nothing ----------------------------------

FIGURE_KEEP_MAX = 3  # more elements of one figure left out: the whole figure goes
_TOUCH = 14.0  # how close an end of an arrow lies to the drawing it links (figure units)
_LINKS = ("arrow", "line")


def _num(v: Any) -> float | None:
    return float(v) if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def _box(el: dict) -> tuple[float, float, float, float] | None:
    """The box (x0, y0, x1, y1) of a drawing given by its numbers, None when it has none
    (a label placed by the code, an animated value)."""
    g = {k: _num(el.get(k)) for k in ("x", "y", "w", "h", "cx", "cy", "r", "rx", "ry")}
    if None not in (g["x"], g["y"], g["w"], g["h"]):
        return g["x"], g["y"], g["x"] + g["w"], g["y"] + g["h"]
    if None not in (g["cx"], g["cy"]):
        rx = g["r"] if g["r"] is not None else g["rx"]
        ry = g["r"] if g["r"] is not None else g["ry"]
        if rx is not None and ry is not None:
            return g["cx"] - rx, g["cy"] - ry, g["cx"] + rx, g["cy"] + ry
    if None not in (g["x"], g["y"]):  # a point, a symbol placed
        return g["x"], g["y"], g["x"], g["y"]
    at = el.get("at")
    if isinstance(at, dict) and None not in (_num(at.get("x")), _num(at.get("y"))):
        x, y = float(at["x"]), float(at["y"])
        return x, y, x, y
    pts = el.get("points")
    if isinstance(pts, list) and pts:
        xy = [(p[0], p[1]) for p in pts if isinstance(p, list) and len(p) == 2]
        xy = [(float(a), float(b)) for a, b in xy if _num(a) is not None and _num(b) is not None]
        if xy:
            return (
                min(a for a, _ in xy), min(b for _, b in xy),
                max(a for a, _ in xy), max(b for _, b in xy),
            )  # fmt: skip
    return None


def _near(p: tuple[float, float], box: tuple[float, float, float, float]) -> bool:
    x, y = p
    return box[0] - _TOUCH <= x <= box[2] + _TOUCH and box[1] - _TOUCH <= y <= box[3] + _TOUCH


def _ends(el: dict) -> list[tuple[float, float]]:
    """The ends of an arrow or a line given by numbers (an end `from` / `to` an anchor
    goes with its symbol, already)."""
    out = []
    for x, y, ref in (("x1", "y1", "from"), ("x2", "y2", "to")):
        if el.get(ref) is None and _num(el.get(x)) is not None and _num(el.get(y)) is not None:
            out.append((float(el[x]), float(el[y])))
    return out


def dangling(before: dict[str, _Def], gone: list[str], step: dict) -> dict[str, list[str]]:
    """Figure -> the arrows and lines still in `step` with an end on a drawing left out
    (`gone`, as in `before`) and on no drawing kept of the same figure."""
    now = definitions(step)
    out: dict[str, list[str]] = {}
    for el_id, d in now.items():
        if d.el.get("type") not in _LINKS:
            continue
        fig = figure_of(now, el_id)
        lost = [
            b
            for g in gone
            if g in before
            and before[g].el.get("type") not in _LINKS + ("figure",)
            and figure_of(before, g) == fig
            and (b := _box(before[g].el)) is not None
        ]
        if not lost:
            continue
        kept = [
            b
            for k, e in now.items()
            if k != el_id
            and e.el.get("type") not in _LINKS + ("figure",)
            and figure_of(now, k) == fig
            and (b := _box(e.el)) is not None
        ]
        for end in _ends(d.el):
            if any(_near(end, b) for b in lost) and not any(_near(end, b) for b in kept):
                out.setdefault(fig or "", []).append(el_id)
                break
    return out


def broken_figures(before: dict[str, _Def], gone: list[str], step: dict) -> list[str]:
    """R11 (essai du 10/12 18 h 28, point 71): the figures of `step` that lost more than
    `FIGURE_KEEP_MAX` elements, or keep an arrow (a line) whose end was on a drawing left out:
    they go whole (a figure half drawn, an arrow toward nothing, never). Such an arrow outside
    any figure goes alone (its id in the list)."""
    present = definitions(step)
    count: dict[str, int] = {}
    for g in gone:
        fig = figure_of(before, g)
        if fig is not None and fig != g and fig in present:
            count[fig] = count.get(fig, 0) + 1
    out = [f for f, n in count.items() if n > FIGURE_KEEP_MAX]
    for fig, links in dangling(before, gone, step).items():
        if not fig:  # an arrow outside any figure: it goes alone
            out += [a for a in links if a not in out]
        elif fig in present and fig not in out:
            out.append(fig)
    return out


# --- C5: a gesture toward an element that is not on the board ------------------------------------

_rx = re.compile  # patterns only (no Python evaluation anywhere)
_GHOST = _rx(
    r"^steps\[\d+\](?:\{[^}]*\})?\.(?:beats\[(\d+)\]|question\.solution\[(\d+)\])\.do\[(\d+)\]"
    r"\.id: unknown element '([^']+)'"
)
_CONTENT = ("draw", "reveal")  # an action that puts content on the board: never left out


def without_ghosts(raw: Any, errors: list[Problem]) -> tuple[dict, list[str]] | None:
    """C5: the raw step without its gestures (`highlight`, `circle`, `erase`…) toward an
    element never drawn (an action in excess: nothing said nor written goes); (step, lines
    for the journal), or None when no error is such a gesture."""
    if not isinstance(raw, dict):
        return None
    found: list[tuple[list, int, str]] = []
    for e in errors:
        m = _GHOST.match(e.msg) if e.type == "schema" else None
        if m is None:
            continue
        beat, sol, act, ref = m.group(1), m.group(2), int(m.group(3)), m.group(4)
        if beat is not None:
            beats = raw.get("beats")
            index = int(beat)
        else:
            question = raw.get("question")
            beats = question.get("solution") if isinstance(question, dict) else None
            index = int(sol)
        if not isinstance(beats, list) or index >= len(beats) or not isinstance(beats[index], dict):
            continue
        actions = beats[index].get("do")
        if not isinstance(actions, list) or act >= len(actions):
            continue
        action = actions[act]
        if not isinstance(action, dict) or action.get("do") in _CONTENT:
            continue
        found.append((actions, act, f"gesture {action.get('do')!r} toward absent {ref!r}"))
    if not found:
        return None
    step = copy.deepcopy(raw)
    lines: list[str] = []
    # the same paths in the copy, from the end (indexes stay right)
    for actions, act, line in sorted(found, key=lambda f: (id(f[0]), -f[1])):
        path = _path_of(raw, actions)
        if path is None:
            continue
        target = _at(step, path)
        if isinstance(target, list) and act < len(target):
            del target[act]
            lines.append(line)
    return (step, lines) if lines else None


def _path_of(raw: dict, actions: list) -> list | None:
    for i, beat in enumerate(raw.get("beats") or []):
        if isinstance(beat, dict) and beat.get("do") is actions:
            return ["beats", i, "do"]
    question = raw.get("question")
    if isinstance(question, dict):
        for i, beat in enumerate(question.get("solution") or []):
            if isinstance(beat, dict) and beat.get("do") is actions:
                return ["question", "solution", i, "do"]
    return None


def _at(node: Any, path: list) -> Any:
    for key in path:
        node = node[key]
    return node


# --- R11: step 1 keeps the first beat already sent ------------------------------------------


def _content(el: dict) -> str:
    """What an element writes (its type and words), to tell an element written twice."""
    keep = {k: v for k, v in el.items() if k in ("type", "text", "tex", "items", "rows", "title")}
    return repr(sorted(keep.items())) if len(keep) > 1 else ""


def _rename(node: Any, old: str, new: str) -> None:
    """References to `old` (`old` or `old.anchor`) become references to `new`, in place."""
    if isinstance(node, dict):
        for key, v in node.items():
            if key == "id" and isinstance(node.get("type"), str):
                continue
            if key in REF_KEYS and isinstance(v, str) and _base(v) == old:
                node[key] = new + v[len(old) :]
            elif key in REF_KEYS and isinstance(v, list):
                node[key] = [
                    new + x[len(old) :] if isinstance(x, str) and _base(x) == old else x for x in v
                ]
            elif key == "at" and isinstance(v, dict) and _base(v.get("near")) == old:
                v["near"] = new + v["near"][len(old) :]
            else:
                _rename(v, old, new)
    elif isinstance(node, list):
        for v in node:
            _rename(v, old, new)


def with_first_beat(raw: Any, sent: dict) -> tuple[Any, list[str]]:
    """R11 (essai du 10/12 18 h 28, point 70): step 1 as written whole, with the first beat
    already sent (played, maybe) in place of its own, word for word: never written again. What
    its own first beat drew that the sent one does not goes at the start of the next beat; an
    element of a later beat that writes again what the sent beat wrote (same id, or same type
    and words) is left out, its references going to the sent one. (step, lines for the
    journal); the step unchanged when it already starts with the sent beat."""
    if not isinstance(raw, dict) or not isinstance(raw.get("beats"), list) or not raw["beats"]:
        return raw, []
    if raw["beats"][0] == sent:
        return raw, []
    step = copy.deepcopy(raw)
    own = step["beats"][0] if isinstance(step["beats"][0], dict) else {}
    first = copy.deepcopy(sent)
    lines = ["first beat put back as sent"]
    written = {}  # id -> content, of the sent beat
    for act in first.get("do") or []:
        el = act.get("el") if isinstance(act, dict) else None
        if isinstance(el, dict) and isinstance(el.get("id"), str):
            written[el["id"]] = _content(el)
    by_content = {c: i for i, c in written.items() if c}
    # its own drawings the sent beat lacks: kept, at the start of the next beat
    moved = []
    for act in own.get("do") or []:
        el = act.get("el") if isinstance(act, dict) else None
        if not (isinstance(act, dict) and act.get("do") == "draw" and isinstance(el, dict)):
            continue
        el_id = el.get("id")
        twin = el_id if el_id in written else by_content.get(_content(el))
        if twin is not None:
            if twin != el_id and isinstance(el_id, str):
                _rename(step, el_id, twin)
            continue
        moved.append(act)
    step["beats"][0] = first
    if moved:
        if len(step["beats"]) > 1 and isinstance(step["beats"][1], dict):
            nxt = step["beats"][1]
            nxt["do"] = moved + list(nxt.get("do") or [])
        else:
            step["beats"].append({"say": own.get("say") or "", "do": moved})
        lines.append(f"{len(moved)} drawing(s) of its own first beat moved to the next beat")
    # a later beat that writes again what the first beat wrote
    for beat in _beats(step):
        if beat is first or not isinstance(beat.get("do"), list):
            continue
        keep = []
        for act in beat["do"]:
            el = act.get("el") if isinstance(act, dict) else None
            if isinstance(act, dict) and act.get("do") == "draw" and isinstance(el, dict):
                el_id = el.get("id")
                twin = el_id if el_id in written else by_content.get(_content(el))
                if twin is not None:
                    if twin != el_id and isinstance(el_id, str):
                        _rename(step, el_id, twin)
                    lines.append(f"{el_id!r} written again after the first beat: left out")
                    continue
            keep.append(act)
        beat["do"] = keep
    return step, lines
