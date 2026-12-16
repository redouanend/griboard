"""T1: what must hold on the final scenario of every replayed lesson, whatever the model wrote.
One function per invariant; each returns the list of what breaks it ('' list: it holds). They
read the scenario the reader gets (`Played.scenario`), never the answers of the model."""

from __future__ import annotations

import copy
import re
from collections.abc import Callable

from app.generation import ordre, propres, questions
from app.generation.structure import is_retenir
from app.scenario.titres import (
    is_method_title,
    list_prefix,
    off_programme,
    programme_lines,
    unprefixed,
)
from app.voice.tutors import next_text, plan_texts, start_texts
from tests.recette.base import Played, walk

ANIM_MIN_S = 3.0  # R41: a shorter animation is not seen
_NUMBER = re.compile(r"^\d{1,2}\. ")  # the number of the programme, put by the code
_DOUBLE = re.compile(r"[?!:;…]\s*\.(?!\.)|(?<!\.)\.\.(?!\.)")  # « ?. », « !. », « .. »
_LIST = re.compile(r"(?:^|\s)\(?\d{1,2}\)\s")  # « 1) » said or shown


def _sections(played: Played) -> list[tuple[str, str]]:
    return [
        (step["id"], act["title"])
        for step in played.steps
        for act in walk(step)
        if act.get("do") == "section"
    ]


def _shown_titles(played: Played) -> list[str]:
    """What the student sees or hears of the plan: the sections of the board (without the
    number of the programme), the programme said, each passage « Étape suivante : … »."""
    # R48: the method question the code added is no line of the programme
    plan = [p.title for p in programme_lines(played.session.header.plan)]
    said = [*start_texts(played.session.header.title, plan), *plan_texts(plan)]
    return [
        *(_NUMBER.sub("", title, count=1) for _, title in _sections(played)),
        *said,
        *(next_text(t) for t in plan),
    ]


def plan_in_order(played: Played) -> list[str]:
    """R43: in an exercise, never a result asked before its method or its calculation."""
    error = ordre.order_error(played.session.header, played.case.request.mode)
    return [error] if error else []


def titles_without_prefix(played: Played) -> list[str]:
    """R43: no « 1) », « a. », « Q1 : » of the statement on the board or in the voice."""
    out = [
        f"section « {t} »" for _, t in _sections(played) if list_prefix(_NUMBER.sub("", t, count=1))
    ]
    out += [f"said or shown « {t} »" for t in _shown_titles(played) if _LIST.search(t)]
    return out


def sections_numbered_as_the_programme(played: Played) -> list[str]:
    """R48: the board numbers as the programme does: the first section of each step carries the
    rank of its line (« 1. La situation », also when the model wrote no number), a 2nd section
    of the step none; the method question the code added (« À ton avis, on fait quoi ? ») is
    no line: it is never a section title, its step opens the section of the step it is asked
    in (that step's number and title), which opens none of its own."""
    plan = played.session.header.plan
    off = off_programme(plan)
    lines = [p.id for p in programme_lines(plan)]
    titles = {p.id: p.title for p in plan}
    out = []
    for step in played.steps:
        sid = step["id"]
        found = [t for i, t in _sections(played) if i == sid]
        out += [f"{sid}: section « {t} »" for t in found if is_method_title(_NUMBER.sub("", t))]
        line = off.get(sid, sid)
        if line not in lines:
            continue  # a mini-step
        if sid in off.values():
            out += [f"{sid}: opens « {t} » (its section is already open)" for t in found]
            continue
        n = lines.index(line) + 1
        if found and not found[0].startswith(f"{n}. "):
            out.append(f"{sid}: section « {found[0]} » without the number {n} of the programme")
        if sid in off and found and not found[0].endswith(unprefixed(titles[line])[:70]):
            out.append(f"{sid}: section « {found[0]} », not the line « {titles[line]} »")
        out += [f"{sid}: 2nd section numbered « {t} »" for t in found[1:] if _NUMBER.match(t)]
    return out


def no_double_punctuation(played: Played) -> list[str]:
    """R43: never « ?. » (a sentence is ended once)."""
    texts = list(_shown_titles(played))
    for node in walk(played.steps):
        texts += [
            str(node[k]) for k in ("say", "text", "title", "ask") if isinstance(node.get(k), str)
        ]
    return [t for t in texts if _DOUBLE.search(re.sub(r"\$[^$]*\$", "", t))]


def a_verdict_for_each_question(played: Played) -> list[str]:
    """R43: every question the student answers is judged (the stamp of the card shows it):
    the right answer of the case is judged « juste » by the code, without the model."""
    out = []
    for step in played.session.steps:
        if step.question is None or played.case.fil_mode != "interactif":
            continue
        verdict = played.verdicts.get(step.id)
        if verdict != "juste":
            out.append(f"{step.id}: verdict {verdict!r} for {played.case.answers.get(step.id)!r}")
    return out


def _bound(el: dict) -> bool:
    """A drawing that moves: one of its coordinates is an expression."""
    keys = ("x", "y", "cx", "cy", "x1", "y1", "x2", "y2", "r", "rx", "ry", "w", "h")
    return any(isinstance(el.get(k), str) for k in keys)


def _look(el: dict) -> tuple:
    return (el.get("type"), el.get("fill"), el.get("symbol"), el.get("r"), el.get("w"), el.get("h"))


def no_animated_double(played: Played) -> list[str]:
    """M5: a moving drawing never stands beside the still drawing it takes up (two balls).
    Read on the final board, independently of the repair: at the end of each beat, in a
    figure, no still drawing alive with the same look as a moving one; and the repair of the
    code finds nothing left to do."""
    out: list[str] = []
    alive: dict[str, tuple[str, dict]] = {}  # id -> (figure, element)
    for step in played.steps:
        beats = [*step.get("beats", []), *((step.get("question") or {}).get("solution") or [])]
        for beat in beats:
            for act in beat.get("do") or []:
                if act.get("do") == "erase":
                    for gone in act.get("ids") or []:
                        alive.pop(gone, None)
                elif act.get("do") == "draw" and isinstance(act.get("el"), dict):
                    el = act["el"]
                    if el.get("type") == "figure":
                        for item in el.get("items") or []:
                            alive[item["id"]] = (el["id"], item)
                    elif el.get("in"):
                        alive[el["id"]] = (el["in"], el)
            moving = [(f, e) for f, e in alive.values() if _bound(e)]
            for fig, el in moving:
                twins = [
                    e["id"]
                    for f, e in alive.values()
                    if f == fig
                    and not _bound(e)
                    and _look(e) == _look(el)
                    and e.get("type") in ("circle", "point", "ellipse", "use", "rect")
                ]
                if twins:
                    out.append(
                        f"{step['id']}: `{el['id']}` moves beside the still `{twins[0]}` in `{fig}`"
                    )
    header = played.header
    for k, step in enumerate(played.steps):
        fixes = propres.fix_raw(copy.deepcopy(step), header, played.steps[:k])
        out += [f"{step['id']}: still to repair: {f[2]}" for f in fixes]
    return sorted(set(out))


def clean_figures(played: Played) -> list[str]:
    """M5: no empty box, no stroke linked to nothing, no label written 3 times, no figure of a
    notion with a single drawing, no time axis shorter than its animation."""
    header = played.header
    out = []
    for k, step in enumerate(played.steps):
        error = propres.error(header, played.steps[:k], step)
        out += error.split("\n") if error else []
    return out


def a_question_by_step_2(played: Played) -> list[str]:
    """Q12: a notion in « Je participe » asks at step 2 at the latest, then at least every 2
    steps; read on the steps really written, and on the plan."""
    if played.case.fil_mode != "interactif" or played.case.request.mode != "notion":
        return []
    out = []
    plan = played.session.header.plan
    if error := questions.stops_error(plan):
        out.append(error)
    steps = played.session.steps
    if len(steps) > 1 and steps[1].question is None:
        out.append(f"step 2 (`{steps[1].id}`) asks nothing")
    silent = 0
    for k, step in enumerate(steps):
        item = next((p for p in plan if p.id == step.id), None)
        closing = k == len(steps) - 1 or (item is not None and is_retenir(item))
        silent = 0 if step.question is not None else silent + (0 if closing or k == 0 else 1)
        if silent >= 2:
            out.append(f"`{step.id}`: 2 steps in a row without a question")
    return out


def animations_long_enough(played: Played) -> list[str]:
    """R41: an `animate` lasts 3 s at least."""
    return [
        f"{step['id']}: animate `{act.get('var')}` in {act.get('dur')} s"
        for step in played.steps
        for act in walk(step)
        if act.get("do") == "animate" and float(act.get("dur") or 0) < ANIM_MIN_S
    ]


def next_step_ready_while_a_step_plays(played: Played) -> list[str]:
    """R42: the step after N is asked when N starts: the model writes it at once, while N
    plays (the end of N waits for nothing); a right answer never has it written again, a wrong
    one adds the take-up only."""
    out = [
        f"after `{sid}`: written {late:.2f} s after its start"
        for sid, late in played.asked_after.items()
        if late > 0.2
    ]
    missing = [s.id for s in played.session.steps[:-1] if s.id not in played.asked_after]
    out += [f"after `{sid}`: nothing written when it started" for sid in missing]
    for sid, keys in played.after_answer.items():
        wrong = sid in played.case.wrong
        extra = [k for k in keys if not (wrong and k == "reprise")]
        if extra:
            out.append(f"after the answer at `{sid}`: written again ({', '.join(extra)})")
    return out


INVARIANTS: dict[str, Callable[[Played], list[str]]] = {
    "plan_in_order": plan_in_order,
    "titles_without_prefix": titles_without_prefix,
    "sections_numbered_as_the_programme": sections_numbered_as_the_programme,
    "no_double_punctuation": no_double_punctuation,
    "a_verdict_for_each_question": a_verdict_for_each_question,
    "no_animated_double": no_animated_double,
    "clean_figures": clean_figures,
    "a_question_by_step_2": a_question_by_step_2,
    "animations_long_enough": animations_long_enough,
    "next_step_ready_while_a_step_plays": next_step_ready_while_a_step_plays,
}
