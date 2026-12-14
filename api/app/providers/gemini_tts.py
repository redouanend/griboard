"""Gemini TTS adapter (Gemini 3.8 Flash TTS and Flash-Lite TTS, Interactions API).

Reached only through `LimitedTTS`. `POST /v1beta/interactions` with `x-goog-api-key`,
`response_format: {"type": "audio"}` and `generation_config.speech_config: [{"voice": …}]`
(documentation read on 02/12/2026). The unary answer is a WAV (24 kHz, mono, 16 bits),
base64 in `steps[].content[].data` (step `model_output`, content `audio`); raw PCM
(`audio/l16`) is wrapped in a WAV header. The language is detected from the text; the tone
can be given as `speech_metadata.style`. No word timings.

SV4: the voice's default style (config/voix.toml `style`) and the emotion of one sentence
(`TTSRequest.emotion`, from `[emotions]` of the same file) go together in that one `style`
(the text itself is a verbatim transcript: no stage direction in it). Same request for Gemini
3.8 Flash-Lite TTS (`gemini-3.8-flash-lite-tts`: same schema, model changed only; docs read on
14/12/2026); the docs give no word timings for either.

SV5, streaming (docs read on 14/12/2026: ai.google.dev « Speech generation » and « Streaming
interactions »): the same request with `"stream": true` answers in server-sent events
(`event: <type>` / `data: {…, "event_type": …}`): `interaction.created`, `step.start`,
`step.delta` (`delta.type == "audio"`, `delta.data`: base64 of raw PCM 16 bits 24 kHz mono,
`audio/l16`, no header), `step.stop`, `interaction.completed` (`interaction.usage`), `error`
(`error.code`, `error.message`), then `data: [DONE]`. Unknown events are skipped. The docs
show streaming with Flash TTS; the model page of Flash-Lite TTS does not list it either way
(the measure `cli voix latence` tells). Flash-Lite TTS is not a Live API model.

Billing: input text tokens + output audio tokens (25 per second of audio). When the answer
does not count them, the registry computes them from the text and the audio duration.
"""

import base64
from collections.abc import AsyncIterator
from typing import Any

import httpx2 as httpx

from app.providers._http import new_client, post_json, post_sse
from app.providers.audio import wav_duration, wav_from_pcm
from app.providers.errors import ProviderConfigError, ProviderHTTPError
from app.providers.tts import TTSChunk, TTSRequest, TTSResult, VoiceInfo, streamed_result

DEFAULT_MODEL = "gemini-3.8-flash-tts"
DEFAULT_VOICE = "Charon"
STREAM_RATE = 24_000  # Hz, PCM 16 bits mono of a streamed answer (`audio/l16`)

# The 30 prebuilt voices (multilingual) and their description on the documentation page
PREBUILT = {
    "Zephyr": "Bright",
    "Puck": "Upbeat",
    "Charon": "Informative",
    "Kore": "Firm",
    "Fenrir": "Excitable",
    "Leda": "Youthful",
    "Orus": "Firm",
    "Aoede": "Breezy",
    "Callirrhoe": "Easy-going",
    "Autonoe": "Bright",
    "Enceladus": "Breathy",
    "Iapetus": "Clear",
    "Umbriel": "Easy-going",
    "Algieba": "Smooth",
    "Despina": "Smooth",
    "Erinome": "Clear",
    "Algenib": "Gravelly",
    "Rasalgethi": "Informative",
    "Laomedeia": "Upbeat",
    "Achernar": "Soft",
    "Alnilam": "Firm",
    "Schedar": "Even",
    "Gacrux": "Mature",
    "Pulcherrima": "Forward",
    "Achird": "Friendly",
    "Zubenelgenubi": "Casual",
    "Vindemiatrix": "Gentle",
    "Sadachbia": "Lively",
    "Sadaltager": "Knowledgeable",
    "Sulafat": "Warm",
}


def _audio_parts(payload: Any) -> list[dict[str, Any]]:
    """Every `{"type": "audio", "data": …}` object of the answer, wherever it sits."""
    found: list[dict[str, Any]] = []
    if isinstance(payload, dict):
        if payload.get("type") == "audio" and isinstance(payload.get("data"), str):
            found.append(payload)
        for key, value in payload.items():
            if key != "input":
                found.extend(_audio_parts(value))
    elif isinstance(payload, list):
        for value in payload:
            found.extend(_audio_parts(value))
    return found


def _tokens(usage: dict[str, Any]) -> tuple[int, int]:
    """(input text tokens, output audio tokens) when the answer counts them, else zeros."""
    inp = out = 0
    for key, value in usage.items():
        if not isinstance(value, int | float):
            continue
        k = key.lower()
        if "input" in k and "token" in k and "cached" not in k:
            inp = max(inp, int(value))
        elif "output" in k and "token" in k:
            out = max(out, int(value))
    return inp, out


class GeminiTTS:
    name = "gemini"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://generativelanguage.googleapis.com",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("GEMINI_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.client = new_client(transport)

    @property
    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self.api_key}

    @staticmethod
    def style(request: TTSRequest) -> str:
        """SV4: the delivery instruction: the voice's style, then this sentence's emotion."""
        return " ".join(part.strip() for part in (request.style, request.emotion) if part.strip())

    @classmethod
    def body(cls, request: TTSRequest) -> dict[str, Any]:
        content: dict[str, Any] = {"type": "text", "text": request.text}
        style = cls.style(request)
        if style:
            content["annotations"] = [{"type": "speech_metadata", "style": style}]
        return {
            "model": request.model or DEFAULT_MODEL,
            "input": [{"type": "user_input", "content": [content]}],
            "response_format": {"type": "audio", "mime_type": "audio/wav"},
            "generation_config": {"speech_config": [{"voice": request.voice or DEFAULT_VOICE}]},
        }

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        url = f"{self.base_url}/v1beta/interactions"
        payload = await post_json(self.client, self.name, url, self.body(request), self._headers)
        parts = _audio_parts(payload)
        if not parts:
            raise ProviderHTTPError(502, "gemini: no audio in the answer")
        audio = b"".join(base64.b64decode(p["data"]) for p in parts)
        mime = str(parts[0].get("mime_type") or parts[0].get("mimeType") or "audio/wav").lower()
        if not audio.startswith(b"RIFF"):  # raw PCM (audio/l16)
            audio = wav_from_pcm(audio)
        usage = payload.get("usage") or payload.get("usageMetadata") or {}
        inp, out = _tokens(usage)
        return TTSResult(
            audio=audio,
            mime_type="audio/wav",
            duration_s=wav_duration(audio),
            words=[],
            input_tokens=inp,
            audio_tokens=out,
            model=payload.get("model") or request.model or DEFAULT_MODEL,
            raw_usage={"mime": mime, **usage},
        )

    @classmethod
    def stream_body(cls, request: TTSRequest) -> dict[str, Any]:
        """SV5: the same request, streamed, as raw PCM (the default of a stream)."""
        body = cls.body(request)
        body["response_format"] = {"type": "audio", "mime_type": "audio/l16"}
        body["stream"] = True
        return body

    async def stream(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """SV5: the sound piece by piece as Gemini sends it, then the whole sentence."""
        url = f"{self.base_url}/v1beta/interactions"
        pieces: list[bytes] = []
        usage: dict[str, Any] = {}
        model = request.model or DEFAULT_MODEL
        events = post_sse(self.client, self.name, url, self.stream_body(request), self._headers)
        async for event in events:
            kind = event.get("event_type", "")
            if kind == "error" or ("error" in event and not kind):
                error = event.get("error") or {}
                code = error.get("code")
                status = code if isinstance(code, int) and 400 <= code < 600 else 502
                raise ProviderHTTPError(status, f"gemini: {str(error.get('message'))[:300]}")
            delta = event.get("delta") or {}
            if kind == "step.delta" and delta.get("type") == "audio" and delta.get("data"):
                pcm = base64.b64decode(delta["data"])
                if pcm.startswith(b"RIFF"):  # a WAV piece: its samples only
                    pcm = pcm[pcm.find(b"data") + 8 :] if b"data" in pcm[:64] else pcm[44:]
                if pcm:
                    pieces.append(pcm)
                    yield TTSChunk(pcm, STREAM_RATE)
            elif kind == "interaction.completed":
                interaction = event.get("interaction") or {}
                usage = interaction.get("usage") or {}
                model = interaction.get("model") or model
        if not pieces:
            raise ProviderHTTPError(502, "gemini: no audio in the stream")
        inp, out = _tokens(usage)
        yield TTSChunk(
            result=streamed_result(
                pieces,
                STREAM_RATE,
                input_tokens=inp,
                audio_tokens=out,
                model=model,
                raw_usage={"mime": "audio/l16", "flux": True, **usage},
            )
        )

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        return [VoiceInfo(name, name, "", "multilingue", d) for name, d in PREBUILT.items()]
