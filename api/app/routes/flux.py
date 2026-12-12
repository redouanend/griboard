"""STT1: recognition in a stream (STT_PROVIDER=soniox | mistral-flux).

- `POST /generation/fil/{id}/flux/jeton`: what the browser needs to open the provider's
  WebSocket itself, with a **temporary token** (never the key), or
  `{"fournisseur": "navigateur"}` when the configured provider is not a stream (the browser's
  recognition, then the recording sent to `/transcrire`, as before).
- `POST /generation/fil/{id}/flux/fin`: the browser reports each utterance streamed (seconds
  of audio sent, end of speech → final text): the cost of `/cout` and `/admin` (minutes sent).

Both have a ceiling per lesson (a paid route never without one).
"""

import logging
import statistics

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.accounts.garde import limit
from app.generation.journal import CallRecord
from app.providers.stt import get_stt
from app.routes.generation import _fil, fil_owner

log = logging.getLogger("griboard.flux")

router = APIRouter(prefix="/generation", tags=["flux"], dependencies=[Depends(fil_owner)])

TICKETS_MAX = 120  # a token serves a minute: two hours of lesson
UTTERANCES_MAX = 300  # as TRANSCRIPTIONS_MAX
UTTERANCE_MAX_S = 70.0  # one answer at most (MIC_MAX_MS) and a margin
KEPT = 60  # utterances kept for /cout


class FluxEnd(BaseModel):
    fournisseur: str = Field(max_length=24)
    secondes: float = Field(ge=0, le=600)  # audio sent (clamped below)
    final_ms: float | None = Field(default=None, ge=0, le=60_000)  # end of speech → final
    premier_ms: float | None = Field(default=None, ge=0, le=60_000)  # voice → first words
    par_fournisseur: bool = False  # the end decided by the provider (else our detection)
    secours: bool = False  # the stream failed: the browser fell back


@router.post("/fil/{session_id}/flux/jeton", dependencies=[limit("voix")])
async def flux_ticket(session_id: str) -> dict:
    session, _ = _fil(session_id)
    stt = get_stt()
    if not stt.streams:
        return {"fournisseur": "navigateur"}
    if session.flux_tickets >= TICKETS_MAX:
        raise HTTPException(429, "Trop de reconnaissances pour cette leçon : écris ta réponse.")
    session.flux_tickets += 1
    try:
        ticket = await stt.ticket()
    except Exception as err:  # noqa: BLE001 - the browser falls back to its own recognition
        log.warning("stream token failed: %s", type(err).__name__)
        raise HTTPException(502, "La reconnaissance en flux ne répond pas.") from None
    return ticket.public()


@router.post("/fil/{session_id}/flux/fin")
async def flux_end(session_id: str, body: FluxEnd) -> dict:
    session, generator = _fil(session_id)
    stt = get_stt()
    if not stt.streams:
        raise HTTPException(409, "Pas de reconnaissance en flux.")
    if len(session.flux) >= UTTERANCES_MAX or session.stt_calls >= UTTERANCES_MAX:
        raise HTTPException(429, "Trop de reconnaissances pour cette leçon.")
    seconds = round(min(body.secondes, UTTERANCE_MAX_S), 2)
    cost = round(seconds / 60 * stt.price_per_min, 6)
    session.stt_calls += 1
    session.stt_seconds += seconds
    session.stt_cost_usd += cost
    entry = {
        "fournisseur": stt.name,
        "secondes": seconds,
        "final_ms": None if body.final_ms is None else round(body.final_ms),
        "premier_ms": None if body.premier_ms is None else round(body.premier_ms),
        "par_fournisseur": body.par_fournisseur,
        "secours": body.secours,
    }
    session.flux.append(entry)
    del session.flux[:-KEPT]
    if seconds > 0:  # in the journal: the cost and the minutes of /admin
        await generator.journal.add(
            CallRecord(
                lesson=session.id,
                role="stt",
                model=stt.name[:48],
                model_id=stt.name[:96],
                attempt="flux",
                cost_usd=cost,
                total_s=seconds,
                outcome="stt",
            )
        )
    return {"secondes": seconds, "cout_usd": cost}


def summary(flux: list[dict]) -> dict:
    """`/cout` → `stt_flux`: utterances, minutes sent, end of speech → final text."""
    finals = sorted(e["final_ms"] for e in flux if e.get("final_ms") is not None)

    def pct(p: float) -> int | None:
        if not finals:
            return None
        return round(finals[min(len(finals) - 1, int(p * len(finals)))])

    return {
        "enonces": len(flux),
        "minutes_envoyees": round(sum(e["secondes"] for e in flux) / 60, 3),
        "final_ms_p50": round(statistics.median(finals)) if finals else None,
        "final_ms_p95": pct(0.95),
        "fin_par_fournisseur": sum(1 for e in flux if e.get("par_fournisseur")),
        "secours": sum(1 for e in flux if e.get("secours")),
        "derniers": flux[-10:],
    }
