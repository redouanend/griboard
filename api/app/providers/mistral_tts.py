"""Mistral Voxtral TTS adapter (REST `POST /v1/audio/speech`), SV2.

Reached only through `LimitedTTS` (call limits, timeout, new attempts on 429/5xx). Bearer key
(`MISTRAL_API_KEY`, the same key as the microphone fallback); JSON body `model`, `input`,
`voice_id`, `response_format: "mp3"`; the answer gives the audio as base64 in `audio_data`
(docs.mistral.ai, API reference « audio/speech », read on 14/12/2026).

Model `voxtral-mini-tts-3-0` (aliases `voxtral-mini-tts-3`, `voxtral-mini-tts-latest`), 13 $
per million characters on the pricing page of 14/12/2026 (the older `voxtral-mini-tts-2603`,
deprecated since 31/10/2026, was 0.016 $ per 1 000 characters). Preset French voices of
Voxtral 3: Marie (`voice_592`), Manon, Lea, Camille, all female.

No word timings in the answer (nor in the streamed events): like Gemini, `words` stays empty
and the player estimates the timings over the audio duration (`horodatage = false` in
config/voix.toml). Billed by the characters of the text.
"""

import base64
from typing import Any

import httpx2 as httpx

from app.providers._http import get_json, new_client, post_json
from app.providers.audio import mp3_duration
from app.providers.errors import ProviderConfigError, ProviderHTTPError
from app.providers.tts import TTSRequest, TTSResult, VoiceInfo

DEFAULT_MODEL = "voxtral-mini-tts-3-0"
DEFAULT_VOICE = "voice_592"  # Marie, French preset voice of Voxtral 3
VOICE_PAGES = 10  # `voix lister`: at most this many pages of 100 voices


class MistralTTS:
    name = "mistral"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.mistral.ai",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("MISTRAL_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.client = new_client(transport)

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.api_key}"}

    @staticmethod
    def body(request: TTSRequest) -> dict[str, Any]:
        return {
            "model": request.model or DEFAULT_MODEL,
            "input": request.text,
            "voice_id": request.voice or DEFAULT_VOICE,
            "response_format": "mp3",
        }

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        url = f"{self.base_url}/v1/audio/speech"
        payload = await post_json(self.client, self.name, url, self.body(request), self._headers)
        audio = base64.b64decode(payload.get("audio_data") or "")
        if not audio:
            # a 200 without audio: retried like a server error by the limiter
            raise ProviderHTTPError(502, f"{self.name}: answer without audio_data")
        usage = payload.get("usage") or {}
        return TTSResult(
            audio=audio,
            mime_type="audio/mpeg",
            duration_s=mp3_duration(audio),
            words=[],  # no word timings: estimated by the player (like Gemini)
            billed_chars=len(request.text),
            model=request.model or DEFAULT_MODEL,
            raw_usage=usage if isinstance(usage, dict) else {},
        )

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        """The preset voices speaking `language` (GET /v2/audio/voices, cursor pages)."""
        url = f"{self.base_url}/v2/audio/voices"
        lang = language.split("-")[0].lower()
        found: list[VoiceInfo] = []
        token = ""
        for _ in range(VOICE_PAGES):
            params = {"page_size": "100", "type": "preset"}
            if token:
                params["page_token"] = token
            payload = await get_json(self.client, self.name, url, self._headers, params)
            for v in payload.get("data") or []:
                langs = [str(x).lower() for x in v.get("languages") or []]
                if langs and not any(x.split("_")[0].split("-")[0] == lang for x in langs):
                    continue
                found.append(
                    VoiceInfo(
                        str(v.get("id", "")),
                        str(v.get("name", "")),
                        str(v.get("gender") or ""),
                        ",".join(langs),
                        str(v.get("description") or ""),
                    )
                )
            token = payload.get("next_page_token") or ""
            if not token:
                break
        return found
