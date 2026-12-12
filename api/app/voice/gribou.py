"""Gribou asks the questions (S12b), in Interactif with the setting « Gribou pose les
questions » (on by default).

Gribou is the mascot, another character than the tutor: its own voice (`[gribou] voix` of
config/tuteurs.toml, or GRIBOU_VOIX), the same whatever the tutor. At an « À toi » box it says
an opening phrase (`entree.<i>`) then the question (`question.ask` made speakable). S13h (back
after S13d): after the verdict, a short reaction (`<verdict>.<i>`); the tutor then says the rest
(never a second « Bravo »). The opening phrases and the reactions are cached once (`cli voix
relances`); the question is said on the fly (cache by fingerprint), asked as soon as its step
arrives. SG2: the phrases of the guided tour (`visite.<step>`, table `[gribou.visite]`), cached
the same way: no recurring cost.
"""

import re
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.config import Settings, get_settings
from app.voice.speech import minus_spoken, spoken_text, subscripts_spoken
from app.voice.tutors import DEFAULT_FILE

VERDICTS = ("juste", "presque", "faux", "hors_sujet")
# R33 (trial of 12/12 18 h 24): « je sais pas » is never an error: a neutral reaction of its own
DONT_KNOW = "sais_pas"
REACTIONS = (*VERDICTS, DONT_KNOW)
ENTRY = "entree"
TOUR = "visite"
# SG2: the steps of the guided tour, in order (the browser has the same ids, `lib/visite`)
TOUR_STEPS = (
    "proposition",
    "question",
    "main",
    "detail",
    "focus",
    "menu",
    "modes",
    "fichier",
    "lien",
    "tableaux",
    "major",
    "fin",
)
TOUR_MAX_WORDS = 15


@dataclass(frozen=True)
class Gribou:
    voice: str
    entries: tuple[str, ...]
    reactions: dict[str, tuple[str, ...]] = field(default_factory=dict)
    backup: str = ""  # S13p: the voice of the question when Gribou's own fails or is late
    tour: dict[str, str] = field(default_factory=dict)  # SG2: `visite.<step>`

    def phrase(self, key: str) -> str | None:
        """The text of `entree.<i>`, `<verdict>.<i>` or `visite.<step>` (None if unknown)."""
        group, _, index = key.partition(".")
        if group == TOUR:
            return self.tour.get(index)
        variants = self.entries if group == ENTRY else self.reactions.get(group, ())
        if not index.isdigit() or int(index) >= len(variants):
            return None
        return variants[int(index)]

    def keys(self) -> list[str]:
        out = [f"{ENTRY}.{i}" for i in range(len(self.entries))]
        for verdict in REACTIONS:
            out += [f"{verdict}.{i}" for i in range(len(self.reactions.get(verdict, ())))]
        return out + [f"{TOUR}.{step}" for step in self.tour]

    def public(self) -> dict:
        return {
            "voice": self.voice,
            "entree": len(self.entries),
            "reactions": {v: len(self.reactions.get(v, ())) for v in REACTIONS},
        }


def parse(data: dict, voices: set[str] | None = None, voice: str = "") -> Gribou:
    raw = data.get("gribou")
    if not raw:
        raise ValueError("no [gribou] section in the registry")
    entries = tuple(str(t) for t in raw.get("entree", ()))
    if not entries:
        raise ValueError("gribou: no opening phrase (entree)")
    reactions = raw.get("reactions", {})
    missing = [v for v in VERDICTS if not reactions.get(v)]
    if missing:
        raise ValueError(f"gribou: no reaction for {', '.join(missing)}")
    unknown = sorted(set(reactions) - set(REACTIONS))
    if unknown:
        raise ValueError(f"gribou: unknown verdicts {', '.join(unknown)}")
    chosen = voice or raw.get("voix", "")
    if voices is not None and chosen not in voices:
        raise ValueError(f"gribou: voice {chosen!r} not in voix.toml")
    backup = str(raw.get("voix_secours", ""))
    if backup and voices is not None and backup not in voices:
        raise ValueError(f"gribou: backup voice {backup!r} not in voix.toml")
    said = {v: tuple(str(t) for t in reactions.get(v, ())) for v in REACTIONS}
    return Gribou(chosen, entries, said, backup, _tour(raw.get(TOUR, {})))


def _tour(raw: dict) -> dict[str, str]:
    """SG2: one phrase per step of the guided tour, every step, 15 words at most."""
    unknown = sorted(set(raw) - set(TOUR_STEPS))
    if unknown:
        raise ValueError(f"gribou: unknown tour steps {', '.join(unknown)}")
    if not raw:
        return {}
    missing = [s for s in TOUR_STEPS if not str(raw.get(s, "")).strip()]
    if missing:
        raise ValueError(f"gribou: no tour phrase for {', '.join(missing)}")
    long = [s for s in TOUR_STEPS if len(str(raw[s]).split()) > TOUR_MAX_WORDS]
    if long:
        raise ValueError(f"gribou: tour phrases over {TOUR_MAX_WORDS} words: {', '.join(long)}")
    return {s: str(raw[s]).strip() for s in TOUR_STEPS}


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
    out = subscripts_spoken(minus_spoken(out, formula=True))  # S13z2
    out = out.replace("=", " égale ").replace("+", " plus ")
    return re.sub(r"[{}_]", " ", out)


def question_text(ask: str) -> str:
    """The question of an « À toi » box as Gribou says it (formulas in words)."""
    return spoken_text(re.sub(_MATH, lambda m: _math_words(m[1]), ask))
