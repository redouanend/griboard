"""Gemini Live adapter (S13t): one spoken exchange with Gribou, opened while the student speaks.

The single place that talks to the Gemini Live API (WebSocket `BidiGenerateContent`). It is
reached only through `LiveExchange.run`, which goes through the provider's `CallLimiter`
(`limits.py`): a slot is held for the whole exchange, the setup has the first-chunk timeout
and is retried on 429/5xx, each next server message has `provider_timeout_s`, and the whole
exchange is capped by `live_max_s`.

Wire format (documentation read on 06/12/2026, ai.google.dev → aistudio.google.com/docs/live-api):
- endpoint `wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.
  GenerativeService.BidiGenerateContent`, key in the `x-goog-api-key` header;
- first message `{"setup": {"model", "generationConfig": {"responseModalities": ["AUDIO"],
  "speechConfig": …}, "systemInstruction", "inputAudioTranscription", "outputAudioTranscription"}}`,
  answered by `{"setupComplete": {}}`;
- input: `{"realtimeInput": {"audio": {"data": <base64 PCM 16 bits 16 kHz>, "mimeType":
  "audio/pcm;rate=16000"}}}`, then `{"realtimeInput": {"audioStreamEnd": true}}`;
- output: `serverContent.modelTurn.parts[].inlineData.data` (PCM 16 bits 24 kHz),
  `serverContent.inputTranscription.text`, `serverContent.outputTranscription.text`,
  `serverContent.turnComplete`, `usageMetadata`.

Prices (official page read on 06/12/2026, `gemini-4-live`, paid tier): input text 0.75 $/M,
input audio 3.00 $/M or 0.005 $/min, output text 4.50 $/M, output audio 12.00 $/M or
0.018 $/min. The cost is computed from `usageMetadata` when given, else from the durations.
"""

import asyncio
import base64
import json
import time
from collections.abc import AsyncIterator, Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

from app.config import Settings
from app.providers.errors import ProviderConfigError, ProviderHTTPError
from app.providers.limits import CallLimiter, Priority, call_context

DEFAULT_MODEL = "gemini-4-live"
ENDPOINT = "/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
IN_RATE = 16_000  # Hz, PCM 16 bits mono sent to Gemini
OUT_RATE = 24_000  # Hz, PCM 16 bits mono received

# $ per 1M tokens and per minute (page read on 06/12/2026)
PRICE_TEXT_IN = 0.75
PRICE_TEXT_OUT = 4.50
PRICE_AUDIO_IN = 3.00
PRICE_AUDIO_OUT = 12.00
PRICE_AUDIO_IN_MIN = 0.005
PRICE_AUDIO_OUT_MIN = 0.018
PRICES_READ_ON = "06/12/2026"


class Socket(Protocol):
    """The part of a WebSocket client connection the adapter uses (mocked in tests)."""

    async def send(self, message: str) -> None: ...
    async def recv(self) -> str | bytes: ...
    async def close(self) -> None: ...


Connect = Callable[[str, dict[str, str]], Awaitable[Socket]]


async def _connect_websockets(url: str, headers: dict[str, str]) -> Socket:
    """Real connection (`websockets`); an HTTP refusal becomes a `ProviderHTTPError`."""
    import websockets
    from websockets.exceptions import InvalidStatus

    try:
        return await websockets.connect(url, additional_headers=headers, max_size=None)
    except InvalidStatus as exc:
        raise ProviderHTTPError(
            exc.response.status_code, "gemini live: connection refused"
        ) from exc
    except OSError as exc:
        raise ProviderHTTPError(503, f"gemini live: {exc.__class__.__name__}") from exc


@dataclass
class LiveEvent:
    """One thing that happened in the exchange, forwarded to the browser."""

    kind: str  # ready | audio | heard | said | done
    audio: bytes = b""  # PCM 16 bits 24 kHz (kind == "audio")
    text: str = ""


@dataclass
class LiveUsage:
    audio_in_s: float = 0.0
    audio_out_s: float = 0.0
    tokens: dict[str, int] = field(default_factory=dict)

    def cost(self) -> float:
        """$ of the exchange: from the counted tokens if any, else from the durations."""
        t = self.tokens
        if t.get("audio_in") or t.get("audio_out"):
            return (
                t.get("text_in", 0) * PRICE_TEXT_IN
                + t.get("audio_in", 0) * PRICE_AUDIO_IN
                + t.get("text_out", 0) * PRICE_TEXT_OUT
                + t.get("audio_out", 0) * PRICE_AUDIO_OUT
            ) / 1e6
        text = t.get("text_in", 0) * PRICE_TEXT_IN / 1e6
        return (
            text
            + self.audio_in_s / 60 * PRICE_AUDIO_IN_MIN
            + self.audio_out_s / 60 * PRICE_AUDIO_OUT_MIN
        )


def _modality_tokens(details: Any) -> dict[str, int]:
    found: dict[str, int] = {}
    for item in details or []:
        if isinstance(item, dict):
            mod = str(item.get("modality", "")).upper()
            found[mod] = found.get(mod, 0) + int(item.get("tokenCount", 0) or 0)
    return found


def usage_tokens(meta: dict[str, Any]) -> dict[str, int]:
    """`usageMetadata` → {text_in, audio_in, text_out, audio_out}."""
    prompt = _modality_tokens(meta.get("promptTokensDetails"))
    answer = _modality_tokens(meta.get("responseTokensDetails"))
    tokens = {
        "text_in": prompt.get("TEXT", 0),
        "audio_in": prompt.get("AUDIO", 0),
        "text_out": answer.get("TEXT", 0),
        "audio_out": answer.get("AUDIO", 0),
    }
    if not any(tokens.values()):
        tokens["text_in"] = int(meta.get("promptTokenCount", 0) or 0)
    return tokens


class GeminiLive:
    name = "gemini_live"

    def __init__(
        self,
        api_key: str,
        limiter: CallLimiter,
        *,
        base_url: str = "wss://generativelanguage.googleapis.com",
        model: str = DEFAULT_MODEL,
        max_s: float = 60.0,
        connect: Connect | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("GEMINI_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.limiter = limiter
        self.url = base_url.replace("https://", "wss://").rstrip("/") + ENDPOINT
        self.model = model
        self.max_s = max_s
        self._connect = connect or _connect_websockets

    def setup(self, voice: str, instructions: str) -> dict[str, Any]:
        return {
            "setup": {
                "model": f"models/{self.model}",
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {
                        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}},
                        "languageCode": "fr-FR",
                    },
                },
                "systemInstruction": {"parts": [{"text": instructions}]},
                "inputAudioTranscription": {},
                "outputAudioTranscription": {},
            }
        }

    def exchange(self, voice: str, instructions: str) -> "LiveExchange":
        return LiveExchange(self, voice, instructions)


class LiveExchange:
    """One exchange: `push()` the student's audio, `finish()` at the end of speech, and
    iterate `run()` for the events (ready, heard, said, audio, done)."""

    def __init__(self, live: GeminiLive, voice: str, instructions: str) -> None:
        self.live = live
        self.voice = voice
        self.instructions = instructions
        self.usage = LiveUsage()
        self._outgoing: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()
        self._sent_in = 0  # bytes of input audio

    def push(self, pcm16k: bytes) -> None:
        if not pcm16k:
            return
        self._sent_in += len(pcm16k)
        data = base64.b64encode(pcm16k).decode()
        mime = f"audio/pcm;rate={IN_RATE}"
        self._outgoing.put_nowait({"realtimeInput": {"audio": {"data": data, "mimeType": mime}}})

    def say(self, text: str) -> None:
        """The student's words already recognised by the browser (the lesson): one text turn."""
        turn = {"role": "user", "parts": [{"text": text}]}
        self._outgoing.put_nowait({"clientContent": {"turns": [turn], "turnComplete": True}})

    def finish(self) -> None:
        self._outgoing.put_nowait({"realtimeInput": {"audioStreamEnd": True}})

    def cancel(self) -> None:
        self._outgoing.put_nowait(None)

    async def _session(self) -> AsyncIterator[LiveEvent]:
        live = self.live
        ws = await live._connect(live.url, {"x-goog-api-key": live.api_key})
        sender: asyncio.Task[None] | None = None
        try:
            await ws.send(json.dumps(live.setup(self.voice, self.instructions)))
            while True:  # wait for setupComplete (the "first chunk" of the limiter)
                first = json.loads(await ws.recv())
                if "setupComplete" in first:
                    break
            yield LiveEvent("ready")

            async def send_all() -> None:
                while (msg := await self._outgoing.get()) is not None:
                    await ws.send(json.dumps(msg))

            sender = asyncio.create_task(send_all())
            started = time.monotonic()
            while time.monotonic() - started < live.max_s:
                raw = await ws.recv()
                msg = json.loads(raw)
                if meta := msg.get("usageMetadata"):
                    self.usage.tokens = usage_tokens(meta)
                content = msg.get("serverContent") or {}
                if text := (content.get("inputTranscription") or {}).get("text"):
                    yield LiveEvent("heard", text=text)
                if text := (content.get("outputTranscription") or {}).get("text"):
                    yield LiveEvent("said", text=text)
                for part in (content.get("modelTurn") or {}).get("parts", []):
                    data = (part.get("inlineData") or {}).get("data")
                    if data:
                        pcm = base64.b64decode(data)
                        self.usage.audio_out_s += len(pcm) / 2 / OUT_RATE
                        yield LiveEvent("audio", audio=pcm)
                if content.get("turnComplete"):
                    break
        finally:
            if sender:
                sender.cancel()
            await ws.close()
            self.usage.audio_in_s = self._sent_in / 2 / IN_RATE
        yield LiveEvent("done")

    async def run(self) -> AsyncIterator[LiveEvent]:
        with call_context(priority=Priority.LIVE):
            async for event in self.live.limiter.stream(self._session):
                yield event


_LIMITER: CallLimiter | None = None


def get_live(settings: Settings | None = None) -> GeminiLive:
    """The live adapter, with one limiter shared by every exchange."""
    from app.config import get_settings

    global _LIMITER
    settings = settings or get_settings()
    if _LIMITER is None:
        _LIMITER = CallLimiter.from_settings("live", settings)
    return GeminiLive(
        settings.gemini_api_key,
        _LIMITER,
        base_url=settings.gemini_base_url,
        model=settings.live_model,
        max_s=settings.live_max_s,
    )
