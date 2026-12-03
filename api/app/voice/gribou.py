"""Gribou asks the questions (S12b), in Interactif with the setting « Gribou pose les
questions » (on by default).

Gribou is the mascot, another character than the tutor: its own voice (`[gribou] voix` of
config/tuteurs.toml, or GRIBOU_VOIX), the same whatever the tutor. At an « À toi » box it says
an opening phrase (`entree.<i>`) then the question (`question.ask` made speakable). S13d: that is
all: it no longer reacts after the verdict (the tutor does; the reactions were removed from the
registry, their cached files are kept but no longer played). The opening phrases are cached once
(`cli voix relances`); the question is said on the fly (cache by fingerprint).
"""

import re
import tomllib
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.config import Settings, get_settings
from app.voice.speech import spoken_text
from app.voice.tutors import DEFAULT_FILE

ENTRY = "entree"


@dataclass(frozen=True)
class Gribou:
    voice: str
    entries: tuple[str, ...]

    def phrase(self, key: str) -> str | None:
        """The text of `entree.<i>` (None if unknown)."""
        group, _, index = key.partition(".")
        if group != ENTRY or not index.isdigit() or int(index) >= len(self.entries):
            return None
        return self.entries[int(index)]

    def keys(self) -> list[str]:
        return [f"{ENTRY}.{i}" for i in range(len(self.entries))]

    def public(self) -> dict:
        return {"voice": self.voice, "entree": len(self.entries)}


def parse(data: dict, voices: set[str] | None = None, voice: str = "") -> Gribou:
    raw = data.get("gribou")
    if not raw:
        raise ValueError("no [gribou] section in the registry")
    entries = tuple(str(t) for t in raw.get("entree", ()))
    if not entries:
        raise ValueError("gribou: no opening phrase (entree)")
    if "reactions" in raw:
        raise ValueError("gribou: no reactions any more (S13d: the tutor reacts to the answer)")
    chosen = voice or raw.get("voix", "")
    if voices is not None and chosen not in voices:
        raise ValueError(f"gribou: voice {chosen!r} not in voix.toml")
    return Gribou(chosen, entries)


def load(path: Path | None = None, voices: set[str] | None = None, voice: str = "") -> Gribou:
    with (path or DEFAULT_FILE).open("rb") as f:
        return parse(tomllib.load(f), voices, voice)


@lru_cache
def _cached(path: str, voice: str) -> Gribou:
    from app.providers.voices import get_voices

    return load(Path(path), set(get_voices()), voice)


def get_gribou(settings: Settings | None = None) -> Gribou:
    settings = settings or get_settings()
    return _cached(settings.tuteurs_file or str(DEFAULT_FILE), settings.gribou_voix)


# --- the question, said ---------------------------------------------------------------------

_MATH = r"\$([^$]*)\$"
_FRAC = r"\\[dt]?frac\{([^{}]*)\}\{([^{}]*)\}"
_SQRT = r"\\sqrt\{([^{}]*)\}"
_POWER = r"\^\{?([^{}\s])\}?"
_WORDS = {
    r"\times": " fois ",
    r"\cdot": " fois ",
    r"\pi": " pi ",
    r"\leq": " inférieur ou égal à ",
    r"\le": " inférieur ou égal à ",
    r"\geq": " supérieur ou égal à ",
    r"\ge": " supérieur ou égal à ",
    r"\neq": " différent de ",
    r"\approx": " environ ",
    r"\infty": " l'infini ",
    r"\to": " tend vers ",
}
_SQUARED = {"2": " au carré", "3": " au cube"}


def _math_words(tex: str) -> str:
    out = tex
    for _ in range(3):  # nested fractions
        out = re.sub(_FRAC, lambda m: f"{m[1]} sur {m[2]}", out)
    out = re.sub(_SQRT, lambda m: f"racine de {m[1]}", out)
    out = re.sub(_POWER, lambda m: _SQUARED.get(m[1], f" puissance {m[1]}"), out)
    for cmd in sorted(_WORDS, key=len, reverse=True):
        out = re.sub(re.escape(cmd) + r"(?![a-zA-Z])", lambda _m, w=_WORDS[cmd]: w, out)
    out = re.sub(r"\\(left|right|,|;|!|quad|mathrm|text|operatorname)", " ", out)
    out = re.sub(r"\\([a-zA-Z]+)", r"\1", out)  # \alpha -> alpha
    out = out.replace("=", " égale ").replace("+", " plus ")
    return re.sub(r"[{}_]", " ", out)


def question_text(ask: str) -> str:
    """The question of an « À toi » box as Gribou says it (formulas in words)."""
    return spoken_text(re.sub(_MATH, lambda m: _math_words(m[1]), ask))
