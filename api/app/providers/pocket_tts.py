"""Pocket TTS adapter (Kyutai, open source, SV1): speech computed on our own CPU.

Reached only through `LimitedTTS`, like the remote voices. Nothing leaves the machine: no key,
no price (0 $), no pupil data sent to a provider. The package is an optional dependency
(`uv sync --extra voix-libres`): it pulls PyTorch, kept out of the API image and of the CI.

The model gives the audio only, no word timings: they are estimated here (each word gets a
share of the speech in proportion to its letters, see `estimate_words`), and the result says
so (`raw_usage["horodatage"] == "estime"`). Facts, licences and speed:
docs/recherche/voix-libres.md.

SV1b: the model speaks lower than the remote voices, so the level is normalized before the WAV
encoding (`normalize_level`: gain towards a target RMS, peak bounded, never clipped), set by
POCKET_TTS_NIVEAU_DB.
"""

import asyncio
import math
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
# SV1b, level: target RMS of the speech (dBFS; 0 or more: level left as the model gives it),
# peak never above PEAK_DB after the gain, blocks of LEVEL_BLOCK samples (20 ms at 24 kHz)
# under GATE_DB not counted in the RMS (the pauses must not raise the gain), gain never
# above MAX_GAIN_DB (a breath is not made a shout)
DEFAULT_LEVEL_DB = -20.0
PEAK_DB = -1.0
GATE_DB = -50.0
MAX_GAIN_DB = 30.0
LEVEL_BLOCK = 480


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


def _amplitude(db: float) -> float:
    return 10.0 ** (db / 20.0)


def level_gain(rms: float, peak: float, target_db: float) -> float:
    """The gain that brings a speech of this RMS to `target_db`, bounded so that the peak
    stays under PEAK_DB (it may then be under 1: a sound too loud is lowered, never clipped)."""
    if rms <= 0.0 or peak <= 0.0 or not math.isfinite(target_db) or target_db >= 0.0:
        return 1.0
    gain = min(_amplitude(target_db) / rms, _amplitude(MAX_GAIN_DB))
    return min(gain, _amplitude(PEAK_DB) / peak)


def normalize_level(samples: Any, target_db: float = DEFAULT_LEVEL_DB) -> Any:
    """Float samples (a tensor, an array or a list) brought to the target RMS level, as a
    flat array or list. The RMS is that of the blocks above the gate (the speech, not the
    pauses); silence (no block above the gate) is left untouched."""
    if hasattr(samples, "detach"):  # torch tensor
        samples = samples.detach().cpu()
    if hasattr(samples, "numpy"):
        samples = samples.numpy()
    floor = _amplitude(GATE_DB) ** 2
    if hasattr(samples, "astype"):  # numpy: fast path
        import numpy as np  # type: ignore[import-not-found]  # there with the model only

        flat = samples.reshape(-1).astype("float64")
        if flat.size == 0:
            return flat
        starts = np.arange(0, flat.size, LEVEL_BLOCK)
        sums = np.add.reduceat(flat**2, starts)
        sizes = np.diff(np.append(starts, flat.size))
        voiced = sums / sizes > floor
        if not voiced.any():
            return flat
        rms = float((sums[voiced].sum() / sizes[voiced].sum()) ** 0.5)
        return flat * level_gain(rms, float(np.abs(flat).max()), target_db)
    flat = [float(x) for x in samples]
    total, count = 0.0, 0
    for i in range(0, len(flat), LEVEL_BLOCK):
        block = flat[i : i + LEVEL_BLOCK]
        energy = sum(x * x for x in block)
        if energy / len(block) > floor:
            total, count = total + energy, count + len(block)
    if not count:
        return flat
    gain = level_gain(math.sqrt(total / count), max(abs(x) for x in flat), target_db)
    return flat if gain == 1.0 else [x * gain for x in flat]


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
        level_db: float = DEFAULT_LEVEL_DB,
    ) -> None:
        self.language = language or DEFAULT_LANGUAGE
        self.level_db = level_db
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
        pcm = pcm16(normalize_level(audio, self.level_db))
        duration = len(pcm) / 2 / rate
        return TTSResult(
            audio=wav_from_pcm(pcm, rate=rate),
            mime_type="audio/wav",
            duration_s=duration,
            words=estimate_words(request.text, duration),
            billed_chars=0,
            model=request.model or DEFAULT_MODEL,
            raw_usage={
                "horodatage": "estime",
                "calcul_s": round(compute_s, 3),
                "niveau_db": self.level_db,
            },
        )

    async def warm(self) -> None:
        """Load the model (and download it the first time) outside any call timeout."""
        await asyncio.to_thread(self._load)

    def _load(self) -> None:
        with self._lock:  # SV1b: two sentences that fail together load the model once
            self._get_model()

    async def synthesize(self, request: TTSRequest) -> TTSResult:
        return await asyncio.to_thread(self._run, request)

    async def voices(self, language: str = "fr-FR") -> list[VoiceInfo]:
        return [VoiceInfo(v, v, "", self.language, "prédéfinie") for v in self.known_voices]
