"""F1: how fluid a lesson was, from what the browser measured (no words of the student).

- the waits of the player (`POST …/fluidite`): between two steps (« étape », 0 ms when the step
  followed without a wait) and between two beats of the same step (« temps »), and the freezes
  of the page (frames of 200 ms or more);
- the times of the oral interventions (O1, `…/intervention/temps`): from the end of the speech
  to the first reaction heard (the acknowledgement or the answer) and to the first word of the
  answer.

`summary` gives the p50 and p95 of each and whether the targets of F1 are met (`/cout` →
`fluidite`, `/dev/traces`)."""

from __future__ import annotations

import math
from typing import Any, Literal

from pydantic import BaseModel, Field

# F1 targets (ms)
REACTION_P95_MS = 1500
FIRST_WORD_P95_MS = 3000
BEAT_GAP_MAX_MS = 1000


class Wait(BaseModel):
    kind: Literal["etape", "temps"]
    ms: int = Field(ge=0, le=600_000)


class FluidityBody(BaseModel):
    """F1: the browser's report of a lesson (sent again as it grows: the last one is kept)."""

    attentes: list[Wait] = Field(default_factory=list, max_length=400)
    gels: int = Field(default=0, ge=0, le=100_000)
    pire_gel_ms: int = Field(default=0, ge=0, le=600_000)


def percentile(values: list[float], p: float) -> float | None:
    """The p-th percentile (nearest rank), None when there is nothing."""
    if not values:
        return None
    ordered = sorted(values)
    rank = min(len(ordered) - 1, max(0, math.ceil(p / 100 * len(ordered)) - 1))
    return ordered[rank]


def _spread(values: list[float]) -> dict[str, Any]:
    return {"n": len(values), "p50_ms": percentile(values, 50), "p95_ms": percentile(values, 95)}


def reactions(interventions: list[dict]) -> tuple[list[float], list[float]]:
    """(end of speech → first reaction heard, end of speech → first word of the answer), ms, one
    entry per oral intervention whose times were sent."""
    first_reaction: list[float] = []
    first_word: list[float] = []
    for entry in interventions:
        times = entry.get("temps") or {}
        word = times.get("premiere_phrase")
        ack = times.get("accuse")
        heard = [t for t in (word, ack) if isinstance(t, int | float)]
        if heard:
            first_reaction.append(float(min(heard)))
        if isinstance(word, int | float):
            first_word.append(float(word))
    return first_reaction, first_word


def summary(fluidity: dict, interventions: list[dict]) -> dict[str, Any]:
    waits = fluidity.get("attentes") or []
    steps = [float(w["ms"]) for w in waits if w.get("kind") == "etape"]
    beats = [float(w["ms"]) for w in waits if w.get("kind") == "temps"]
    reaction, word = reactions(interventions)
    out = {
        "etape": _spread(steps),
        "temps": _spread(beats) | {"plus_d_1_s": sum(1 for b in beats if b > BEAT_GAP_MAX_MS)},
        "reaction": _spread(reaction),
        "premier_mot": _spread(word),
        "gels": int(fluidity.get("gels") or 0),
        "pire_gel_ms": int(fluidity.get("pire_gel_ms") or 0),
    }
    p95_reaction = out["reaction"]["p95_ms"]
    p95_word = out["premier_mot"]["p95_ms"]
    out["cibles"] = {
        "reaction_p95_sous_1_5_s": None if p95_reaction is None else p95_reaction < REACTION_P95_MS,
        "premier_mot_p95_sous_3_s": None if p95_word is None else p95_word < FIRST_WORD_P95_MS,
        "aucun_temps_mort_de_plus_d_1_s": out["temps"]["plus_d_1_s"] == 0,
    }
    return out
