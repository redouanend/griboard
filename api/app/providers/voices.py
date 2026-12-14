"""Voice registry: short names -> provider, model, voice and price (config/voix.toml).

Like the model registry, it is configuration: changing a voice or its price never touches
Python. `cost()` turns one synthesis into dollars, `estimate()` gives an upper bound before
the call (budget guard of `cli voix echantillons`).
"""

import logging
import math
import re
import tomllib
from dataclasses import dataclass, replace
from datetime import UTC, date, datetime
from functools import lru_cache
from pathlib import Path

from app.config import Settings, get_settings
from app.providers.tts import PROVIDERS, TTSRequest, TTSResult, provider_available

log = logging.getLogger(__name__)

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "config" / "voix.toml"
CHARS_PER_TOKEN = 4  # French text, rough
# A prudent speech rate for the estimate: slower speech means more audio tokens (Gemini)
ESTIMATE_CHARS_PER_SECOND = 11.0
# S11f: words said per second of a voice not measured (mots_par_s_defaut of the file wins)
DEFAULT_WORDS_PER_S = 3.5
# SV1: voices computed on our own machine (no provider, no price): 0 $ per call
LOCAL_PROVIDERS = ("fake", "pocket")


def rate_factor(rate: str) -> float:
    """S13u: « +15% » → 1.15; a named or invalid rate → 1."""
    found = re.fullmatch(r"([+-]\d{1,4})%", rate or "")
    return 1 + int(found.group(1)) / 100 if found else 1.0


@dataclass(frozen=True)
class VoiceSpec:
    name: str
    provider: str
    model: str
    voice: str
    label: str = ""
    timbre: str = ""  # "grave" or "aigue"
    per_million_chars: float = 0.0
    input_per_million_tokens: float = 0.0
    output_per_million_tokens: float = 0.0
    tokens_per_second: float = 0.0
    word_timings: bool = False
    words_per_s: float = DEFAULT_WORDS_PER_S  # S11f: measured speed (pace.py)
    style: str = ""
    pitch: str = ""  # `hauteur`: SSML pitch (Speechify, S12b) or « +4st » (Google, S13f)
    rate: str = ""  # S13u `debit`: SSML speaking rate (Speechify), « +15% »: the new 1×
    price_2027: str = ""
    price_date: str = ""
    source: str = ""
    # SV5: the token prices from `new_price_from` on (`entree_2027` / `sortie_2027`; Gemini:
    # announced for 01/01/2027); 0: unchanged
    input_2027: float = 0.0
    output_2027: float = 0.0
    new_price_from: str = "2027-01-01"

    def request(self, text: str, language: str = "fr-FR", emotion: str = "") -> TTSRequest:
        """SV4: `emotion` is the instruction of one sentence for this voice's provider
        (`emotion_style(name, spec.provider)`); only the providers that take a delivery
        instruction use it (Gemini; Inworld TTS-2)."""
        # Google takes the voice name only (the model is in it)
        model = None if self.provider == "google" else self.model
        return TTSRequest(
            text, language, self.voice, model, self.style, self.pitch, self.rate, emotion
        )

    @property
    def local(self) -> bool:
        return self.provider in LOCAL_PROVIDERS

    @property
    def token_priced(self) -> bool:
        return self.output_per_million_tokens > 0


def token_prices(spec: VoiceSpec, day: date | None = None) -> tuple[float, float]:
    """SV5: ($ / M input tokens, $ / M audio tokens) on `day` (default: today, UTC): the new
    prices from `new_price_from` on, when the registry gives them."""
    day = day or datetime.now(UTC).date()
    if spec.output_2027 and day >= date.fromisoformat(spec.new_price_from):
        return spec.input_2027 or spec.input_per_million_tokens, spec.output_2027
    return spec.input_per_million_tokens, spec.output_per_million_tokens


def cost(spec: VoiceSpec, text: str, result: TTSResult, day: date | None = None) -> float:
    """Dollars of one synthesis, with what the provider reported when it did (SV5: at the
    price of `day`, today by default)."""
    if spec.token_priced:
        inp = result.input_tokens or math.ceil(len(text) / CHARS_PER_TOKEN)
        out = result.audio_tokens or math.ceil(result.duration_s * spec.tokens_per_second)
        price_in, price_out = token_prices(spec, day)
        return (inp * price_in + out * price_out) / 1_000_000
    return (result.billed_chars or len(text)) * spec.per_million_chars / 1_000_000


# S13f: Gribou says ≈ 300 characters of questions on the fly per lesson (its opening phrases
# are cached, not counted); a lesson costs ≈ 0.06 $ (docs/recette/comparaison-voix)
GRIBOU_CHARS_PER_LESSON = 300
LESSON_COST_USD = 0.06


def price_text(spec: VoiceSpec) -> str:
    """The official price of a voice, as written in the registry."""
    if spec.local and not spec.per_million_chars:
        return "0 $ (calcul local)"
    if spec.token_priced:
        per_min = spec.tokens_per_second * 60 * spec.output_per_million_tokens / 1_000_000
        text = (
            f"{spec.input_per_million_tokens:g} $ / {spec.output_per_million_tokens:g} $ par "
            f"million de tokens (≈ {per_min:.4f} $ / min de parole)"
        )
        if spec.output_2027:  # SV5: the price announced, and from when
            later = spec.tokens_per_second * 60 * spec.output_2027 / 1_000_000
            since = date.fromisoformat(spec.new_price_from).strftime("%d/%m/%Y")
            text += (
                f", puis {spec.input_2027 or spec.input_per_million_tokens:g} $ / "
                f"{spec.output_2027:g} $ à partir du {since} (≈ {later:.4f} $ / min)"
            )
        return text
    return f"{spec.per_million_chars:g} $ / million de caractères"


def lesson_cost(spec: VoiceSpec, chars: int = GRIBOU_CHARS_PER_LESSON) -> float:
    """Dollars of Gribou's questions in one lesson with this voice (estimate, S13f)."""
    return estimate(spec, "x" * chars)


def estimate(spec: VoiceSpec, text: str, day: date | None = None) -> float:
    """Dollars of one synthesis before the call (prudent; SV5: at the price of `day`)."""
    if spec.token_priced:
        seconds = len(text) / ESTIMATE_CHARS_PER_SECOND
        inp = math.ceil(len(text) / CHARS_PER_TOKEN) + 50  # + the style instruction
        out = math.ceil(seconds * spec.tokens_per_second)
        price_in, price_out = token_prices(spec, day)
        return (inp * price_in + out * price_out) / 1_000_000
    return len(text) * spec.per_million_chars / 1_000_000


def parse(data: dict) -> dict[str, VoiceSpec]:
    voices = {}
    default_wps = float(data.get("mots_par_s_defaut", DEFAULT_WORDS_PER_S))
    # S13u: the lesson's base pace is faster (≈ 1.15 × the old 1×) by the voice's own rate
    default_rate = str(data.get("debit_speechify", ""))
    for name, raw in data.get("voix", {}).items():
        provider = raw["fournisseur"]
        if provider not in PROVIDERS:
            raise ValueError(f"voice {name!r}: unknown provider {provider!r}")
        spec = VoiceSpec(
            name=name,
            provider=provider,
            model=raw["modele"],
            voice=raw["voix"],
            label=raw.get("libelle", name),
            timbre=raw.get("timbre", ""),
            per_million_chars=float(raw.get("par_million_caracteres", 0)),
            input_per_million_tokens=float(raw.get("entree_par_million_tokens", 0)),
            output_per_million_tokens=float(raw.get("sortie_par_million_tokens", 0)),
            tokens_per_second=float(raw.get("tokens_par_seconde", 0)),
            word_timings=bool(raw.get("horodatage", False)),
            words_per_s=float(raw.get("mots_par_s", default_wps)),
            style=raw.get("style", ""),
            pitch=str(raw.get("hauteur", "")),
            rate=str(raw.get("debit", default_rate if provider == "speechify" else "")),
            price_2027=raw.get("prix_2027", ""),
            price_date=raw.get("date_prix", ""),
            source=raw.get("source", ""),
            input_2027=float(raw.get("entree_2027", 0)),
            output_2027=float(raw.get("sortie_2027", 0)),
            new_price_from=str(raw.get("date_nouveau_prix", "2027-01-01")),
        )
        if spec.token_priced and not spec.tokens_per_second:
            raise ValueError(f"voice {name!r}: tokens_par_seconde is required")
        if not spec.token_priced and not spec.per_million_chars and not spec.local:
            raise ValueError(f"voice {name!r}: no price")
        if spec.rate:
            # the measured pace (mots_par_s) was at the normal rate
            spec = replace(spec, words_per_s=spec.words_per_s * rate_factor(spec.rate))
        if spec.words_per_s <= 0:
            raise ValueError(f"voice {name!r}: mots_par_s must be positive")
        voices[name] = spec
    return voices


def load(path: Path | None = None) -> dict[str, VoiceSpec]:
    path = path or DEFAULT_FILE
    with path.open("rb") as f:
        return parse(tomllib.load(f))


@lru_cache
def _cached(path: str) -> dict[str, VoiceSpec]:
    return load(Path(path))


def backup_voice(settings: Settings) -> VoiceSpec | None:
    """SV1b: the voice that says again a sentence whose own voice failed (VOIX_SECOURS), None
    when the setting is empty, names no voice of the registry, or names a voice whose provider
    cannot run here (Pocket TTS not installed): the failure then stays what it was. SV3: the
    first voice of the chain (`backup_voices`)."""
    chain = backup_voices(settings)
    return chain[0] if chain else None


def cut_providers(settings: Settings) -> set[str]:
    """SV3: the providers left out of the voices (VOIX_FOURNISSEURS_COUPES, no credit)."""
    return {p.strip().lower() for p in settings.voix_fournisseurs_coupes.split(",") if p.strip()}


def backup_voices(
    settings: Settings, sets: dict[str, str] | None = None, main: str = ""
) -> list[VoiceSpec]:
    """SV3: the chain of backup voices (VOIX_SECOURS, comma separated), in order: a registry
    name, or the name of a set of the tutor's voices (`inworld` → its `voix_inworld`, `sets`).
    Left out: unknown names, the main voice, a provider that cannot run here (Pocket TTS not
    installed) and the providers cut (VOIX_FOURNISSEURS_COUPES)."""
    registry = get_voices(settings)
    cut = cut_providers(settings)
    chain: list[VoiceSpec] = []
    for raw in settings.voix_secours.split(","):
        name = (sets or {}).get(raw.strip(), raw.strip())
        if not name:
            continue
        spec = registry.get(name)
        if spec is None:
            if "-" in name:  # a set name (one word) without a tutor: Gribou, a voice by name
                log.warning("VOIX_SECOURS: %r is not a voice of the registry, left out", name)
            continue
        if name == main or spec in chain or spec.provider in cut:
            continue
        if provider_available(spec.provider):
            chain.append(spec)
    return chain


@lru_cache
def _emotions(path: str) -> dict[str, dict[str, str]]:
    with Path(path).open("rb") as f:
        raw = tomllib.load(f).get("emotions", {})
    return {
        str(name): {str(p): str(t).strip() for p, t in by.items() if str(t).strip()}
        for name, by in raw.items()
        if isinstance(by, dict)
    }


def emotions(settings: Settings | None = None) -> dict[str, dict[str, str]]:
    """SV4: the emotions a sentence can ask for (`[emotions.<name>]` of config/voix.toml):
    short name (« etonne », « bluffe »…) -> {provider: instruction}. Gemini's is French words
    added to the voice's style; Inworld's is English, in brackets before the text (TTS-2)."""
    settings = settings or get_settings()
    return _emotions(settings.voices_file or str(DEFAULT_FILE))


def emotion_style(name: str, provider: str, settings: Settings | None = None) -> str:
    """SV4: the instruction of an emotion for a provider; "" for none, or when the provider has
    no line for it (the sentence is said in the voice's usual tone). An unknown name is a
    mistake of the caller (ValueError), never sent as is."""
    if not name:
        return ""
    known = emotions(settings)
    if name not in known:
        raise ValueError(f"unknown emotion {name!r} (config/voix.toml [emotions]: {sorted(known)})")
    return known[name].get(provider, "")


def get_voices(settings: Settings | None = None) -> dict[str, VoiceSpec]:
    settings = settings or get_settings()
    return _cached(settings.voices_file or str(DEFAULT_FILE))
