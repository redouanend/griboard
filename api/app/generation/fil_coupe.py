"""The shape of a step of a lesson « au fil »: mini-steps, a step cut in two, sections
renumbered, what a step draws, praise and farewell taken off, the context told to the model.
Split out of `fil.py` (N1a)."""

from __future__ import annotations

import json
import logging
import re
from typing import TYPE_CHECKING, Any

from app.generation import (
    demandes,
    forme,
)
from app.generation.extract import extract_json_fixed
from app.generation.fil_base import (
    _dump,
)
from app.generation.prompts import (
    is_mini,
)
from app.scenario.models import Beat, PlanItem, Section, Step
from app.scenario.titres import off_programme, programme_lines, unprefixed

if TYPE_CHECKING:
    from app.generation.fil import FilSession

log = logging.getLogger("app.generation.fil")

_rx = re.compile  # patterns only (no Python evaluation anywhere)


MINI_TITLES = {
    "question": "Ta question",
    "autrement": "Autrement",
    # A1: our wordings of the menu shown at a click on an element (identite-et-limites.md)
    "expliquer": "Explique-moi ça",
    "simple": "Encore plus simple",
    "exemple": "Montre un exemple",
}


APPROACHES = ("analogie", "schema", "exemple_chiffre", "petites_etapes")


def _split(
    step: Step, mini: str, cut: int | None, waiting: bool = False
) -> tuple[Step, Step] | None:
    """S13b: an `explain` step cut after its beat `cut` (the mini-step goes between): the head
    (same id) and the rest (`{mini}t`); None when there is no rest. R11 (essai du 10/12 18 h 28,
    point 72): a question step too, so that the answer is played at once (before, it came after
    the student's answer): the head is an explanation (its beats up to `cut`), the rest keeps
    the question; cut after its last beat, or while its question awaits the answer
    (`waiting`), the rest is « Revenons à la question. » and the question."""
    if step.question is not None:
        if waiting:
            cut = len(step.beats) - 1
        if cut is None or not 0 <= cut < len(step.beats):
            return None
    elif cut is None or step.kind != "explain" or not 0 <= cut < len(step.beats) - 1:
        return None
    beats = _dump(step)["beats"]
    now, later = _drawn_ids(beats[: cut + 1]), _drawn_ids(beats[cut + 1 :])
    if step.question is not None:
        later.add("question")
    # S13c: a declared overlap goes with the part that draws its last element (the beats only
    # refer to what is drawn already, so the overlaps are the only forward references)
    head_ov, tail_ov = [], []
    for ov in step.overlaps:
        (tail_ov if any(_drawn_in(ref, now, later) for ref in ov.ids) else head_ov).append(ov)
    head = step.model_copy(update={"beats": step.beats[: cut + 1], "overlaps": head_ov})
    rest = {"id": f"{mini}t", "beats": step.beats[cut + 1 :], "board": None, "overlaps": tail_ov}
    if step.question is not None:  # R11: the question goes with the rest
        head = head.model_copy(update={"kind": "explain", "question": None})
        if not rest["beats"]:
            rest["beats"] = [Beat(say=BACK_TO_QUESTION)]
    tail = step.model_copy(update=rest)
    return head, tail


BACK_TO_QUESTION = "Revenons à la question."


_MINI = _rx(r"^q\d+t?$")


def chained(session: FilSession, after: str) -> str:
    """R11 (essai du 10/12 18 h 28, point 72): `/suite` or a question about the step `after`
    while a mini-step (and the rest of the step it cut) was inserted after it meanwhile (the
    browser asked before the answer came): the last of them is the step being played. `after`
    itself otherwise (the usual check refuses any other step)."""
    ids = session.ids()
    if after not in ids or ids[-1] == after:
        return after
    later = ids[ids.index(after) + 1 :]
    return ids[-1] if all(_MINI.match(i) for i in later) else after


def _after(asked: str, after: str) -> dict:
    """R11: the step the answer comes after, told when it is not the one asked about."""
    return {"apres": after} if after != asked else {}


def _explained(session: FilSession, step_id: str) -> None:
    """A question step cut before its question (R4, R6) is an explanation in the plan too
    (R7: the plan of « Je participe » says `question`; the next steps are checked against it)."""
    assert session.header is not None
    plan = [
        p.model_copy(update={"kind": "explain"}) if p.id == step_id else p
        for p in session.header.plan
    ]
    session.header = session.header.model_copy(update={"plan": plan})


def cut_step(step: Step, cut: int | None) -> Step | None:
    """R4: the step stopped after its beat `cut` (an `explain` step: its question and solution
    go too); None when nothing is cut (no beat known, or the step ends there anyway)."""
    if cut is None or not 0 <= cut < len(step.beats):
        return None
    if cut == len(step.beats) - 1 and step.question is None:
        return None
    beats = _dump(step)["beats"]
    later = _drawn_ids(beats[cut + 1 :])
    if step.question is not None:
        later.add("question")
    now = _drawn_ids(beats[: cut + 1])
    kept = [ov for ov in step.overlaps if not any(_drawn_in(r, now, later) for r in ov.ids)]
    update = {"beats": step.beats[: cut + 1], "overlaps": kept, "kind": "explain"}
    return step.model_copy(update=update | {"question": None})


def board_number(session: FilSession, kept: list[PlanItem], after: str) -> int:
    """R9 (feedback 60): the number the board gives the step `after` (its section « N. … »):
    the number the code gave it, else its rank among the steps of the plan (mini-steps aside)."""
    ids = [p.id for p in kept]
    if is_mini(after) and after in ids:  # R27: a mini-step: the step it follows
        after = next((i for i in reversed(ids[: ids.index(after)]) if not is_mini(i)), after)
    after = off_programme(kept).get(after, after)  # R48: the number of the step it opens
    if after in session.numbering:
        return session.numbering[after]
    steps = [p.id for p in programme_lines(kept)]  # R48: the method question is not counted
    return steps.index(after) + 1 if after in steps else len(steps)


def programme_sections(session: FilSession, plan: list[PlanItem], expect: str, step: Step) -> Step:
    """R48 (trial of 15/12, 17 h 40): the method question the code added (« À ton avis, on
    fait quoi ? ») is no line of the programme: its step opens the section of the step that
    follows it (same number, that step's title; written by the code when the model wrote
    none, cahier layout), and that step opens no section of its own (no passage through the
    plan between the two, one tick for both)."""
    off = off_programme(plan)
    hosts = set(off.values())
    if expect not in off and expect not in hosts:
        return step
    title = ""
    if expect in off:
        host = next(p for p in plan if p.id == off[expect])
        title = f"{board_number(session, plan, expect)}. {unprefixed(host.title)}"[:80]
    beats = []
    found = False
    for beat in step.beats:
        acts = []
        for act in beat.do:
            if getattr(act, "do", "") == "section":
                if getattr(act, "blank", False):  # X1: the practice zone stays
                    acts.append(act)
                elif title and not found:
                    acts.append(act.model_copy(update={"title": title}))
                found = True
                continue
            acts.append(act)
        beats.append(beat.model_copy(update={"do": acts}))
    if title and not found and getattr(session.header, "layout", "") == "cahier" and beats:
        section = Section(do="section", title=title)
        beats[0] = beats[0].model_copy(update={"do": [section, *beats[0].do]})
        found = True
    return step.model_copy(update={"beats": beats}) if found else step


def renumbered(step: Step, number: int) -> Step:
    """R4 (night test, point 39): the section titles of a step of a new programme carry its
    rank in that programme (« 1. L'idée du boosting »), not the one the model guessed."""
    beats = []
    changed = False
    for beat in step.beats:
        acts = []
        for act in beat.do:
            if getattr(act, "do", "") == "section":
                title = f"{number}. {unprefixed(act.title)}"[:80]  # R43: any list prefix
                if title != act.title:
                    act = act.model_copy(update={"title": title})
                    changed = True
            acts.append(act)
        beats.append(beat.model_copy(update={"do": acts}))
    return step.model_copy(update={"beats": beats}) if changed else step


def _drawn_ids(beats: list[dict]) -> set[str]:
    """The ids of the elements drawn in these beats (figure children included)."""
    out: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("id"), str) and "type" in node:
                out.add(node["id"])
            for value in node.values():
                walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    for beat in beats:
        for act in beat.get("do") or []:
            if act.get("do") == "draw":
                walk(act.get("el"))
    return out


def _drawn_in(ref: str, head: set[str], ids: set[str]) -> bool:
    """`ref` names one of the elements `ids`, a part of one (`tree.leaf`) or a piece of an
    engine or a symbol developed later (`tree_leaf`), and none of the elements `head`."""
    root = ref.split(".")[0]
    if root in ids:
        return True
    return root not in head and any(root.startswith(f"{i}_") for i in ids)


def board_error(step: Step) -> str:
    """S13o: an answer on an annex page writes while it is said: never a voice over an empty
    page (essai du 04/12). Its first beat writes, and at least half of its beats."""
    writes = [
        any(a.get("do") in ("draw", "section") for a in b.get("do", []))
        for b in _dump(step)["beats"]
    ]
    if writes and writes[0] and 2 * sum(writes) >= len(writes):
        return ""
    return (
        f"step `{step.id}` is shown on a page of its own: write on it while you speak "
        "(a `draw` in the first beat, and in at least half of the beats)"
    )


def _with_example(check):
    """R28 (retour 1): the check of a mini-step, then « at least one calculation written »."""

    def both(step: Step) -> str:
        return check(step) or demandes.example_error(step)

    return both


def _with_drawing(check):
    """R35: the check of a mini-step, then « at least one figure drawn », refused once only
    (then logged: never an answer lost for a drawing missing)."""
    refused: list[bool] = []

    def both(step: Step) -> str:
        if found := check(step):
            return found
        if (missing := forme.drawing_error(step)) and not refused:
            refused.append(True)
            return missing
        if missing:
            log.warning("mini-step %s explains without a figure (kept)", getattr(step, "id", ""))
        return ""

    return both


def other_error(step: Step) -> str:
    """S13b: « Autrement »: 2 to 5 beats, at least a figure or a number on the board."""
    count = len(step.beats)
    if not 2 <= count <= 5:
        return f"step `{step.id}` has {count} beat(s): « Autrement » has 2 to 5"
    drawn = [
        a.get("el") or {}
        for b in _dump(step)["beats"]
        for a in b.get("do", [])
        if a.get("do") == "draw"
    ]
    figure = any(el.get("type") not in ("text", "math", "list", None) for el in drawn)
    number = any(re.search(r"\d", json.dumps(el, ensure_ascii=False)) for el in drawn)
    if figure or number:
        return ""
    return f"step `{step.id}`: « Autrement » shows a figure or a worked example with numbers"


def approach_of(answer: str) -> str:
    """The approach the model says it took (`approche`), `autre` when unreadable."""
    try:
        raw, _ = extract_json_fixed(answer)
    except Exception:  # noqa: BLE001
        return "autre"
    found = str(raw.get("approche", "")) if isinstance(raw, dict) else ""
    return found if found in APPROACHES else "autre"


def _without_praise(step: Step) -> Step:
    """R2 (test of 10/12, point 33): a mini-step answers the student: its sentences never say
    « bonne question » (forbidden since I3; checked by the code, whatever the model wrote)."""
    from app.generation.judge import no_praise

    def clean(beats: list) -> list:
        out = []
        for beat in beats:
            said = no_praise(beat.say)
            out.append(beat.model_copy(update={"say": said}) if said and said != beat.say else beat)
        return out

    update: dict = {"beats": clean(step.beats)}
    # R25: nor a farewell written on the board (« Bon sport ! »)
    update["beats"] = [_board_without_farewell(beat) for beat in update["beats"]]
    if step.question is not None:
        update["question"] = step.question.model_copy(
            update={"solution": clean(step.question.solution)}
        )
    return step.model_copy(update=update)


def _board_without_farewell(beat):
    """R25: the texts and list items a mini-step writes, without a farewell sentence (a text
    made only of one is kept as it is: never an empty block)."""
    from app.generation.judge import no_praise

    acts, changed = [], False
    for act in beat.do or []:
        el = getattr(act, "el", None)
        kind = getattr(el, "type", "")
        if kind == "text" and (fixed := no_praise(el.text)) and fixed != el.text:
            act = act.model_copy(update={"el": el.model_copy(update={"text": fixed})})
            changed = True
        elif kind == "list":
            items = [no_praise(i) or i for i in el.items]
            if items != el.items:
                act = act.model_copy(update={"el": el.model_copy(update={"items": items})})
                changed = True
        acts.append(act)
    return beat.model_copy(update={"do": acts}) if changed else beat


def json_context(text: str, around: int = 80) -> str:
    """Q3: the place of a JSON error (« … at char 1141 ») shown in the answer, `⟦ici⟧` at it,
    for the repair to see what to mend; '' when the error has no place."""
    import json as _json

    first = max(0, text.find("{"))  # a code fence or a word before the object is skipped
    try:
        _json.loads(text[first:])
    except _json.JSONDecodeError as err:
        pos = first + err.pos
    except Exception:  # noqa: BLE001 - not a JSON error: nothing to show
        return ""
    else:
        return ""
    start, end = max(0, pos - around), min(len(text), pos + around)
    snippet = (text[start:pos] + "⟦ici⟧" + text[pos:end]).replace("\n", " ")
    return (
        f" ; around char {pos}: «{'…' if start else ''}{snippet}{'…' if end < len(text) else ''}»"
    )
