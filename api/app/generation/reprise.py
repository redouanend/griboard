"""Q5 (DECISIONS 13/12 1 h 50, point 2): « ajouter, jamais remplacer ».

After a wrong answer, the step prepared before it is never thrown away: the model writes the
take-up alone (1 or 2 beats: the answer quoted, where it comes from, another angle), the code
puts it at the head of the prepared step, which is played **as it is**. The code checks the
take-up (`problems`): 1 or 2 beats, the student's answer quoted in the first, no sentence of
the solution copied, nothing of the next question's answer; and that the prepared step is
whole behind it (`kept_problems`: its beats, its question, its drawings, its boxes: its
sub-questions and objectives). Patterns only, never Python's evaluation.

R45: « Je ne sais pas » at the question (no wrong answer, the solution shown) is taken up the
same way: the prepared step kept, a take-up at its head; there is no answer to quote (`given`
empty: the first beat starts from what blocked).
"""

from __future__ import annotations

import copy
import re
from typing import Any

from app.generation import controls, mistakes
from app.generation.extract import extract_json_fixed
from app.scenario.report import Problem

BEATS_MAX = 2
PREFIX = "rp_"
_rx = re.compile  # patterns only
_NUMBER = _rx(r"[-−]?\d+(?:[.,]\d+)?")


def read(text: str) -> list[dict]:
    """The beats of the answer (`{"reprise": [...]}`, or a bare list, or `{"beats": [...]}`);
    raises ValueError when there are none."""
    answer, _ = extract_json_fixed(text)
    beats = answer
    if isinstance(answer, dict):
        beats = answer.get("reprise", answer.get("beats"))
    if not isinstance(beats, list) or not beats:
        raise ValueError("no beat in the take-up")
    return [b for b in beats if isinstance(b, dict)]


def _numbers(text: str) -> set[float]:
    out = set()
    for m in _NUMBER.findall(text or ""):
        try:
            out.add(round(float(m.replace(",", ".").replace("−", "-")), 9))
        except ValueError:
            continue
    return out


def cites(say: str, question: Any, given: str) -> bool:
    """The sentence quotes the student's answer: its value (a number), the choice he picked
    (its words or its letter), else one of his content words."""
    found = mistakes.recognised(question, given)
    kind = mistakes._get(mistakes._get(question, "answer"), "type", "")
    if kind == "number":
        value = mistakes._number(given)
        return value is not None and round(value, 9) in _numbers(say)
    if kind == "choice" and found.error is not None:
        want = controls.keywords(found.error.reponse)
        return bool(want) and want <= controls.keywords(say)
    shown = mistakes._pieces(given)[-1] if given else ""
    words = controls.keywords(shown)
    said = controls.keywords(say)
    if words and words & said:
        return True
    plain = controls.flat(shown).replace(" ", "")
    return bool(plain) and plain in controls.flat(say).replace(" ", "")


def _solution_sentences(question: Any) -> set[str]:
    out = set()
    for beat in mistakes._get(question, "solution") or []:
        for s in controls.sentences(str(mistakes._get(beat, "say", "") or ""), clauses=False):
            key = " ".join(re.findall(r"[a-z0-9]+", controls.flat(s)))
            if len(key) >= 20:
                out.add(key)
    return out


def problems(beats: list[dict], combined: dict, question: Any, given: str) -> list[Problem]:
    """What is wrong with a take-up (put at the head of `combined`, the raw step)."""
    step = str(combined.get("id") or "")
    out: list[Problem] = []

    def bad(kind: str, msg: str, beat: str = "") -> None:
        out.append(Problem(kind, step, beat, (), msg))

    if not 1 <= len(beats) <= BEATS_MAX:
        bad("reprise", f"reprise: 1 or 2 beats (not {len(beats)})")
    first = str(beats[0].get("say") or "") if beats else ""
    if beats and given and not cites(first, question, given):  # R45: nothing to quote
        bad(
            "reprise",
            "reprise_cite: the first beat quotes the student's answer"
            f" ({mistakes._pieces(given)[-1][:60]!r}) and says where it comes from",
            "beats[0]",
        )
    copied = _solution_sentences(question)
    for b, beat in enumerate(beats):
        for s in controls.sentences(str(beat.get("say") or ""), clauses=False):
            key = " ".join(re.findall(r"[a-z0-9]+", controls.flat(s)))
            if key in copied:
                bad(
                    "reprise",
                    f"reprise_copy: this sentence is the solution's, copied: {s[:90]!r}; take"
                    " the error up from another angle",
                    f"beats[{b}]",
                )
    for p in controls.problems(combined):  # the next question's answer, given in the take-up
        m = re.match(r"beats\[(\d+)\]", p.beat or "")
        if m and int(m.group(1)) < len(beats) and p.type in ("given", "claim", "said"):
            out.append(p)
    return out


def message(found: list[Problem]) -> str:
    lines = "\n".join(f"- {p.msg}" for p in found[:8])
    return (
        "La reprise est refusée :\n" + lines + "\nRends de nouveau uniquement "
        '{"reprise": [...]} corrigé (1 ou 2 temps).'
    )


def head(beats: list[dict], combined_beats: list[dict]) -> dict:
    """The raw step `combined_beats` belongs to, with the take-up `beats` at its head."""
    return {"beats": [*copy.deepcopy(beats), *copy.deepcopy(combined_beats)]}


def said_only(beats: list[dict], question: Any, given: str) -> list[dict]:
    """The last resort: the take-up said only (its drawings out), the student's answer quoted
    by the code when the model did not."""
    out = [{"say": str(b.get("say") or "").strip()} for b in beats[:BEATS_MAX]]
    out = [b for b in out if b["say"]]
    if not out:
        return []
    if given and not cites(out[0]["say"], question, given):
        shown = mistakes._pieces(given)[-1][:60]
        lead = f"Tout à l'heure, tu as répondu « {shown} »."
        if len(lead) + len(out[0]["say"]) + 1 <= 400:
            out[0]["say"] = f"{lead} {out[0]['say']}"
    return out


# --- the prepared step is whole behind the take-up -------------------------------------------


def _drawn(raw: dict) -> set[str]:
    out: set[str] = set()

    def walk(el: Any) -> None:
        if isinstance(el, dict):
            if el.get("id"):
                out.add(str(el["id"]))
            for child in el.get("items") or []:
                walk(child)

    for beat in raw.get("beats") or []:
        for act in beat.get("do") or [] if isinstance(beat, dict) else []:
            if isinstance(act, dict) and act.get("do") == "draw":
                walk(act.get("el"))
    return out


def _boxes(raw: dict) -> list[str]:
    return [
        str(a.get("id"))
        for b in raw.get("beats") or []
        if isinstance(b, dict)
        for a in b.get("do") or []
        if isinstance(a, dict) and a.get("do") == "box"
    ]


def kept_problems(prepared: dict, combined: dict, added: int) -> list[str]:
    """Q5 (point 2): what of the prepared step is missing behind the take-up (`added` beats
    at the head): its beats said in order, its question, its drawings and boxes."""
    out = []
    said = [str(b.get("say") or "") for b in prepared.get("beats") or []]
    rest = [str(b.get("say") or "") for b in (combined.get("beats") or [])[added:]]
    if said != rest:
        out.append("the beats of the prepared step changed")
    ask = [
        (q.get("ask"), q.get("answer"), q.get("choices"))
        for q in (prepared.get("question") or {}, combined.get("question") or {})
    ]
    if ask[0] != ask[1]:
        out.append("the question of the prepared step changed (sub-question, objective)")
    gone = _drawn(prepared) - _drawn(combined)
    if gone:
        out.append("drawings of the prepared step gone: " + ", ".join(sorted(gone)[:8]))
    if not set(_boxes(prepared)) <= set(_boxes(combined)):
        out.append("a result boxed by the prepared step is no longer boxed")
    return out
