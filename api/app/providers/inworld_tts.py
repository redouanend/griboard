"""Inworld adapter (REST `POST /tts/v1/voice`, TTS-2 and TTS-2 Flash; SV2: TTS-1.5 Max and
Mini, `inworld-tts-1.5-max` / `inworld-tts-1.5-mini`, same request, chosen by `modelId`).

Reached only through `LimitedTTS`. `Authorization: Basic <key>` (the Base64 credential of
the portal, as is). MP3 out; word timings from `timestampInfo.wordAlignment`
(`timestampType: WORD`); billed characters in `usage.processedCharactersCount`.
"""

import base64
from typing import Any

import httpx2 as httpx

from app.providers._http import get_json, new_client, post_json
from app.providers.audio import mp3_duration
from app.providers.errors import ProviderConfigError
from app.providers.tts import TTSRequest, TTSResult, VoiceInfo, WordTiming

DEFAULT_MODEL = "inworld-tts-2-flash"
DEFAULT_VOICE = "Alain"
# SV4: the models that take a delivery instruction in square brackets before the text
# (steering, in English); TTS-2 Flash and 1.5 ignore instruction tags (docs read on 14/12/2026)
STEERING_MODELS = ("inworld-tts-2",)


def words_of(info: dict[str, Any] | None) -> list[WordTiming]:
    align = (info or {}).get("wordAlignment") or {}
    words = align.get("words") or []
    starts = align.get("wordStartTimeSeconds") or []
    ends = align.get("wordEndTimeSeconds") or []
    return [
        WordTiming(str(w), float(s), float(e)) for w, s, e in zip(words, starts, ends, strict=False)
    ]


class InworldTTS:
    name = "inworld"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.inworld.ai",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("INWORLD_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.client = new_client(transport)

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Basic {self.api_key}"}

    @staticmethod
    def body(request: TTSRequest) -> dict:
        model = request.model or DEFAULT_MODEL
        text = request.text
        if request.emotion and model in STEERING_MODELS:  # SV4: steering, before the text
            text = f"[{request.emotion.strip().strip('[]')}] {text}"
        return {
            "text": text,
            "voiceId": request.voice or DEFAULT_VOICE,
            "modelId": model,
            "language": request.language,
            "audioConfig": {"audioEncoding": "MP3"},
            "timestampType": "WORD",
        }

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        url = f"{self.base_url}/tts/v1/voice"
        payload = await post_json(self.client, self.name, url, self.body(request), self._headers)
        audio = base64.b64decode(payload.get("audioContent", ""))
        words = words_of(payload.get("timestampInfo"))
        usage = payload.get("usage") or {}
        duration = mp3_duration(audio) or (words[-1].end_s if words else 0.0)
        return TTSResult(
            audio=audio,
            mime_type="audio/mpeg",
            duration_s=duration,
            words=words,
            billed_chars=int(usage.get("processedCharactersCount") or len(request.text)),
            model=usage.get("modelId") or request.model or DEFAULT_MODEL,
            raw_usage=usage,
        )

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        """The voices of a language (AIP-160 `filter`, docs of the Voice API read on 14/12/2026);
        SV3: an empty language lists them all (TTS-2 voices speak French « cross-lingual »)."""
        url = f"{self.base_url}/voices/v1/voices"
        lang = language.split("-")[0]
        params = {"pageSize": "2000"}
        if lang:
            params["filter"] = f'lang_code = "{lang}"'
        payload = await get_json(self.client, self.name, url, self._headers, params)
        return [
            VoiceInfo(
                v.get("voiceId", ""),
                v.get("displayName", ""),
                v.get("gender", ""),
                v.get("langCode") or v.get("languageCode", ""),
                v.get("ageGroup", ""),
            )
            for v in payload.get("voices", [])
        ]
