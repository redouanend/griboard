"""The tutors (S11d): Léa, Hugo, Inès, Samuel (config/tuteurs.toml).

A tutor is a voice of config/voix.toml, a few lines of character added to the scenario prompt
after its common part (the common part stays the same bytes for the four, so its cache is
shared), a preview phrase and short phrases said in the same voice (« relances »), cached.
The structure of the lesson, the board, the format and the calculations never depend on it.

Also the texts of the spoken start: the statement read (first sentence only when it is long)
and the plan announced from the titles of the header.
"""

import random
import re
import tomllib
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.config import Settings, get_settings
from app.scenario.ponctuation import ponctue
from app.scenario.titres import unprefixed

DEFAULT_FILE = Path(__file__).resolve().parents[2] / "config" / "tuteurs.toml"
SITUATIONS = (
    "bonne",
    "presque",
    "erreur",
    "ne_sais_pas",
    "indice",
    "solution",
    "prends_ton_temps",
    "reprendre",
    "voyons",
    "accueil",  # S11h: the second sentence of the greeting
    "tableau",  # S13: said while a mini-step answering the student is written
    "autrement",  # S13b: said while « Autrement » (or an action on a block) is written
    "question",  # S13d: « Tu as une question ? » once the step of a raised hand is over
    "ecoute",  # S13j: « D'accord… » at once after the student spoke, while the model decides
    # S13r: small talk answered without the model, and the reaction to a question
    "entendu",
    "attends",
    "repete",
    "lentement",
    "merci",
    "bonne_question",
    # R19: the confirmation of a direct order (carried out by the code, without the model)
    "efface",
    "remets",
    "accelere",
    "pause",
    "continue",
    "retour",
    "suivante",
    "fait",
    # F1: the immediate acknowledgement of an intervention, by its kind
    "accuse_question",
    "accuse_demande",
    "accuse_incompris",
    "plein_ecran",  # D4: « plein écran » said at the microphone (the browser needs a click)
    "recommence",  # R25: « recommence la vallée »: the element named played again in place
    "autre_chose",  # R28: « Tu as besoin d'autre chose ? » before the board closes
    # V2 (parler d'abord): the action done, announced by the code (never by the speech)
    "fait_ecrire",
    "fait_retour",
    "fait_programme",
    "quelle_etape",  # R33: an order to go back cut before its step: « Quelle étape ? »
    # R48 (2nd trial of 15/12): said on the « Au programme » when the board is finished, its
    # last line ticked, before the practice exercise is offered
    "programme_fini",
    "propose_exo",  # X1: a practice exercise offered at the end of each board
    "passe_participe",  # X1c: a yes in « J'écoute » turns the lesson to « Je participe »
    # Q7 (point 2): said in a silence: the rest of the lesson not ready yet, an answer being
    # prepared (after the acknowledgement of F1)
    "transition",
    "prepare_reponse",
)
# Before the lines of the tutor, after the common prompt: what the tone may change
TONE_HEAD = (
    "Ton du tuteur : il change seulement les formulations dites (`say`), les encouragements, "
    "le style et la façon d'amener une idée (sa méthode). Il ne change jamais la structure de "
    "la leçon, le tableau, le format ni les calculs.\n"
)
LONG_STATEMENT = 400  # characters: above, only the first sentence is read
_SENTENCE = r"(.+?[.!?…])(\s|$)"  # a sentence and what ends it


# SN3: `rythme` of a tutor (TOML key -> key sent to the player, bounds). Factors around 1:
# pauses after a beat (the player keeps the result within the pauses of SN1), speed of the
# hand, length of the silences; `variation`: how much the pauses change from a beat to the next.
RHYTHM = {"pauses": 1.0, "writing": 1.0, "silences": 1.0, "variation": 0.0}
_RHYTHM_KEYS = {
    "pauses": ("pauses", 0.8, 1.25),
    "ecriture": ("writing", 0.8, 1.25),
    "silences": ("silences", 0.8, 1.25),
    "variation": ("variation", 0.0, 0.3),
}


def _rhythm(tid: str, raw: dict) -> dict[str, float]:
    out = dict(RHYTHM)
    unknown = sorted(set(raw) - set(_RHYTHM_KEYS))
    if unknown:
        raise ValueError(f"tutor {tid!r}: unknown rhythm keys {', '.join(unknown)}")
    for key, value in raw.items():
        name, lo, hi = _RHYTHM_KEYS[key]
        if isinstance(value, bool) or not isinstance(value, int | float) or not lo <= value <= hi:
            raise ValueError(f"tutor {tid!r}: rythme.{key} must be between {lo} and {hi}")
        out[name] = float(value)
    return out


@dataclass(frozen=True)
class Tutor:
    id: str
    name: str
    voice: str
    gender: str
    color: str
    summary: str
    character: str
    presentation: str
    rest: str
    relances: dict[str, tuple[str, ...]] = field(default_factory=dict)
    method: str = ""  # S14d: the tutor's own way of teaching (a few lines of the prompt)
    # SN3: the tutor's own pace, applied by the player only (never the audio nor its cache)
    rhythm: dict[str, float] = field(default_factory=lambda: dict(RHYTHM))
    # SV3: the tutor's voices of a set (`voix_inworld = "…"` → {"inworld": "…"}): chosen for
    # every tutor by VOIX_TUTEURS=inworld, and named in the backup chain (VOIX_SECOURS)
    sets: dict[str, str] = field(default_factory=dict)

    def tone(self) -> str:
        """The lines added to the system prompt after its common part (own cache point):
        the character, then (S14d) the tutor's teaching method."""
        method = f"{self.method.strip()}\n" if self.method.strip() else ""
        return TONE_HEAD + self.character.strip() + "\n" + method

    def phrase(self, key: str) -> str | None:
        """The text of a key: `apercu`, `reste` or `<situation>.<i>` (None if unknown)."""
        if key == "apercu":
            return self.presentation
        if key == "reste":
            return self.rest
        situation, _, index = key.partition(".")
        variants = self.relances.get(situation, ())
        if not index.isdigit() or int(index) >= len(variants):
            return None
        return variants[int(index)]

    def keys(self) -> list[str]:
        """Every phrase said in advance: the preview, the rest of a long statement, relances."""
        out = ["apercu", "reste"]
        for situation in SITUATIONS:
            out += [f"{situation}.{i}" for i in range(len(self.relances.get(situation, ())))]
        return out

    def public(self) -> dict:
        """What the player shows and needs (no prompt lines)."""
        return {
            "id": self.id,
            "name": self.name,
            "gender": self.gender,
            "color": self.color,
            "summary": self.summary,
            "voice": self.voice,
            "relances": {s: len(self.relances.get(s, ())) for s in SITUATIONS},
            "rhythm": dict(self.rhythm),
        }


@dataclass(frozen=True)
class Tutors:
    default: str
    tutors: dict[str, Tutor]

    def get(self, tutor_id: str | None) -> Tutor | None:
        """The tutor (the default one when `tutor_id` is empty), None if unknown."""
        return self.tutors.get(tutor_id or self.default)


def parse(
    data: dict, voices: set[str] | None = None, default: str = "", forced_voice: str = ""
) -> Tutors:
    tutors: dict[str, Tutor] = {}
    for tid, raw in data.get("tuteur", {}).items():
        relances = raw.get("relances", {})
        missing = [s for s in SITUATIONS if not relances.get(s)]
        if missing:
            raise ValueError(f"tutor {tid!r}: no relance for {', '.join(missing)}")
        unknown = sorted(set(relances) - set(SITUATIONS))
        if unknown:
            raise ValueError(f"tutor {tid!r}: unknown situations {', '.join(unknown)}")
        sets = {
            key.removeprefix("voix_"): str(value)
            for key, value in raw.items()
            if key.startswith("voix_") and isinstance(value, str)
        }
        # a single voice for every tutor (11/12) checks only that voice, as for `voix`
        single = bool(forced_voice) and forced_voice not in sets
        for key, name in sets.items():
            if voices is not None and not single and name not in voices:
                raise ValueError(f"tutor {tid!r}: voix_{key} {name!r} not in voix.toml")
        # VOIX_TUTEURS: a set of the tutors' voices (SV3, `inworld`), else one voice for all
        voice = sets.get(forced_voice) or forced_voice or raw["voix"]
        if voices is not None and voice not in voices:
            raise ValueError(f"tutor {tid!r}: voice {voice!r} not in voix.toml")
        tutors[tid] = Tutor(
            id=tid,
            name=raw["nom"],
            voice=voice,
            gender=raw.get("genre", ""),
            color=raw.get("couleur", "#3B5B8C"),
            summary=raw.get("resume", ""),
            character=raw["caractere"],
            presentation=raw["presentation"],
            rest=raw.get("reste", "Je lis le reste avec toi au tableau."),
            relances={s: tuple(str(t) for t in relances[s]) for s in SITUATIONS},
            method=raw.get("methode", ""),
            rhythm=_rhythm(tid, raw.get("rythme", {})),
            sets=sets,
        )
    chosen = default or data.get("defaut", "")
    if chosen not in tutors:
        raise ValueError(f"default tutor {chosen!r} is not in the registry")
    return Tutors(chosen, tutors)


def load(
    path: Path | None = None,
    voices: set[str] | None = None,
    default: str = "",
    forced_voice: str = "",
) -> Tutors:
    with (path or DEFAULT_FILE).open("rb") as f:
        return parse(tomllib.load(f), voices, default, forced_voice)


@lru_cache
def _cached(path: str, default: str, forced_voice: str = "") -> Tutors:
    from app.providers.voices import get_voices

    return load(Path(path), set(get_voices()), default, forced_voice)


def get_tutors(settings: Settings | None = None) -> Tutors:
    settings = settings or get_settings()
    return _cached(
        settings.tuteurs_file or str(DEFAULT_FILE), settings.tuteur_defaut, settings.voix_tuteurs
    )


def pick(variants: int, last: int | None, rng: random.Random | None = None) -> int:
    """A variant at random, never the one said just before (when there are several)."""
    rng = rng or random.Random()
    choices = [i for i in range(variants) if i != last] or list(range(variants))
    return rng.choice(choices)


# --- the spoken start --------------------------------------------------------------------


def first_sentence(text: str) -> str:
    text = " ".join(text.split())
    found = re.match(_SENTENCE, text, re.S)
    return found.group(1) if found else text


def statement_texts(statement: str, tutor: Tutor) -> list[str]:
    """What the tutor reads of the statement: all of it, or, when it is long, its first
    sentence then « Je lis le reste avec toi au tableau. »."""
    text = " ".join(statement.split())
    if len(text) <= LONG_STATEMENT:
        return [text]
    first = first_sentence(text)
    if len(first) > LONG_STATEMENT:  # one very long sentence: cut at a word
        first = text[:LONG_STATEMENT].rsplit(" ", 1)[0] + "…"
    return [first, tutor.rest]


def _lower_first(title: str) -> str:
    title = unprefixed(title.strip()).rstrip(".")  # R43: « 1) … » never said
    if len(title) > 1 and title[1].isupper():  # an acronym
        return title
    return title[:1].lower() + title[1:]


def hello_text(name: str | None) -> str:
    """S11g: « Bonjour Redouane ! », or « Bonjour ! » without a first name. The name is only
    said (never sent to the model): letters, spaces, hyphens and apostrophes kept."""
    from app.safety.names import check_name  # S13i: a forbidden name is never said

    clean, _ = check_name(name)
    return f"Bonjour {clean} !" if clean else "Bonjour !"


def chosen_text(exercise: int | str) -> str:
    """S13j: the lesson of an exercise picked on the card « J'ai trouvé N exercices »: the
    student was already greeted (one « Bonjour » per lesson), the tutor goes straight on.
    D1: `exercise` is how it is named (« l'exercice 6 », its number in the document); an int
    (old callers): a rank, said 1-based."""
    name = exercise if isinstance(exercise, str) else f"l'exercice {exercise + 1}"
    return f"Parfait, on attaque {name} !"


def missing_figure_text(names: list[str]) -> str:
    """S13k2: said (and shown on the card) when the statement refers to a figure that is not
    in the document: the lesson waits for the student's choice."""
    quoted = [f"« {n} »" for n in names] or ["une figure"]
    if len(quoted) == 1:
        return f"Ton énoncé parle de {quoted[0]}, que je n'ai pas : envoie-la-moi si tu l'as."
    listed = ", ".join(quoted[:-1]) + " et " + quoted[-1]
    return f"Ton énoncé parle de {listed}, que je n'ai pas : envoie-les-moi si tu les as."


FIGURE_ADDED = "Merci, j'ai ta figure ! On y va."
FIGURE_WITHOUT = "D'accord, on continue sans la figure : je prends un cas type du cours."


def wait_text(tutor: Tutor, rng: random.Random | None = None) -> str:
    """S11h: the sentence said after « Bonjour {prénom} ! » while the lesson is written, one
    of the tutor's variants at random (no first name in it: each is synthesized once)."""
    variants = tutor.relances.get("accueil", ())
    return (rng or random.Random()).choice(variants) if variants else ""


def next_text(title: str) -> str:
    """S11f: the sentence of the passage through the plan, « Étape suivante : a. »."""
    title = _lower_first(title)
    return ponctue(f"Étape suivante : {title}") if title else ""


NO_EXERCISE = "Je n'ai pas trouvé d'exercice dans ton document : je t'explique sa notion."


def start_texts(
    title: str, titles: list[str], no_exercise: bool = False, objectifs: list[str] | None = None
) -> list[str]:
    """S11g2: the start said on the board once the header came (`_plan`, two beats of the
    step `programme` the player adds): « Aujourd'hui, on voit … » while the title is written,
    then « Au programme … » while the player writes the plan in the margin. S10c: a document
    without exercise (« Mon exercice »): NO_EXERCISE first, in the same beat."""
    out = []
    if title.strip():
        today = ponctue(f"Aujourd'hui, on voit {_lower_first(title.strip().rstrip('.'))}")
        # S13r: short (the title alone): the objectives are no longer said in one long
        # sentence (« au début il dit une longue phrase et n'écrit que le titre »)
        del objectifs
        lead = f"{NO_EXERCISE} " if no_exercise else ""
        out.append(_fit(lead + today))
    out.extend(plan_texts(titles))
    return out


SAY_FIT = 390  # Beat.say holds 400 characters at most (scenario.models), with a margin


def _fit(text: str) -> str:
    """A text cut at its last sentence or word end before SAY_FIT characters."""
    if len(text) <= SAY_FIT:
        return text
    head = text[:SAY_FIT]
    cut = max(head.rfind(". "), head.rfind("! "), head.rfind("? "))
    if cut < SAY_FIT // 3:
        cut = head.rfind(" ")
        return head[:cut].rstrip(" ,:;") + "."
    return head[: cut + 1]


_COUNTS = ("", "une", "deux", "trois", "quatre", "cinq", "six", "sept", "huit", "neuf", "dix")
PLAN_SAID_MAX = 8  # lines said (the player writes 8 at most); beyond: « et la suite »
PLAN_NAME_FIT = 300  # one line said holds in a beat with its lead


def _said_title(title: str) -> str:
    """A line of the plan as it is said: whole (S13zf: no longer cut at « : » or « ( », two
    lines « Question 2 : … » were both said « question 2 »), « : » said as a pause."""
    name = re.sub(r"\s+", " ", title.strip().rstrip(". "))
    name = re.sub(r"\s*:\s*", ", ", name)
    if len(name) > PLAN_NAME_FIT:
        name = name[:PLAN_NAME_FIT].rsplit(" ", 1)[0].rstrip(" ,;")
    return _lower_first(name)


def plan_texts(titles: list[str]) -> list[str]:
    """S13zf: the programme said, one text per beat: « On va voir quatre choses : a, b, c et
    d. » with every line whole; over a beat (SAY_FIT), it goes on in the next one (« Puis
    … »). Never the same line twice: a line that repeats another is said once."""
    titles = [t for t in titles if t.strip()]
    if not titles:
        return []
    if len(titles) == 1:
        return [_fit(ponctue(f"Au programme : {_lower_first(titles[0].strip().rstrip('.'))}"))]
    names: list[str] = []
    for title in titles[:PLAN_SAID_MAX]:
        name = _said_title(title)
        if name and name.casefold() not in {n.casefold() for n in names}:
            names.append(name)
    rest = len(titles) > PLAN_SAID_MAX
    n = len(titles) if rest or len(names) == len(titles) else len(names)
    count = _COUNTS[n] if n < len(_COUNTS) else str(n)
    out: list[str] = []
    cur = f"On va voir {count} choses : {names[0]}"
    parts = [(name, False) for name in names[1:]]
    if rest:
        parts.append(("la suite", True))
    elif parts:
        parts[-1] = (parts[-1][0], True)
    # lines that hold a comma themselves (« question 2, calculer … ») are set apart by « ; »
    sep = " ; " if any("," in name for name in names) else ", "
    for name, last in parts:
        # « a, b et c » ; with « et la suite » after a list: « a, b, et la suite »
        link = (f"{sep}et " if rest or sep != ", " else " et ") if last else sep
        if len(cur) + len(link) + len(name) + 1 <= SAY_FIT:
            cur += link + name
            continue
        out.append(ponctue(cur))
        cur = ("Et enfin, " if last else "Puis ") + name
    out.append(ponctue(cur))
    return out


def plan_text(titles: list[str]) -> str:
    """The programme said, as one text (see `plan_texts`)."""
    return " ".join(plan_texts(titles))
