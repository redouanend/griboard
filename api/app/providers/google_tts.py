"""Google Cloud Text-to-Speech adapter (REST v1 `text:synthesize`, WaveNet and Neural2).

Reached only through `LimitedTTS`. Key restricted to the Text-to-Speech API, sent in
`x-goog-api-key`. MP3 out; no word timings (v1beta1 only gives `<mark>` timepoints, and the
SSML tags would be billed): they will come from an alignment.
"""

import base64
import re

import httpx2 as httpx

from app.providers._http import get_json, new_client, post_json
from app.providers.audio import mp3_duration
from app.providers.errors import ProviderConfigError
from app.providers.tts import TTSRequest, TTSResult, VoiceInfo

DEFAULT_VOICE = "fr-FR-Wavenet-G"
# S13f: pitch in semitones (`hauteur = "+4st"`), audioConfig.pitch in [-20, 20]; WaveNet and
# Neural2 only (Chirp 3 HD voices ignore or refuse it)
PITCH = re.compile(r"([+-]?\d+(?:\.\d+)?)st")


class GoogleTTS:
    name = "google"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://texttospeech.googleapis.com",
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("GOOGLE_TTS_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.client = new_client(transport)

    @property
    def _headers(self) -> dict[str, str]:
        return {"x-goog-api-key": self.api_key}

    @staticmethod
    def body(request: TTSRequest) -> dict:
        voice = request.voice or DEFAULT_VOICE
        parts = voice.split("-")
        language = "-".join(parts[:2]) if len(parts) >= 3 else request.language
        audio: dict = {"audioEncoding": "MP3"}
        found = PITCH.fullmatch(request.pitch or "")
        if found and "Chirp" not in voice:
            audio["pitch"] = max(-20.0, min(20.0, float(found.group(1))))
        return {
            "input": {"text": request.text},
            "voice": {"languageCode": language, "name": voice},
            "audioConfig": audio,
        }

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        url = f"{self.base_url}/v1/text:synthesize"
        payload = await post_json(self.client, self.name, url, self.body(request), self._headers)
        audio = base64.b64decode(payload.get("audioContent", ""))
        return TTSResult(
            audio=audio,
            mime_type="audio/mpeg",
            duration_s=mp3_duration(audio),
            words=[],
            billed_chars=len(request.text),
            model=request.voice or DEFAULT_VOICE,
        )

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        url = f"{self.base_url}/v1/voices"
        payload = await get_json(
            self.client, self.name, url, self._headers, {"languageCode": language}
        )
        return [
            VoiceInfo(
                v.get("name", ""),
                v.get("name", ""),
                str(v.get("ssmlGender", "")).lower(),
                ",".join(v.get("languageCodes", [])),
                f"{v.get('naturalSampleRateHertz', '')} Hz",
            )
            for v in payload.get("voices", [])
        ]
