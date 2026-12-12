"""STT1: speech recognition in a stream (Soniox, Voxtral Realtime), behind the STT module.

The browser opens the provider's WebSocket itself, only while the student speaks (its voice
detection), with a **temporary token** given by our API (`ticket()`): the key never leaves the
server. The server side (`run()`) streams a recording at the speed of speech: the bench of the
40 recordings (`app.generation.banc_stt`) and the tests (a fake socket). `transcribe()` keeps
the fallback of the microphone (a short recording sent to our API) working with these
providers too.

Every call (token, stream, transcription) goes through `LimitedSTT` (app/providers/stt.py):
concurrency, timeout and retries of 429/5xx. Prices read on 12/12/2026: Soniox real-time
0.12 $ per hour of audio sent (soniox.com/pricing), Voxtral Mini Transcribe Realtime
0.008 $ per minute (docs.mistral.ai, model card). Both bill the audio sent: nothing is sent in
the silence.

Protocols (docs read on 12/12/2026):
- Soniox: `wss://stt-rt.soniox.com/transcribe-websocket`, a JSON config first (model,
  `pcm_s16le` 16 kHz mono, `language_hints`, endpoint detection), then binary audio; answers
  `{"tokens": [{"text", "is_final"}]}`; `<end>` (endpoint: the student stopped) and `<fin>`
  (after `{"type": "finalize"}`) are marker tokens; an empty text frame ends the stream, the
  last answer has `"finished": true`. Temporary key: `POST /v1/auth/temporary-api-key`,
  passed by the browser as the WebSocket protocols `["soniox-api-key", key]`.
- Voxtral Realtime: `wss://api.mistral.ai/v1/audio/transcriptions/realtime?model=…`,
  `session.update` first (language, `target_streaming_delay_ms`, `turn_detection`), then
  `input_audio.append` (base64 PCM 16 kHz), `input_audio.end`; answers
  `transcription.text.delta` (never corrected), `turn.end`, `transcription.done`, `error`.
  Temporary token: `POST /v1/client/sessions` (`purpose` realtime), passed as the WebSocket
  protocols `["realtime", token]`.
"""

from __future__ import annotations

import asyncio
import base64
import json
import time
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Protocol

import httpx2 as httpx

from app.providers._http import new_client, post_json
from app.providers.errors import ProviderConfigError, ProviderHTTPError
from app.providers.stt import STTRequest, STTResult

RATE = 16_000  # Hz, PCM 16 bits mono, what the browser and the bench send
CHUNK_MS = 100
SONIOX_PRICE_PER_MIN = 0.12 / 60
MISTRAL_FLUX_PRICE_PER_MIN = 0.008
PRICES_READ_ON = "12/12/2026"
TOKEN_TTL_S = 60  # a token serves every utterance of the next minute
SESSION_MAX_S = 70  # one stream is never longer than an answer (MIC_MAX_MS) and a margin
WAIT_FINAL_S = 2.0  # after the end of the audio, the final text comes within this
# words of the lessons the recognition should prefer (Voxtral `context_bias`)
CONTEXT_BIAS = ["dérivée", "fonction", "équation", "x au carré", "Gribou", "tableau"]


class Socket(Protocol):
    """The part of a WebSocket client connection the adapters use (mocked in tests)."""

    async def send(self, message: str | bytes) -> None: ...
    async def recv(self) -> str | bytes: ...
    async def close(self) -> None: ...


Connect = Callable[[str, dict[str, str]], Awaitable[Socket]]


async def connect_websockets(url: str, headers: dict[str, str]) -> Socket:
    """Real connection (`websockets`); a refusal becomes a `ProviderHTTPError`."""
    import websockets
    from websockets.exceptions import InvalidStatus

    try:
        return await websockets.connect(url, additional_headers=headers, max_size=None)
    except InvalidStatus as exc:
        raise ProviderHTTPError(exc.response.status_code, "stt flux: connection refused") from exc
    except OSError as exc:
        raise ProviderHTTPError(503, f"stt flux: {exc.__class__.__name__}") from exc


@dataclass(frozen=True)
class StreamTicket:
    """What the browser needs to open the stream itself (never the key)."""

    provider: str
    url: str
    protocols: list[str]
    start: dict[str, Any]  # the first JSON message
    expires_s: int
    price_per_min: float

    def public(self) -> dict[str, Any]:
        return {
            "fournisseur": self.provider,
            "url": self.url,
            "protocoles": self.protocols,
            "debut": self.start,
            "expire_s": self.expires_s,
            "taux": RATE,
            "prix_minute_usd": self.price_per_min,
        }


@dataclass
class FluxRun:
    """One utterance streamed by the server (bench, tests). Times in seconds from the first
    chunk sent, on the clock of the audio sent at the speed of speech."""

    text: str = ""
    first_text_s: float | None = None  # first words (provisional) received
    end_s: float | None = None  # the provider said the student stopped (endpoint)
    final_s: float | None = None  # the final text complete
    audio_s: float = 0.0  # audio sent
    by_provider: bool = False  # the end decided by the provider (else: end of the audio)
    cost_usd: float = 0.0
    events: list[tuple[float, str, str]] = field(default_factory=list)


def chunks(pcm: bytes, chunk_ms: int = CHUNK_MS) -> list[bytes]:
    size = RATE * 2 * chunk_ms // 1000
    return [pcm[i : i + size] for i in range(0, len(pcm), size)]


def _seconds(pcm: bytes) -> float:
    return len(pcm) / (RATE * 2)


async def _send_paced(
    ws: Socket,
    parts: list[bytes],
    encode: Callable[[bytes], str | bytes],
    pace: float,
    run: FluxRun,
    stop: asyncio.Event,
) -> None:
    started = time.monotonic()
    for i, part in enumerate(parts):
        if stop.is_set():
            return
        await ws.send(encode(part))
        run.audio_s += len(part) / (RATE * 2)
        wait = started + (i + 1) * CHUNK_MS / 1000 * pace - time.monotonic()
        if wait > 0:
            await asyncio.sleep(wait)


class SonioxSTT:
    name = "soniox"
    price_per_min = SONIOX_PRICE_PER_MIN

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.soniox.com",
        ws_url: str = "wss://stt-rt.soniox.com/transcribe-websocket",
        model: str = "stt-rt-v6",
        end_ms: int = 500,
        transport: httpx.AsyncBaseTransport | None = None,
        connect: Connect | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("SONIOX_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.ws_url = ws_url
        self.model = model
        self.end_ms = min(3000, max(500, end_ms))
        self.client = new_client(transport)
        self._connect = connect or connect_websockets

    def config(self, audio_format: str = "pcm_s16le") -> dict[str, Any]:
        out: dict[str, Any] = {
            "model": self.model,
            "audio_format": audio_format,
            "language_hints": ["fr"],
            "enable_endpoint_detection": True,
            "max_endpoint_delay_ms": self.end_ms,
        }
        if audio_format.startswith("pcm"):
            out |= {"sample_rate": RATE, "num_channels": 1}
        return out

    async def ticket(self) -> StreamTicket:
        found = await post_json(
            self.client,
            self.name,
            f"{self.base_url}/v1/auth/temporary-api-key",
            {
                "usage_type": "transcribe_websocket",
                "expires_in_seconds": TOKEN_TTL_S,
                "max_session_duration_seconds": SESSION_MAX_S,
            },
            {"Authorization": f"Bearer {self.api_key}"},
        )
        key = str(found.get("api_key") or "")
        if not key:
            raise ProviderHTTPError(502, "soniox: no temporary key in the answer")
        return StreamTicket(
            self.name,
            self.ws_url,
            ["soniox-api-key", key],
            self.config(),
            TOKEN_TTL_S,
            self.price_per_min,
        )

    @staticmethod
    def read(msg: dict[str, Any], finals: list[str]) -> tuple[str, bool, bool]:
        """One answer: (provisional words, `<end>` seen, `<fin>` seen); final words appended
        to `finals`. An error answer raises."""
        if msg.get("error_code"):
            raise ProviderHTTPError(
                int(msg["error_code"]), f"soniox: {str(msg.get('error_message'))[:200]}"
            )
        provisional, end, fin = [], False, False
        for token in msg.get("tokens") or []:
            text = str(token.get("text") or "")
            if text == "<end>":
                end = True
            elif text == "<fin>":
                fin = True
            elif token.get("is_final"):
                finals.append(text)
            else:
                provisional.append(text)
        return "".join(provisional), end, fin

    async def run(self, pcm: bytes, pace: float = 1.0) -> FluxRun:
        run = FluxRun()
        ws = await self._connect(self.ws_url, {"Authorization": f"Bearer {self.api_key}"})
        stop = asyncio.Event()
        start = time.monotonic()
        sender: asyncio.Task[None] | None = None
        try:
            await ws.send(json.dumps(self.config()))
            sender = asyncio.create_task(_send_paced(ws, chunks(pcm), lambda b: b, pace, run, stop))
            finals: list[str] = []
            closing = False
            while True:
                if sender.done() and not closing:
                    sender.result()
                    closing = True  # the audio is over without an endpoint: finalize, end
                    await ws.send(json.dumps({"type": "finalize"}))
                    await ws.send("")
                timeout = WAIT_FINAL_S if closing else 0.05
                try:
                    raw = await asyncio.wait_for(ws.recv(), timeout)
                except TimeoutError:
                    if closing:
                        break
                    continue
                now = time.monotonic() - start
                msg = json.loads(raw)
                provisional, end, fin = self.read(msg, finals)
                if (finals or provisional) and run.first_text_s is None:
                    run.first_text_s = now
                run.events.append((now, "texte", "".join(finals) + provisional))
                if end and run.end_s is None:
                    run.end_s, run.by_provider = now, True
                    stop.set()
                    if not closing:
                        closing = True
                        await ws.send("")
                if (end or fin) and run.final_s is None:
                    run.final_s = now
                if msg.get("finished"):
                    break
            run.text = " ".join("".join(finals).split())
            if run.final_s is None:
                run.final_s = time.monotonic() - start
        finally:
            stop.set()
            if sender is not None and not sender.done():
                sender.cancel()
            await ws.close()
        run.cost_usd = round(run.audio_s / 60 * self.price_per_min, 6)
        return run

    async def transcribe(self, request: STTRequest) -> STTResult:
        """The fallback of the microphone: a short recording (webm, ogg, wav…) sent at once."""
        ws = await self._connect(self.ws_url, {"Authorization": f"Bearer {self.api_key}"})
        finals: list[str] = []
        try:
            await ws.send(json.dumps(self.config("auto")))
            for i in range(0, len(request.audio), 32_000):
                await ws.send(request.audio[i : i + 32_000])
            await ws.send("")
            while True:
                msg = json.loads(await asyncio.wait_for(ws.recv(), 30))
                self.read(msg, finals)
                if msg.get("finished"):
                    break
        finally:
            await ws.close()
        # the length of a compressed recording is not known here: ≈ 16 kB per second of Opus
        seconds = round(len(request.audio) / 16_000, 1)
        return STTResult(
            text=" ".join("".join(finals).split()),
            language=request.language,
            seconds=seconds,
            cost_usd=round(seconds / 60 * self.price_per_min, 6),
        )


class MistralFluxSTT:
    name = "mistral-flux"
    price_per_min = MISTRAL_FLUX_PRICE_PER_MIN

    def __init__(
        self,
        api_key: str,
        *,
        base_url: str = "https://api.mistral.ai",
        model: str = "voxtral-mini-transcribe-realtime-latest",
        end_ms: int = 500,
        delay_ms: int = 240,
        transport: httpx.AsyncBaseTransport | None = None,
        connect: Connect | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("MISTRAL_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.end_ms = max(100, end_ms)
        delay = max(80, min(1200, delay_ms))
        self.delay_ms = delay - delay % 80
        self.transport = transport
        self.client = new_client(transport)
        self._connect = connect or connect_websockets

    @property
    def ws_url(self) -> str:
        host = self.base_url.replace("https://", "wss://").replace("http://", "ws://")
        return f"{host}/v1/audio/transcriptions/realtime?model={self.model}"

    def config(self) -> dict[str, Any]:
        return {
            "type": "session.update",
            "session": {
                "language": "fr",
                "target_streaming_delay_ms": self.delay_ms,
                "context_bias": CONTEXT_BIAS,
                "turn_detection": {
                    "min_silence_ms": self.end_ms,
                    "end_timeout_ms": max(self.end_ms, 1500),
                },
            },
        }

    async def ticket(self) -> StreamTicket:
        found = await post_json(
            self.client,
            self.name,
            f"{self.base_url}/v1/client/sessions",
            {"purpose": "realtime", "model": self.model},
            {"Authorization": f"Bearer {self.api_key}"},
        )
        token = str((found.get("client_secret") or {}).get("value") or "")
        if not token:
            raise ProviderHTTPError(502, "mistral-flux: no client secret in the answer")
        return StreamTicket(
            self.name,
            self.ws_url,
            ["realtime", token],
            self.config(),
            TOKEN_TTL_S,
            self.price_per_min,
        )

    @staticmethod
    def read(msg: dict[str, Any]) -> tuple[str, str]:
        """One event: (kind, text): ("delta", words), ("fin_tour", ""), ("final", text), or
        ("", "") for the others. An error raises."""
        kind = msg.get("type")
        if kind == "error":
            err = msg.get("error") or {}
            code = err.get("code")
            status = code if isinstance(code, int) and 400 <= code < 600 else 502
            raise ProviderHTTPError(status, f"mistral-flux: {str(err.get('message'))[:200]}")
        if kind == "transcription.text.delta":
            return "delta", str(msg.get("text") or "")
        if kind == "turn.end":
            return "fin_tour", ""
        if kind == "transcription.done":
            return "final", str(msg.get("text") or "")
        return "", ""

    async def run(self, pcm: bytes, pace: float = 1.0) -> FluxRun:
        run = FluxRun()
        ws = await self._connect(self.ws_url, {"Authorization": f"Bearer {self.api_key}"})
        stop = asyncio.Event()
        start = time.monotonic()
        sender: asyncio.Task[None] | None = None

        def append(part: bytes) -> str:
            data = base64.b64encode(part).decode()
            return json.dumps({"type": "input_audio.append", "audio": data})

        try:
            await ws.send(json.dumps(self.config()))
            sender = asyncio.create_task(_send_paced(ws, chunks(pcm), append, pace, run, stop))
            text, closing = "", False
            while True:
                if sender.done() and not closing:
                    sender.result()
                    closing = True
                    await ws.send(json.dumps({"type": "input_audio.end"}))
                try:
                    raw = await asyncio.wait_for(ws.recv(), WAIT_FINAL_S if closing else 0.05)
                except TimeoutError:
                    if closing:
                        break
                    continue
                now = time.monotonic() - start
                kind, words = self.read(json.loads(raw))
                if kind == "delta":
                    text += words
                    if run.first_text_s is None and text.strip():
                        run.first_text_s = now
                    run.events.append((now, "texte", text))
                elif kind == "fin_tour" and run.end_s is None:
                    run.end_s, run.by_provider = now, True
                    stop.set()
                    if not closing:
                        closing = True
                        await ws.send(json.dumps({"type": "input_audio.end"}))
                elif kind == "final":
                    text = words or text
                    run.final_s = now
                    break
            run.text = " ".join(text.split())
            if run.final_s is None:
                run.final_s = time.monotonic() - start
        finally:
            stop.set()
            if sender is not None and not sender.done():
                sender.cancel()
            await ws.close()
        run.cost_usd = round(run.audio_s / 60 * self.price_per_min, 6)
        return run

    async def transcribe(self, request: STTRequest) -> STTResult:
        """The fallback of the microphone: Voxtral in batch (same key, same provider)."""
        from app.providers.mistral_stt import MistralSTT

        batch = MistralSTT(self.api_key, self.base_url, transport=self.transport)
        return await batch.transcribe(request)
