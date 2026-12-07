"""Pocket TTS adapter (Kyutai, open source, SV1): speech computed on our own CPU.

Reached only through `LimitedTTS`, like the remote voices. Nothing leaves the machine: no key,
no price (0 $), no pupil data sent to a provider. The package is an optional dependency
(`uv sync --extra voix-libres`): it pulls PyTorch, kept out of the API image and of the CI.

The model gives the audio only, no word timings: they are estimated here (each word gets a
share of the speech in proportion to its letters, see `estimate_words`), and the result says
so (`raw_usage["horodatage"] == "estime"`). Facts, licences and speed:
docs/recherche/voix-libres.md.
"""

import asyncio
import re
import threading
import time
from collections.abc import Callable
from typing import Any

from app.providers.audio import wav_from_pcm
from app.providers.errors import ProviderConfigError, ProviderError
from app.providers.tts import TTSRequest, TTSResult, VoiceInfo, WordTiming

DEFAULT_MODEL = "pocket-tts"
DEFAULT_LANGUAGE = "french"  # `load_model(language=…)`: "french" (6 layers) or "french_24l"
DEFAULT_VOICE = "estelle"  # predefined (CC0); a .wav path or hf:// URL clones a recording
INSTALL_HINT = "uv sync --extra voix-libres"
# A word's weight in the estimate: its letters and digits, plus a fixed share (short words
# still take time); a pause after , ; : and . ! ? (in weight units)
WORD_BASE = 2.0
PAUSE_COMMA = 3.0
PAUSE_STOP = 6.0
# The speech rarely fills the whole audio: a short silence at both ends (seconds, at most)
EDGE_S = 0.15


def estimate_words(text: str, duration_s: float) -> list[WordTiming]:
    """Word timings estimated from the text alone (no alignment): proportional to letters."""
    words = text.split()
    if not words or duration_s <= 0:
        return []
    edge = min(EDGE_S, duration_s * 0.05)
    span = duration_s - 2 * edge
    weights, pauses = [], []
    for w in words:
        weights.append(WORD_BASE + len(re.sub(r"\W", "", w)))
        pauses.append(PAUSE_STOP if w[-1] in ".!?…" else PAUSE_COMMA if w[-1] in ",;:" else 0.0)
    pauses[-1] = 0.0
    unit = span / (sum(weights) + sum(pauses))
    out, t = [], edge
    for w, weight, pause in zip(words, weights, pauses, strict=True):
        out.append(WordTiming(w, round(t, 3), round(t + weight * unit, 3)))
        t += (weight + pause) * unit
    return out


def pcm16(samples: Any) -> bytes:
    """Float samples in [-1, 1] (a tensor, an array or a list) -> 16-bit little-endian PCM."""
    if hasattr(samples, "detach"):  # torch tensor
        samples = samples.detach().cpu()
    if hasattr(samples, "numpy"):
        samples = samples.numpy()
    if hasattr(samples, "astype"):  # numpy: fast path
        return (samples.reshape(-1).clip(-1.0, 1.0) * 32767).round().astype("<i2").tobytes()
    flat = list(samples)
    out = bytearray()
    for x in flat:
        v = int(round(max(-1.0, min(1.0, float(x))) * 32767))
        out += v.to_bytes(2, "little", signed=True)
    return bytes(out)


def load_pocket_model(language: str) -> Any:
    """The real model (downloaded on first use). Only place that imports `pocket_tts`."""
    try:
        from pocket_tts import TTSModel  # type: ignore[import-not-found]
    except ImportError as err:
        raise ProviderConfigError(
            f"Pocket TTS n'est pas installé : {INSTALL_HINT} (dans api/)"
        ) from err
    return TTSModel.load_model(language=language)


class PocketTTS:
    name = "pocket"

    def __init__(
        self,
        language: str = DEFAULT_LANGUAGE,
        *,
        loader: Callable[[str], Any] = load_pocket_model,
        voices: tuple[str, ...] = (),
    ) -> None:
        self.language = language or DEFAULT_LANGUAGE
        self.loader = loader
        self.known_voices = voices
        self._model: Any = None
        self._states: dict[str, Any] = {}
        # one synthesis at a time per process: the model is not shared across threads, and
        # one stream already uses several cores (the limiter queues the others)
        self._lock = threading.Lock()

    def _get_model(self) -> Any:
        if self._model is None:
            self._model = self.loader(self.language)
        return self._model

    def _state(self, voice: str) -> Any:
        if voice not in self._states:
            self._states[voice] = self._get_model().get_state_for_audio_prompt(voice)
        return self._states[voice]

    def _run(self, request: TTSRequest) -> TTSResult:
        voice = request.voice or DEFAULT_VOICE
        with self._lock:
            try:
                model = self._get_model()
                start = time.monotonic()
                audio = model.generate_audio(self._state(voice), request.text)
                compute_s = time.monotonic() - start
            except ProviderError:
                raise
            except Exception as err:  # noqa: BLE001 - any model failure is a provider error
                raise ProviderError(f"pocket: {type(err).__name__}: {err}"[:300]) from err
        rate = int(getattr(model, "sample_rate", 24000))
        pcm = pcm16(audio)
        duration = len(pcm) / 2 / rate
        return TTSResult(
            audio=wav_from_pcm(pcm, rate=rate),
            mime_type="audio/wav",
            duration_s=duration,
            words=estimate_words(request.text, duration),
            billed_chars=0,
            model=request.model or DEFAULT_MODEL,
            raw_usage={"horodatage": "estime", "calcul_s": round(compute_s, 3)},
        )

    async def warm(self) -> None:
        """Load the model (and download it the first time) outside any call timeout."""
        await asyncio.to_thread(self._get_model)

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        return await asyncio.to_thread(self._run, request)

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        return [VoiceInfo(v, v, "", self.language, "prédéfinie") for v in self.known_voices]
