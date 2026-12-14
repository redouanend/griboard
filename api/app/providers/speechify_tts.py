"""Speechify adapter (REST `POST /v1/audio/speech`, Simba models).

Reached only through `LimitedTTS`. Bearer key. MP3 out; word timings from `speech_marks`
(chunks with `value`, `start_time` and `end_time` in milliseconds); the response states the
billed characters (`billable_characters_count`).

SV5, streaming (docs read on 14/12/2026, « v1/audio/stream »): `POST /v1/audio/stream`, same
input, voice and model, `Accept: audio/pcm`: raw audio bytes over chunked transfer
(`audio/L16`, 16 bits little-endian, 24 kHz mono), no word timings, no billed count (the text
is counted). Used to measure the first sound (`cli voix latence`).
"""

import base64
import re
from collections.abc import AsyncIterator
from typing import Any
from xml.sax.saxutils import escape

import httpx2 as httpx

from app.providers._http import get_json, new_client, post_json, post_stream
from app.providers.audio import mp3_duration
from app.providers.errors import ProviderConfigError, ProviderHTTPError
from app.providers.tts import (
    TTSChunk,
    TTSRequest,
    TTSResult,
    VoiceInfo,
    WordTiming,
    streamed_result,
)

DEFAULT_MODEL = "simba-3.5"
DEFAULT_VOICE = "romain-agent"
STREAM_RATE = 24_000  # Hz, `audio/pcm` of /v1/audio/stream
# S12b: SSML pitch, applied by Simba 3.x (docs.speechify.ai, SSML, read on 03/12/2026): a
# named value or a percentage from -83% to +100%; the tags are not billed
PITCH = r"(x-low|low|medium|default|high|x-high|[+-]?\d{1,3}%)"


# S13u: SSML rate (docs.speechify.ai, SSML guide, read on 07/12/2026): named or -50% to +9900%
RATE = r"(x-slow|slow|medium|fast|x-fast|[+-]?\d{1,4}%)"


def ssml_input(text: str, pitch: str, rate: str = "") -> str:
    """The text, or the text in `<speak><prosody …>` when a valid pitch or rate is given."""
    attrs = []
    if pitch and re.fullmatch(PITCH, pitch):
        attrs.append(f'pitch="{pitch}"')
    if rate and re.fullmatch(RATE, rate):
        attrs.append(f'rate="{rate}"')
    if not attrs:
        return text
    return f"<speak><prosody {' '.join(attrs)}>{escape(text)}</prosody></speak>"


def words_of(marks: dict[str, Any] | None) -> list[WordTiming]:
    out = []
    for chunk in (marks or {}).get("chunks") or []:
        value = str(chunk.get("value", "")).strip()
        if not value or chunk.get("type") not in (None, "word"):
            continue
        out.append(
            WordTiming(
                value,
                float(chunk.get("start_time", 0)) / 1000,
                float(chunk.get("end_time", 0)) / 1000,
            )
        )
    return out


class SpeechifyTTS:
    name = "speechify"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.speechify.ai",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("SPEECHIFY_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.client = new_client(transport)

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    @staticmethod
    def body(request: TTSRequest) -> dict:
        return {
            "input": ssml_input(request.text, request.pitch, request.rate),
            "voice_id": request.voice or DEFAULT_VOICE,
            "audio_format": "mp3",
            "model": request.model or DEFAULT_MODEL,
            "language": request.language,
        }

    async def stream(self, request: TTSRequest) -> AsyncIterator[TTSChunk]:
        """SV5: the raw PCM as it comes (an odd byte waits for the next piece), then the whole."""
        url = f"{self.base_url}/v1/audio/stream"
        body = self.body(request)
        body.pop("audio_format", None)
        headers = {**self._headers, "Accept": "audio/pcm"}
        pieces: list[bytes] = []
        rest = b""
        async for chunk in post_stream(self.client, self.name, url, body, headers):
            data = rest + chunk
            cut = len(data) // 2 * 2
            rest = data[cut:]
            if cut:
                pieces.append(data[:cut])
                yield TTSChunk(data[:cut], STREAM_RATE)
        if not pieces:
            raise ProviderHTTPError(502, "speechify: no audio in the stream")
        yield TTSChunk(
            result=streamed_result(
                pieces, STREAM_RATE, billed_chars=len(request.text), model=body["model"]
            )
        )

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        url = f"{self.base_url}/v1/audio/speech"
        payload = await post_json(self.client, self.name, url, self.body(request), self._headers)
        audio = base64.b64decode(payload.get("audio_data", ""))
        words = words_of(payload.get("speech_marks"))
        duration = mp3_duration(audio) or (words[-1].end_s if words else 0.0)
        return TTSResult(
            audio=audio,
            mime_type="audio/mpeg",
            duration_s=duration,
            words=words,
            billed_chars=int(payload.get("billable_characters_count") or len(request.text)),
            model=request.model or DEFAULT_MODEL,
        )

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        url = f"{self.base_url}/v1/voices"
        params = {"locale": language.split("-")[0], "limit": "200"}
        payload = await get_json(self.client, self.name, url, self._headers, params)
        return [
            VoiceInfo(
                v.get("id", ""),
                v.get("display_name", ""),
                v.get("gender", ""),
                v.get("locale", ""),
                ",".join(m.get("name", "") for m in v.get("models") or []),
            )
            for v in payload.get("voices", [])
        ]
