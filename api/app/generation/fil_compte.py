"""What the journal of a lesson « au fil » says of its calls: the parts a refusal names, the
refusals of a start and of a step, the counts of a generation. Split out of `fil.py` (N1a)."""

from __future__ import annotations

import logging

from app.generation.forced import decode
from app.generation.journal import (
    CallRecord,
)
from app.providers.llm import LLMResponse
from app.scenario.models import Step
from app.scenario.report import Problem

if TYPE_CHECKING:
    from app.generation.fil import FilSession

log = logging.getLogger("app.generation.fil")

_rx = re.compile  # patterns only (no Python evaluation anywhere)


_BEAT_OF = _rx(r"^beats\[(\d+)\]")


_SCHEMA_AT = _rx(r"^steps\[\d+\](?:\{[^}]*\})?\.(?:beats\[(\d+)\]|(question))")


def faulty_parts(errors: list[Problem], raw: dict) -> tuple[list[int], bool] | None:
    """C5: the beats (indexes) and whether the question are at fault, when every error is in
    one of them and the rest of the step can be kept; None: the whole step is asked again."""
    beats = raw.get("beats")
    if not isinstance(beats, list) or not errors:
        return None
    found: set[int] = set()
    question = False
    for e in errors:
        m = _BEAT_OF.match(e.beat or "")
        if m:
            found.add(int(m.group(1)))
            continue
        if (e.beat or "").startswith(("question", "solution")):
            question = True
            continue
        m = _SCHEMA_AT.match(e.msg) if e.type == "schema" and not e.beat else None
        if m is None:
            return None  # the step as a whole (its kind, its length, the plan)
        if m.group(1) is not None:
            found.add(int(m.group(1)))
        else:
            question = True
    if any(i >= len(beats) for i in found) or (
        question and not isinstance(raw.get("question"), dict)
    ):
        return None
    if len(found) >= len(beats) or (not found and not question):
        return None  # everything at fault: the whole step is as short to ask
    return sorted(found), question


REFUSED = ("invalide", "illisible")


def start_refused(attempt: str, outcome: str) -> bool:
    """F2: a call of the start (header and step 1) whose answer the code refused."""
    return (attempt or "").split(":")[0] == "debut" and outcome in REFUSED


def start_refusals(records: list[CallRecord], session: FilSession) -> dict:
    """F2: whether the start was refused (header or step 1 answer refused by the code), how
    many times, the header fixes made by the code instead, and the time lost: step 1 ready
    (`start_s`) minus the moment the first answer had written it (`etape1_s`, else its end)."""
    refused = [r for r in records if start_refused(r.attempt, r.outcome)]
    first = session.start_calls[0] if session.start_calls else {}
    written = first.get("etape1_s") or first.get("fin_s")
    lost = None
    if session.start_s is not None:
        lost = round(max(0.0, session.start_s - written), 3) if refused and written else 0.0
    return {
        "refuse": bool(refused),
        "refus": len(refused),
        "reparations_code": list(session.header_fixes),
        "pret_s": session.start_s,
        "temps_perdu_s": lost,
    }


def refusals(records: list[CallRecord]) -> list[dict]:
    """C5: each answer refused, its type(s) and the first 3 errors of the validator (200
    characters each: messages of the validator, never the student's text)."""
    return [
        {
            "appel": r.attempt,
            "etape": r.step,
            "types": r.error_types,
            "erreurs": [m[:200] for m in r.error_messages[:3]],
        }
        for r in records
        if r.outcome in ("invalide", "illisible")
    ]


def generation_counts(records: list[CallRecord]) -> dict:
    """G1: what the generation of a lesson cost in refusals: answers refused (and their error
    types), fixes made by the code, escalations to the bigger model and their cost."""
    refused = [r for r in records if r.outcome in ("invalide", "illisible")]
    types: dict[str, int] = {}
    for r in refused:
        for t in filter(None, r.error_types.split(",")):
            types[t] = types.get(t, 0) + 1
    escalations = [r for r in records if r.role == "escalade"]
    return {
        "refused": len(refused),
        "refused_types": dict(sorted(types.items())),
        "fixes": sum(r.fixes for r in records),
        "repairs": sum(1 for r in records if "reprise" in r.attempt),
        "escalations": len(escalations),
        "escalation_cost_usd": round(sum(r.cost_usd for r in escalations), 6),
        # R5: elements (or figures) left out of steps kept for their layout
        "dropped": sum(len(r.dropped) for r in records),
        "dropped_steps": sorted({r.step for r in records if r.dropped}),
        "dropped_items": [f"{r.step}: {line}" for r in records for line in r.dropped],
    }


def _call_times(name: str, response: LLMResponse) -> dict:
    """C5: the times of a whole (not streamed) call of the start."""
    return {
        "appel": name,
        "premier_octet_s": round(response.ttft_s, 3),
        "fin_s": round(response.total_s, 3),
    }


# R5: elements of a figure left out at once (before any new call); more, or a whole figure,
# only at the last try of a model (instead of a repair call that failed again)
KEEP_AT_ONCE = 3


# R11: told with each repair of step 1 once its first beat was sent alone (and played)
def sent_kept(count: int) -> str:
    """F1: told with a repair: the beats already sent stay as they are."""
    which = "Le premier temps" if count == 1 else f"Les {count} premiers temps"
    return (
        f"{which} de cette étape (`beats[0]` à `beats[{count - 1}]`) sont déjà au tableau et "
        "déjà dits : ils restent tels quels. Ne les réécris pas et n'écris plus ce qu'ils "
        "écrivent ; les temps suivants continuent après eux."
    )


def short_beat(step: Step) -> bool:
    """F1: a beat with nothing said and nothing drawn is never sent alone."""
    beat = step.beats[-1] if step.beats else None
    return beat is None or (not (beat.say or "").strip() and not beat.do)


def _decoded_beat(beat: dict) -> dict:
    """F1: a beat of the forced format with its collapsed fields parsed back."""
    out = decode({"step": {"beats": [beat]}})
    try:
        found = out["step"]["beats"][0]
    except (KeyError, IndexError, TypeError):
        return beat
    return found if isinstance(found, dict) else beat
