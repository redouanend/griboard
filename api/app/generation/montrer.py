"""Q3 (DECISIONS 12/12 20 h 30, bench of 12/12): « montrer au lieu de dire », the good use of
the board signalled by the code, never refused (a refusal costs a call, and these rules are a
matter of judgement): the prompt asks them (`prompts.FIL_SHOW`), the code tells where a lesson
falls short, in the journal of the lesson (`step_warnings`, each step) and in the content
bench (`usage_warnings`, the whole lesson), to compare before / after.

Signals:
- `situation`: an exercise whose step 1 draws nothing (its situation, the data placed on it);
- `fil_rouge`: no figure comes back (drawn in, pointed at, animated) in 2 later steps;
- `geste`: most gestures (circle, underline, mark, box) aim at what the same beat just wrote;
- `box`: a step with more than one `box`;
- `organigramme`: a flowchart whose boxes only copy a list or a text of the lesson;
- `sous_questions`: numbered sub-questions of the statement that no step of the plan names;
- `reponse_avant`: the answer of a question already on the board in an earlier step.
Q7: `schema` (an explanation step of a notion without schema), `ecrit_oral` (beats that write
off their sentence), `transition` (a last sentence that does not announce the next step).
Raw JSON only, no call, never Python's evaluation (the controls' restricted reading).
"""

from __future__ import annotations

import re
from typing import Any

from app.generation import controls

GESTURES = ("circle", "underline", "mark", "box")
GESTURE_SHARE = 0.5  # more than half of the gestures on what was just written: signalled
GESTURES_MIN = 4  # fewer gestures in the lesson: nothing said
RUNNING_STEPS = 2  # later steps where a figure must come back (the running image)
_rx = re.compile  # patterns only


def _dump(step: Any) -> dict:
    if isinstance(step, dict):
        return step
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def _all_beats(step: dict) -> list[dict]:
    beats = [b for b in step.get("beats") or [] if isinstance(b, dict)]
    q = step.get("question")
    if isinstance(q, dict):
        beats += [b for b in q.get("solution") or [] if isinstance(b, dict)]
    return beats


def _ids_of(el: Any, out: set[str]) -> None:
    if not isinstance(el, dict):
        return
    if isinstance(el.get("id"), str):
        out.add(el["id"])
    for child in el.get("items") or []:
        _ids_of(child, out)


def _base(ref: Any) -> str:
    return str(ref or "").split(".")[0]


def _drawn(beat: dict) -> tuple[set[str], list[dict]]:
    """The ids a beat draws (figures with their items) and its figures."""
    ids: set[str] = set()
    figures: list[dict] = []
    for act in beat.get("do") or []:
        if isinstance(act, dict) and act.get("do") == "draw" and isinstance(act.get("el"), dict):
            _ids_of(act["el"], ids)
            if act["el"].get("type") == "figure":
                figures.append(act["el"])
    return ids, figures


def _aimed(act: dict) -> set[str]:
    """The ids an action points at, draws into or moves (not a new element of its own)."""
    out = set()
    if act.get("do") == "draw":
        el = act.get("el")
        if isinstance(el, dict) and isinstance(el.get("in"), str):
            out.add(el["in"])
        return out
    for key in ("id", "near"):
        if isinstance(act.get(key), str):
            out.add(_base(act[key]))
    for ref in act.get("ids") or []:
        out.add(_base(ref))
    return out


# --- each step ---------------------------------------------------------------------------------


def gesture_counts(step: Any) -> tuple[int, int]:
    """(gestures, gestures on an element drawn in the same beat) of a step."""
    total = fresh = 0
    for beat in _all_beats(_dump(step)):
        drawn, _ = _drawn(beat)
        for act in beat.get("do") or []:
            if isinstance(act, dict) and act.get("do") in GESTURES:
                total += 1
                fresh += _base(act.get("id")) in drawn
    return total, fresh


def same_beat_marks(step: Any) -> list[str]:
    """Q4: the `circle`, `box` and `underline` on an element drawn in the same beat (the box of
    a result written by the code apart: `res_…`)."""
    out = []
    for beat in _all_beats(_dump(step)):
        drawn, _ = _drawn(beat)
        for act in beat.get("do") or []:
            if not isinstance(act, dict) or act.get("do") not in ("circle", "box", "underline"):
                continue
            target = _base(act.get("id"))
            if target in drawn and not target.startswith("res_"):
                out.append(f"{act['do']} {target}")
    return out


def boxes(step: Any) -> int:
    return sum(
        1
        for beat in _all_beats(_dump(step))
        for act in beat.get("do") or []
        if isinstance(act, dict) and act.get("do") == "box"
    )


def step_warnings(step: Any) -> list[str]:
    """What a step shows of the board's use (for the journal of the lesson)."""
    out = []
    raw = _dump(step)
    total, fresh = gesture_counts(raw)
    if total >= 2 and fresh * 2 > total:
        out.append(f"geste: {fresh} of {total} gestures aim at what the same beat just wrote")
    same = same_beat_marks(raw)
    if same:  # Q4: each circle / box / underline on what its beat just wrote, signalled
        out.append(f"geste_meme_temps: {', '.join(same)} on what the same beat just wrote")
    n = boxes(raw)
    if n > 1:
        out.append(f"box: {n} boxes in step `{raw.get('id')}` (one at most, on its result)")
    return out


# --- the whole lesson ----------------------------------------------------------------------


def _texts(steps: list[dict]) -> list[str]:
    out = []
    for s in steps:
        out += [p.text.casefold() for p in controls.pieces(s, said=False)]
    return out


def _flow_copies(steps: list[dict]) -> list[str]:
    """Flowcharts (3 boxes or more) whose every box is written elsewhere in the lesson."""
    written = " \n ".join(_texts(steps))
    out = []
    for s in steps:
        for beat in _all_beats(s):
            _, figures = _drawn(beat)
            for fig in figures:
                for item in fig.get("items") or []:
                    if not isinstance(item, dict) or item.get("type") != "flow":
                        continue
                    labels = [
                        str(b.get("text") or "").casefold().strip(" .")
                        for b in item.get("boxes") or []
                        if isinstance(b, dict)
                    ]
                    if len(labels) >= 3 and all(t and t in written for t in labels):
                        out.append(str(item.get("id")))
    return out


_SUB = _rx(r"(?:^|[\s;:.])(\d{1,2})\s*[)°]\s|(?:^|\s)[Qq](\d{1,2})\b")


def subquestions(statement: str) -> list[str]:
    """The numbers of the sub-questions of a statement (« 1) », « 2) », « Q3 »)."""
    found = []
    for m in _SUB.finditer(statement or ""):
        n = m.group(1) or m.group(2)
        if n not in found:
            found.append(n)
    return found if len(found) >= 2 else []


def _named(plan: list[dict], n: str) -> bool:
    return any(
        _rx(rf"(?:^|\D){n}\s*[).]|question\s*{n}\b|\bq{n}\b", re.I).search(str(p.get("title")))
        for p in plan
    )


def answers_before(steps: list[dict]) -> list[str]:
    """Questions whose answer (a value stated, a choice, the word) is already on the board in
    an earlier step (the step itself is checked by `controls`, and refused)."""
    out = []
    for k, s in enumerate(steps):
        q = s.get("question")
        if not isinstance(q, dict) or k == 0:
            continue
        earlier = [
            {"say": "", "do": b.get("do") or []} for p in steps[:k] for b in p.get("beats") or []
        ]
        probe = {"id": s.get("id"), "beats": earlier, "question": q}
        found = controls.value_problems(probe) + controls.given_problems(probe)
        written = [p for p in found if p.ids]  # on the board, not what was said
        if written:
            out.append(f"{s.get('id')} ({', '.join(sorted({i for p in written for i in p.ids}))})")
    return out


def usage_warnings(header: Any, steps: list[Any], statement: str = "") -> list[str]:
    """The signals of a whole lesson (the content bench): one line each, '' parts left out."""
    head = _dump(header)
    raw = [_dump(s) for s in steps]
    plan = [p for p in head.get("plan") or [] if not re.fullmatch(r"q\d+t?", str(p.get("id")))]
    out: list[str] = []
    if head.get("layout") != "cahier" or not raw:
        return out
    first = raw[0]
    if head.get("mode") == "exercise" and not any(_drawn(b)[1] for b in _all_beats(first)):
        out.append("situation: the exercise draws nothing at step 1")
    # the running image: a figure drawn, then back in 2 later steps at least
    figures: dict[str, tuple[int, set[str]]] = {}
    for k, s in enumerate(raw):
        for beat in _all_beats(s):
            _, figs = _drawn(beat)
            for fig in figs:
                ids: set[str] = set()
                _ids_of(fig, ids)
                figures.setdefault(str(fig.get("id")), (k, ids))
    back = 0
    for k, ids in figures.values():
        later = {
            j
            for j, s in enumerate(raw)
            if j > k
            for beat in _all_beats(s)
            for act in beat.get("do") or []
            if isinstance(act, dict) and _aimed(act) & ids
        }
        back = max(back, len(later))
    if len(plan) >= 4 and back < RUNNING_STEPS:
        out.append(
            f"fil_rouge: no figure comes back in {RUNNING_STEPS} later steps"
            f" ({len(figures)} figure(s), back in {back} at most)"
        )
    total = fresh = 0
    for s in raw:
        t, f = gesture_counts(s)
        total, fresh = total + t, fresh + f
    if total >= GESTURES_MIN and fresh > GESTURE_SHARE * total:
        out.append(f"geste: {fresh} of {total} gestures aim at what the same beat just wrote")
    many = [str(s.get("id")) for s in raw if boxes(s) > 1]
    if many:
        out.append(f"box: more than one box in {', '.join(many)}")
    copies = _flow_copies(raw)
    if copies:
        out.append(f"organigramme: {', '.join(copies)} only copies a text of the lesson")
    if head.get("mode") == "exercise":
        missing = [n for n in subquestions(statement) if not _named(plan, n)]
        if missing:
            out.append(f"sous_questions: no step of the plan names {', '.join(missing)}")
    plan_items = getattr(header, "plan", None)
    if plan_items and not isinstance(header, dict):  # Q4: the objects of the plan
        from app.generation import structure

        objets = structure.objets(plan_items, steps)
        missed = [
            w for s in steps if (w := structure.objet_warning(objets.get(_dump(s).get("id")), s))
        ]
        if missed:
            out.append("; ".join(missed))
    before = answers_before(raw)
    if before:
        out.append(f"reponse_avant: answer already on the board before {'; '.join(before)}")
    out += _q7_warnings(header, raw)
    return out


def _q7_warnings(header: Any, raw: list[dict]) -> list[str]:
    """Q7: an explanation step of a notion without schema, beats written off their sentence,
    steps whose last sentence does not announce the next one."""
    from app.generation import pedagogie

    out: list[str] = []
    if not isinstance(header, dict) and getattr(header, "mode", "") == "notion":
        bare = [str(s.get("id")) for s in raw if pedagogie.schema_error(header, s)]
        if bare:
            out.append(f"schema: no schema in {', '.join(bare)}")
    from app.generation import ecrit_oral  # Q8: the same reading as the refusal

    beats = [[i for i, _ in ecrit_oral.beat_problems(s, 0, raw[:k])] for k, s in enumerate(raw)]
    off = [f"{s.get('id')}{b}" for s, b in zip(raw, beats, strict=True) if b]
    if off:
        out.append(f"ecrit_oral: written off the speech in {', '.join(off)}")
    mains = [s for s in raw if not re.fullmatch(r"q\d+t?", str(s.get("id")))]
    titles = {str(p.get("id")): str(p.get("title") or "") for p in _dump(header).get("plan") or []}
    silent = [
        str(s.get("id"))
        for s, nxt in zip(mains, mains[1:], strict=False)
        if not pedagogie.announces(s, titles.get(str(nxt.get("id")), ""))
    ]
    if silent:
        out.append(
            f"transition: the last sentence does not announce the next step in {', '.join(silent)}"
        )
    return out
