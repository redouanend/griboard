"""Speechify adapter (REST `POST /v1/audio/speech`, Simba models).

Reached only through `LimitedTTS`. Bearer key. MP3 out; word timings from `speech_marks`
(chunks with `value`, `start_time` and `end_time` in milliseconds); the response states the
billed characters (`billable_characters_count`).
"""

import base64
from typing import Any

import httpx2 as httpx

from app.providers._http import get_json, new_client, post_json
from app.providers.audio import mp3_duration
from app.providers.errors import ProviderConfigError
from app.providers.tts import TTSRequest, TTSResult, VoiceInfo, WordTiming

DEFAULT_MODEL = "simba-3.5"
DEFAULT_VOICE = "romain-agent"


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
            "input": request.text,
            "voice_id": request.voice or DEFAULT_VOICE,
            "audio_format": "mp3",
            "model": request.model or DEFAULT_MODEL,
            "language": request.language,
        }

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
