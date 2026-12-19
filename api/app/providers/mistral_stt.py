"""Mistral Voxtral adapter (REST `POST /v1/audio/transcriptions`), the fallback of the
microphone (S12) when the browser has no speech recognition (Firefox).

Reached only through `LimitedSTT`. Bearer key, multipart (`file`, `model`, `language`); the
answer gives `text` and `usage.prompt_audio_seconds` (billed audio). Model
`voxtral-mini-transcribe-3` at 0.0035 $ per minute (model card, read on 03/12/2026). The
commercial terms (section 4.2, 25/09/2026) say customer data is not used for training unless
the customer opted in. The audio is sent once, never kept nor logged here.
"""

import httpx2 as httpx

from app.providers._http import _raise_for, _translate, new_client
from app.providers.errors import ProviderConfigError
from app.providers.stt import STTRequest, STTResult

DEFAULT_MODEL = "voxtral-mini-transcribe-3"
PRICE_PER_MIN = 0.0035


# MIC1: the file name Mistral reads the format from (`audio/mp4` is AAC in MP4: m4a)
EXTENSIONS = {"mp4": "m4a", "mpeg": "mp3", "x-m4a": "m4a"}


class MistralSTT:
    name = "mistral"

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.mistral.ai",
        model: str = DEFAULT_MODEL,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        if not api_key:
            raise ProviderConfigError("MISTRAL_API_KEY is empty (see .env.example)")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.client = new_client(transport)

    async def transcribe(self, request: STTRequest) -> STTResult:
        url = f"{self.base_url}/v1/audio/transcriptions"
        ext = request.mime_type.split("/")[-1].split(";")[0] or "webm"
        ext = EXTENSIONS.get(ext, ext)  # MIC1: iPhone records AAC in MP4 (an .m4a file)
        files = {"file": (f"reponse.{ext}", request.audio, request.mime_type)}
        data = {"model": self.model, "language": request.language}
        headers = {"Authorization": f"Bearer {self.api_key}"}
        try:
            response = await self.client.post(url, files=files, data=data, headers=headers)
            await _raise_for(response, self.name)
            payload = response.json()
        except httpx.HTTPError as exc:
            raise _translate(exc, self.name) from exc
        seconds = float((payload.get("usage") or {}).get("prompt_audio_seconds") or 0.0)
        return STTResult(
            text=str(payload.get("text") or "").strip(),
            language=request.language,
            seconds=seconds,
            cost_usd=round(seconds / 60 * PRICE_PER_MIN, 6),
        )
