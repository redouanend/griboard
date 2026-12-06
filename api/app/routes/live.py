"""S13t: `/live` — Gribou answers live through Gemini Live (`/dev/live`, lesson setting).

WebSocket `/live/ws`, one exchange per connection, opened by the browser only when the student
speaks: a JSON `start` (tone, subject, tutor, board items), then binary frames of PCM 16 bits
16 kHz and a JSON `end` at the end of speech (or, in a lesson, a JSON `texte`: the words the
browser already recognised). Back: JSON `ready`, `heard`, `said`, binary
frames of PCM 16 bits 24 kHz (Gribou's voice), then `done` with the durations and the cost.
"""

import asyncio
import json
from typing import Annotated, Any

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect

from app.providers import gemini_live
from app.providers.errors import ProviderError
from app.providers.gemini_live import GeminiLive, LiveExchange
from app.voice.gribou_live import DEFAULT_TONE, get_tones, instructions

router = APIRouter(prefix="/live", tags=["live"])


def live_adapter() -> GeminiLive | None:
    try:
        return gemini_live.get_live()
    except ProviderError:  # no GEMINI_API_KEY: said to the page, nothing is called
        return None


@router.get("/tons")
def tones() -> dict[str, Any]:
    return {
        "defaut": DEFAULT_TONE,
        "tons": [{"id": t.id, "nom": t.name, "voix": t.voice} for t in get_tones().values()],
        "prix": {
            "lu_le": gemini_live.PRICES_READ_ON,
            "audio_entree_min": gemini_live.PRICE_AUDIO_IN_MIN,
            "audio_sortie_min": gemini_live.PRICE_AUDIO_OUT_MIN,
            "texte_entree_m": gemini_live.PRICE_TEXT_IN,
        },
    }


async def _pump(ws: WebSocket, exchange: LiveExchange) -> None:
    try:
        async for event in exchange.run():
            if event.kind == "audio":
                await ws.send_bytes(event.audio)
            elif event.kind == "done":
                usage = exchange.usage
                await ws.send_json(
                    {
                        "type": "done",
                        "audio_entree_s": round(usage.audio_in_s, 2),
                        "audio_sortie_s": round(usage.audio_out_s, 2),
                        "jetons": usage.tokens,
                        "cout": round(usage.cost(), 5),
                    }
                )
            else:
                await ws.send_json({"type": event.kind, "texte": event.text})
    except ProviderError as exc:
        await ws.send_json({"type": "error", "message": str(exc)})


@router.websocket("/ws")
async def live_ws(ws: WebSocket, live: Annotated[GeminiLive | None, Depends(live_adapter)]) -> None:
    await ws.accept()
    if live is None:
        await ws.send_json({"type": "error", "message": "GEMINI_API_KEY manquante"})
        await ws.close()
        return
    try:
        start = await ws.receive_json()
    except (WebSocketDisconnect, ValueError):
        return
    tones_ = get_tones()
    tone = tones_.get(str(start.get("ton", DEFAULT_TONE)), tones_[DEFAULT_TONE])
    board = start.get("tableau") if isinstance(start.get("tableau"), list) else []
    exchange = live.exchange(
        tone.voice,
        instructions(
            tone,
            subject=str(start.get("sujet", "")),
            tutor=str(start.get("tuteur", "") or "le tuteur"),
            board=[b for b in board if isinstance(b, dict)],
        ),
    )
    pump = asyncio.create_task(_pump(ws, exchange))
    try:
        while not pump.done():
            receive = asyncio.create_task(ws.receive())
            finished, _ = await asyncio.wait({receive, pump}, return_when=asyncio.FIRST_COMPLETED)
            if receive not in finished:
                receive.cancel()
                break
            message = receive.result()
            if message["type"] == "websocket.disconnect":
                exchange.cancel()
                pump.cancel()
                return
            if message.get("bytes"):
                exchange.push(message["bytes"])
            elif message.get("text"):
                data = json.loads(message["text"])
                kind = data.get("type")
                if kind == "texte" and str(data.get("texte", "")).strip():
                    exchange.say(str(data["texte"])[:2000])
                elif kind == "end":
                    exchange.finish()
                elif kind == "cancel":
                    exchange.cancel()
                    pump.cancel()
                    break
        await asyncio.gather(pump, return_exceptions=True)
        await ws.close()
    except (WebSocketDisconnect, RuntimeError):
        exchange.cancel()
        pump.cancel()
