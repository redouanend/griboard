"""Voice samples to compare (S11): `cli voix echantillons`.

Six test phrases × each voice of the registry, or a whole lesson (every `say` of an example)
for a few voices. Files are named by a random code; the key (code -> voice) is in `cle.json`,
apart from the list the listening page reads (`echantillons.json`). Every call is in
`journal.jsonl` (resume, money spent); `couts.md` sums the real cost and the cost per minute
of speech. A budget cap stops the run cleanly before it is exceeded; a run started again
skips what already exists.
"""

import json
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from app.providers.audio import _skip_id3, mp3_silence, wav_from_pcm
from app.providers.errors import ProviderError
from app.providers.tts import LimitedTTS, TTSResult
from app.providers.voices import (
    GRIBOU_CHARS_PER_LESSON,
    LESSON_COST_USD,
    VoiceSpec,
    cost,
    emotion_style,
    estimate,
    lesson_cost,
    price_text,
)
from app.voice.journal import TtsCallRecord, TtsJsonlJournal

REPO = Path(__file__).resolve().parents[3]
DEFAULT_DIR = REPO / "docs" / "recette" / "voix"
SIMULATED_DIR = REPO / "docs" / "recette" / "voix-simule"
EXAMPLES_DIR = Path(__file__).resolve().parents[1] / "scenario" / "exemples"

# Decided in the chat on 02/12/2026 (docs/sessions/S11.md)
PHRASES: dict[str, str] = {
    "calcul": (
        "dh sur dt vaut zéro virgule cinq sur pi, soit environ zéro virgule seize mètre par minute."
    ),
    "ia": (
        "Avec la descente de gradient, le gradient descent, on avance pas à pas ; si le "
        "learning rate est trop grand, on rate le minimum, et si le modèle apprend ses "
        "exemples par cœur, c'est de l'overfitting."
    ),
    "chimie": (
        "Le pKa de l'acide éthanoïque vaut quatre virgule soixante-quinze : à ce pH, "
        "l'acide et sa base conjuguée sont en quantités égales."
    ),
    "lettres": (
        "Dans « Le Corbeau et le Renard », La Fontaine met en scène un flatteur : "
        "« Maître Corbeau, sur un arbre perché, tenait en son bec un fromage. »"
    ),
    "relance": "Bien vu ! Et maintenant, que se passe-t-il quand t devient grand ?",
    "longue": (
        "Ne t'inquiète pas si ça paraît flou : on reprend ensemble, pas à pas, et tu "
        "verras que cette idée est plus simple qu'elle n'en a l'air."
    ),
}
PHRASES_SERIES = "phrases"
# S12b: Gribou's candidate voices, on four of its phrases (series « gribou » of /dev/voix)
GRIBOU_SERIES = "gribou"
# S13f: same phrases, real light or young voices of other providers (`gribou2-*`)
GRIBOU2_SERIES = "gribou2"
GRIBOU_SERIES_ALL = (GRIBOU_SERIES, GRIBOU2_SERIES)
GRIBOU_PHRASES: dict[str, str] = {
    "entree": "Attends ! Une question me trotte dans la tête…",
    "question": "Attends, attends ! Combien vaut dh sur dt quand h égale 2 mètres ?",
    "bravo": "Trop fort ! T'as trouvé du premier coup.",
    "presque": "Presque ! Il manque un petit truc…",
}

# SV1: open-source voices computed on our machine (Pocket TTS), heard blind against Speechify
# Léa and Romain: the tutors' phrases plus three hard ones (series « libres » of /dev/voix)
LIBRES_SERIES = "libres"
LIBRES_PHRASES: dict[str, str] = {
    **PHRASES,
    "formule": "U indice p moins 3x au carré.",
    "anglais": "Regarde le gradient descent et le learning rate : ce sont les deux réglages clés.",
    "cours": (
        "Une suite géométrique de raison q, c'est une suite où l'on passe d'un terme au "
        "suivant en multipliant toujours par le même nombre q ; si q est compris entre "
        "moins un et un, les termes se rapprochent de zéro, et la somme de tous les termes, "
        "même s'il y en a une infinité, reste finie : elle vaut le premier terme divisé par "
        "un moins q."
    ),
}

# SN1: the same passage said sentence by sentence (one call each, the player's pause between
# them) or as one group (one call), by the voices of the four tutors, heard blind (series
# « groupes » of /dev/voix): formulas, units and questions
GROUPES_SERIES = "groupes"
GROUPES_PAUSE_S = 0.6  # VOIX_PAUSE_S: the pause of the player between two beats
GROUPES_VARIANTS = {"phrases": "phrase par phrase", "groupes": "par groupes"}
GROUPES_PASSAGES: dict[str, list[str]] = {
    "formule": [
        "On cherche la vitesse à laquelle le niveau monte.",
        "Le volume vaut pi fois r au carré fois h, donc dV sur dt égale pi r au carré fois "
        "dh sur dt.",
        "Avec un débit de 0,5 mètre cube par minute, combien vaut dh sur dt ?",
    ],
    "question": [
        "Regarde bien le signe devant le x.",
        "Si x est plus grand que 2, est-ce que le produit est positif ou négatif ?",
        "Prends ton temps : on vérifie ensemble juste après.",
    ],
    "definition": [
        "Une suite géométrique, c'est une suite où l'on passe d'un terme au suivant en "
        "multipliant toujours par le même nombre.",
        "Ce nombre s'appelle la raison, et on le note q.",
        "Donc u indice n égale u zéro fois q puissance n.",
        "Et si q vaut un demi, que deviennent les termes quand n grandit ?",
    ],
}


# SV2: a whole lesson heard blind after M2 (series « lecon-2 » of /dev/voix, `cli voix ecoute`):
# the sentences said of `reservoir` (as the voice reads them, `spoken_text`), the same for every
# voice; the reference Speechify Romain against Inworld TTS-1.5 Max and Mini and Voxtral TTS.
# Notes: naturel, clarté, maths bien lues (web/src/lib/voix.ts); price, cost per minute of
# speech and wait before the first sound shown after « Révéler ».
LECON2_SERIES = "lecon-2"
LECON2_LESSON = "reservoir"
LECON2_VOICES = (
    "speechify-romain",
    "inworld15-max-etienne",
    "inworld15-mini-etienne",
    "voxtral-marie",
)
LECON2_BUDGET_USD = 1.0

# SV3: the tutors' voices on Inworld (series « tuteurs-inworld », `cli voix ecoute --serie
# tuteurs-inworld`): a short passage of `reservoir` (6 sentences said with formulas and numbers,
# as the voice reads them), the same for every voice; 4 men and 4 women, each on TTS-1.5 Mini
# and on TTS-2 Flash (config/voix.toml, « SV3 »). Same notes as « lecon-2 » (naturel, clarté,
# maths bien lues), price, cost per minute and first sound after « Révéler ». ≈ 0.21 $.
TUTEURS_INWORLD_SERIES = "tuteurs-inworld"
TUTEURS_INWORLD_PHRASES = (
    "reservoir-03",
    "reservoir-11",
    "reservoir-12",
    "reservoir-13",
    "reservoir-16",
    "reservoir-17",
)
TUTEURS_INWORLD_PEOPLE = (
    "etienne",
    "mathieu",
    "rafael",
    "ruben",
    "mercedes",
    "matilde",
    "renata",
    "ioana",
)
TUTEURS_INWORLD_VOICES = tuple(
    f"{model}-{who}"
    for who in TUTEURS_INWORLD_PEOPLE
    for model in ("inworld15-mini", "inworld2-flash")
)
TUTEURS_INWORLD_BUDGET_USD = 0.40
# SV4: series « tuteurs-2 » (`cli voix ecoute --serie tuteurs-2`): the same 6 sentences, then
# reactions ADAPTED to a student's answer (as a model would write them live, after the
# answer: three plausible wrong answers, one right), funny and played, never mocking the
# student, each with an emotion (`[emotions]` of config/voix.toml: Gemini in its style,
# Inworld TTS-2 in brackets; the other models say them in their usual tone). One file per
# voice. In a lesson these reactions are said live, right after the answer: the first sound
# of a short reaction (one call each, `reaction_premier_son_s`) counts and is measured.
# Gemini 3.8 Flash-Lite TTS with a tutor's tone (2 men, 2 women), against Gemini Flash Charon
# (5/5 on 02/12, ≈ 5 s per sentence), the two provisional Inworld picks of SV3 (no
# instruction) and the same two voices on Inworld TTS-2 (instruction). Notes: naturel,
# clarté, maths bien lues, vivant (the reactions). ≈ 0.19 $, cap 0.30 $.
TUTEURS2_SERIES = "tuteurs-2"
# Our own reactions (not copied from anyone): key -> (student's answer, reaction, emotion)
TUTEURS2_REACTIONS = {
    "reaction-1": (
        "Le cœur fabrique les globules rouges.",
        "Oh là là, le cœur ?! Attends, attends… Le cœur, lui, il pompe le sang. Les globules "
        "rouges, on les fabrique dans la moelle des os !",
        "etonne",
    ),
    "reaction-2": (
        "dh sur dt égale un sur h au carré.",
        "Ha ! Un sur h au carré… joli tour de magie, mais le débit, il est passé où ? On le "
        "remet dans la formule ?",
        "malicieux",
    ),
    "reaction-3": (
        "Le volume du cône, c'est pi r carré h.",
        "Presque ! Là, tu as rempli un cylindre entier. Un cône, c'est seulement un tiers : pi "
        "r carré h sur trois.",
        "encourageant",
    ),
    "reaction-4": (
        "dh sur dt égale zéro virgule cinq sur pi.",
        "Zéro virgule cinq sur pi, du premier coup ?! Je suis bluffé. Respect.",
        "bluffe",
    ),
}
TUTEURS2_VOICES = (
    "gemini-lite-tuteur-charon",
    "gemini-lite-tuteur-puck",
    "gemini-lite-tuteur-zephyr",
    "gemini-lite-tuteur-sulafat",
    "gemini-flash-charon",
    "inworld2-flash-mercedes",
    "inworld15-mini-mathieu",
    "inworld2-mercedes",
    "inworld2-mathieu",
)
TUTEURS2_BUDGET_USD = 0.30
# The series heard as a lesson (same notes, same costs and waits after « Révéler »)
LESSON_SERIES = (LECON2_SERIES, TUTEURS_INWORLD_SERIES, TUTEURS2_SERIES)


class BudgetReached(Exception):
    pass


def lesson_phrases(name: str, examples_dir: Path = EXAMPLES_DIR) -> dict[str, str]:
    """Every `say` of an example scenario, in order: {"<name>-01": text, …}."""
    path = examples_dir / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(f"no example lesson {name!r} ({path})")
    found: list[str] = []

    def walk(node: object) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "say" and isinstance(value, str):
                    found.append(value)
                else:
                    walk(value)
        elif isinstance(node, list):
            for value in node:
                walk(value)

    walk(json.loads(path.read_text(encoding="utf-8")))
    return {f"{name}-{i:02d}": text for i, text in enumerate(found, 1)}


def spoken_phrases(name: str, examples_dir: Path = EXAMPLES_DIR) -> dict[str, str]:
    """SV2: every `say` of an example as the voice reads it in a lesson (`spoken_text`), the
    silent beats left out: the text of the series « lecon-2 »."""
    from app.voice.speech import spoken_text

    said = {key: spoken_text(text) for key, text in lesson_phrases(name, examples_dir).items()}
    return {key: text for key, text in said.items() if text}


def tutors_passage(examples_dir: Path = EXAMPLES_DIR) -> dict[str, str]:
    """SV3: the short passage of the series « tuteurs-inworld » (as said in a lesson)."""
    said = spoken_phrases(LECON2_LESSON, examples_dir)
    return {key: said[key] for key in TUTEURS_INWORLD_PHRASES}


def tutors2_passage(examples_dir: Path = EXAMPLES_DIR) -> dict[str, str]:
    """SV4: the text of the series « tuteurs-2 »: the passage of « tuteurs-inworld », then the
    adapted reactions (their emotion: `TUTEURS2_EMOTIONS`)."""
    reactions = {key: text for key, (_said, text, _emotion) in TUTEURS2_REACTIONS.items()}
    return {**tutors_passage(examples_dir), **reactions}


TUTEURS2_EMOTIONS = {key: emotion for key, (_said, _text, emotion) in TUTEURS2_REACTIONS.items()}


def _median(values: list[float]) -> float:
    ordered = sorted(values)
    if not ordered:
        return 0.0
    mid = len(ordered) // 2
    return ordered[mid] if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def lesson_timings(calls: list[TtsCallRecord]) -> dict[str, float]:
    """SV2: the wait before the first sound (the call of the lesson's first sentence: a lesson
    starts when its first sentence is said), the median wait of a sentence, and the cost per
    minute of speech, from the calls of one voice in one lesson series."""
    if not calls:
        return {}
    # SV4: the reactions of « tuteurs-2 » come after the passage (their keys sort before it)
    passage = [r for r in calls if r.phrase not in TUTEURS2_REACTIONS] or calls
    first = min(passage, key=lambda r: r.phrase)
    audio_s = sum(r.duration_s for r in calls)
    spent = sum(r.cost_usd for r in calls)
    timings = {
        "premier_son_s": round(first.total_s, 2),
        "attente_mediane_s": round(_median([r.total_s for r in calls]), 2),
        "cout_par_min_usd": round(spent / audio_s * 60, 5) if audio_s else 0.0,
    }
    # SV4: a short reaction said live right after the answer: its whole call is its first
    # sound (no streaming); the median and the longest of the reactions
    reactions = [r.total_s for r in calls if r.phrase in TUTEURS2_REACTIONS]
    if reactions:
        timings["reaction_premier_son_s"] = round(_median(reactions), 2)
        timings["reaction_premier_son_max_s"] = round(max(reactions), 2)
    return timings


def _extension(mime: str) -> str:
    return "wav" if "wav" in mime else "mp3" if ("mpeg" in mime or "mp3" in mime) else "bin"


def _wav_pcm(data: bytes) -> bytes:
    pos = 12
    while pos + 8 <= len(data):
        size = int.from_bytes(data[pos + 4 : pos + 8], "little")
        if data[pos : pos + 4] == b"data":
            return data[pos + 8 : pos + 8 + size]
        pos += 8 + size + (size & 1)
    return b""


def _wav_rate(data: bytes) -> int:
    pos = 12
    while pos + 8 <= len(data):
        size = int.from_bytes(data[pos + 4 : pos + 8], "little")
        if data[pos : pos + 4] == b"fmt ":
            return int.from_bytes(data[pos + 12 : pos + 16], "little")
        pos += 8 + size + (size & 1)
    return 24000


def join_audio(
    parts: list[bytes], ext: str, pause_s: float = 0.4, mp3_pause: bool = False
) -> bytes:
    """One file from the parts of a lesson (WAV: a short pause between phrases; SN1:
    `mp3_pause`, silent frames between MP3 parts too)."""
    if ext == "wav":
        rate = _wav_rate(parts[0])
        pause = b"\x00\x00" * int(pause_s * rate)
        return wav_from_pcm(pause.join(_wav_pcm(p) for p in parts), rate=rate)
    pause = mp3_silence(parts[0], pause_s) if mp3_pause and ext == "mp3" else b""
    return pause.join(p[_skip_id3(p) :] for p in parts)


@dataclass
class SampleRun:
    """Generates the samples in `out_dir`; `tts_for(provider)` gives the limited TTS."""

    out_dir: Path
    voices: list[VoiceSpec]
    tts_for: Callable[[str], LimitedTTS]
    budget_usd: float
    simulated: bool = False
    log: Callable[[str], None] = print
    key: dict[str, dict] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.audio_dir = self.out_dir / "audio"
        self.parts_dir = self.out_dir / "morceaux"
        self.words_dir = self.out_dir / "mots"
        self.key_file = self.out_dir / "cle.json"
        self.journal = TtsJsonlJournal(self.out_dir / "journal.jsonl")
        # S13e: the cap counts what this run spends, not what the folder spent before
        self.spent_before = self.journal.spent_usd
        if self.key_file.exists():
            saved = json.loads(self.key_file.read_text(encoding="utf-8"))
            if bool(saved.get("simule")) != self.simulated:
                kind = "simulés" if saved.get("simule") else "réels"
                raise ValueError(
                    f"{self.out_dir} contient des échantillons {kind} : choisis un autre "
                    "dossier (--sortie) ou vide celui-ci"
                )
            self.key = saved.get("echantillons", {})

    # --- files -----------------------------------------------------------------------

    def _new_code(self) -> str:
        while True:
            code = secrets.token_hex(3)
            if code not in self.key:
                return code

    def _find(self, series: str, voice: str, phrase: str) -> str | None:
        for code, entry in self.key.items():
            if (entry["serie"], entry["voix"], entry["phrase"]) == (series, voice, phrase):
                if (self.audio_dir / entry["fichier"]).exists():
                    return code
        return None

    def _save(self) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        key = {"simule": self.simulated, "echantillons": self.key}
        self.key_file.write_text(json.dumps(key, ensure_ascii=False, indent=1), "utf-8")
        listing = [
            {
                "code": code,
                "fichier": e["fichier"],
                "serie": e["serie"],
                "phrase": e["phrase"],
                "texte": e["texte"],
            }
            for code, e in sorted(self.key.items())  # random codes: a shuffled order
        ]
        (self.out_dir / "echantillons.json").write_text(
            json.dumps({"echantillons": listing}, ensure_ascii=False, indent=1), "utf-8"
        )
        (self.out_dir / "couts.md").write_text(costs_markdown(self), "utf-8")

    @property
    def spent_now(self) -> float:
        """What this run spent (the cap); the folder's total stays in the journal."""
        return self.journal.spent_usd - self.spent_before

    # --- calls -----------------------------------------------------------------------

    async def _call(
        self, spec: VoiceSpec, series: str, code: str, phrase: str, text: str, emotion: str = ""
    ) -> TTSResult | None:
        guess = estimate(spec, text)
        if self.spent_now + guess > self.budget_usd:
            raise BudgetReached(
                f"budget : {self.spent_now:.4f} $ dépensés par ce lancement + {guess:.4f} $ "
                f"estimés > {self.budget_usd:.2f} $ (dossier : {self.journal.spent_usd:.4f} $)"
            )
        record = TtsCallRecord(
            series, code, spec.name, spec.provider, spec.model, spec.voice, phrase, len(text)
        )
        start = time.monotonic()
        try:
            # SV4: the emotion of this sentence, in words (Gemini takes it, the others not)
            request = spec.request(text, emotion=emotion_style(emotion, spec.provider))
            result = await self.tts_for(spec.provider).synthesize(request)
        except ProviderError as err:
            record.outcome, record.error = "erreur", f"{type(err).__name__}: {err}"[:300]
            record.total_s = time.monotonic() - start
            await self.journal.add(record)
            self.failed[spec.name] = record.error
            self.log(f"  {spec.name} / {phrase} : ERREUR {record.error}")
            return None
        record.total_s = time.monotonic() - start
        record.billed_chars = result.billed_chars
        record.input_tokens = result.input_tokens
        record.audio_tokens = result.audio_tokens
        record.duration_s = result.duration_s
        record.words = len(result.words)
        record.cost_usd = cost(spec, text, result)
        record.outcome = "ok"
        await self.journal.add(record)
        return result

    def _entry(self, spec: VoiceSpec, series: str, phrase: str, text: str, file: str) -> dict:
        calls = [
            r
            for r in self.journal.records
            if r.voice == spec.name
            and r.series == series
            and r.outcome == "ok"
            and (
                r.phrase == phrase
                or (
                    (series.startswith("lecon-") or series in LESSON_SERIES)
                    and (r.phrase.startswith(phrase) or r.phrase in TUTEURS2_REACTIONS)
                )
            )
        ]
        extra = {}
        if series in GRIBOU_SERIES_ALL:  # S13f: shown after « Révéler »
            extra = {"prix": price_text(spec), "cout_lecon_usd": round(lesson_cost(spec), 5)}
        if series == LIBRES_SERIES:  # SV1: price, word timings and compute time per audio s
            audio_s = sum(r.duration_s for r in calls)
            extra = {
                "prix": price_text(spec),
                "horodatage": "natif" if spec.word_timings else "estimé",
            }
            if spec.local and audio_s:
                extra["calcul_par_s"] = round(sum(r.total_s for r in calls) / audio_s, 3)
        if series in LESSON_SERIES:  # SV2: price, timings, first sound, cost per minute
            extra = {
                "prix": price_text(spec),
                "horodatage": "natif" if spec.word_timings else "estimé",
                **lesson_timings(calls),
            }
        return {
            **extra,
            "fichier": file,
            "serie": series,
            "phrase": phrase,
            "texte": text,
            "voix": spec.name,
            "libelle": spec.label,
            "fournisseur": spec.provider,
            "modele": spec.model,
            "timbre": spec.timbre,
            "duree_s": round(sum(r.duration_s for r in calls), 2),
            "cout_usd": round(sum(r.cost_usd for r in calls), 6),
            "mots_horodates": sum(r.words for r in calls),
        }

    def _write_words(self, code: str, result: TTSResult, offset: float = 0.0) -> list[dict]:
        return [
            {
                "mot": w.word,
                "debut": round(w.start_s + offset, 3),
                "fin": round(w.end_s + offset, 3),
            }
            for w in result.words
        ]

    async def phrases(
        self, phrases: dict[str, str] | None = None, series: str = PHRASES_SERIES
    ) -> None:
        phrases = phrases or PHRASES
        for spec in self.voices:
            for phrase, text in phrases.items():
                if spec.name in self.failed:
                    break
                if self._find(series, spec.name, phrase):
                    continue
                code = self._new_code()
                start = time.monotonic()
                result = await self._call(spec, series, code, phrase, text)
                if result is None:
                    continue
                spent_s = time.monotonic() - start
                file = f"{code}.{_extension(result.mime_type)}"
                self.audio_dir.mkdir(parents=True, exist_ok=True)
                (self.audio_dir / file).write_bytes(result.audio)
                if result.words:
                    self.words_dir.mkdir(parents=True, exist_ok=True)
                    (self.words_dir / f"{code}.json").write_text(
                        json.dumps(self._write_words(code, result), ensure_ascii=False), "utf-8"
                    )
                self.key[code] = self._entry(spec, series, phrase, text, file)
                self._save()
                ratio = ""
                if spec.local and result.duration_s:  # SV1: compute s per s of audio
                    ratio = f" (calcul {spent_s:.1f} s, {spent_s / result.duration_s:.2f} s/s)"
                self.log(f"  {spec.name} / {phrase} : {result.duration_s:.1f} s{ratio}")

    async def groups(self, passages: dict[str, list[str]] | None = None) -> None:
        """SN1: each passage said by each voice sentence by sentence (joined with the pause
        of the player) and as one group (one call); the key tells which after « Révéler »."""
        series = GROUPES_SERIES
        for spec in self.voices:
            for name, sentences in (passages or GROUPES_PASSAGES).items():
                for variant, label in GROUPES_VARIANTS.items():
                    voice = f"{spec.name}+{variant}"
                    if spec.name in self.failed or self._find(series, voice, name):
                        continue
                    tag = f"{name}:{variant}"
                    texts = sentences if variant == "phrases" else [" ".join(sentences)]
                    results = [await self._call(spec, series, "", tag, t) for t in texts]
                    if any(r is None for r in results):
                        continue
                    ext = _extension(results[0].mime_type)
                    code = self._new_code()
                    file = f"{code}.{ext}"
                    audio = join_audio([r.audio for r in results], ext, GROUPES_PAUSE_S, True)
                    self.audio_dir.mkdir(parents=True, exist_ok=True)
                    (self.audio_dir / file).write_bytes(audio)
                    entry = self._entry(spec, series, tag, " ".join(sentences), file)
                    pauses = GROUPES_PAUSE_S * (len(results) - 1)
                    entry.update(
                        phrase=name,
                        voix=voice,
                        libelle=f"{spec.label} ({label})",
                        appels=len(results),
                        duree_s=round(entry["duree_s"] + pauses, 2),
                    )
                    self.key[code] = entry
                    self._save()
                    self.log(f"  {spec.name} / {name} / {label} : {entry['duree_s']:.1f} s")

    async def lesson(
        self,
        name: str,
        phrases: dict[str, str],
        series: str = "",
        emotions: dict[str, str] | None = None,
    ) -> None:
        """One file per voice: `phrases` said one call each, joined. SV4: `emotions` gives the
        emotion of some sentences (phrase key -> short name of `[emotions]`)."""
        series = series or f"lecon-{name}"
        emotions = emotions or {}
        full_text = " ".join(phrases.values())
        for spec in self.voices:
            if self._find(series, spec.name, name):
                continue
            parts_dir = self.parts_dir / f"{series}-{spec.name}"
            parts: list[bytes] = []
            words: list[dict] = []
            ext = ""
            offset = 0.0
            for phrase, text in phrases.items():
                done = list(parts_dir.glob(f"{phrase}.*")) if parts_dir.exists() else []
                if done:
                    data = done[0].read_bytes()
                    ext = done[0].suffix[1:]
                    rec = next(
                        (
                            r
                            for r in reversed(self.journal.records)
                            if r.voice == spec.name
                            and r.series == series
                            and r.phrase == phrase
                            and r.outcome == "ok"
                        ),
                        None,
                    )
                    offset += (rec.duration_s if rec else 0.0) + (0.4 if ext == "wav" else 0)
                    parts.append(data)
                    continue
                result = await self._call(spec, series, "", phrase, text, emotions.get(phrase, ""))
                if result is None:
                    break
                ext = _extension(result.mime_type)
                parts_dir.mkdir(parents=True, exist_ok=True)
                (parts_dir / f"{phrase}.{ext}").write_bytes(result.audio)
                words += self._write_words("", result, offset)
                offset += result.duration_s + (0.4 if ext == "wav" else 0)
                parts.append(result.audio)
                self.log(f"  {spec.name} / {phrase} : {result.duration_s:.1f} s")
            if spec.name in self.failed or len(parts) < len(phrases):
                continue
            code = self._new_code()
            file = f"{code}.{ext}"
            self.audio_dir.mkdir(parents=True, exist_ok=True)
            (self.audio_dir / file).write_bytes(join_audio(parts, ext))
            if words:
                self.words_dir.mkdir(parents=True, exist_ok=True)
                (self.words_dir / f"{code}.json").write_text(
                    json.dumps(words, ensure_ascii=False), "utf-8"
                )
            self.key[code] = self._entry(spec, series, name, full_text, file)
            self._save()
            self.log(f"  {spec.name} / leçon {name} : {file}")


def costs_markdown(run: SampleRun) -> str:
    """`couts.md`: real cost and cost per minute of speech, per voice and series."""
    rows: dict[tuple[str, str], list[TtsCallRecord]] = {}
    for r in run.journal.records:
        rows.setdefault((r.series, r.voice), []).append(r)
    lines = [
        "# Coûts des échantillons de voix",
        "",
        "_Généré par `cli voix echantillons`"
        + (" en mode simulé (aucun appel, prix du registre)" if run.simulated else "")
        + ". Une ligne par voix et par série ; coût réel d'après les quantités renvoyées par "
        "le fournisseur (sinon d'après le texte et la durée), prix de `api/config/voix.toml`._",
        "",
        "| Série | Voix | Appels | Erreurs | Caractères | Parole (s) | Coût ($) "
        "| $ / min de parole | Horodatage des mots | Attente moy. (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---|---:|",
    ]
    total = 0.0
    for (series, voice), recs in sorted(rows.items()):
        ok = [r for r in recs if r.outcome == "ok"]
        seconds = sum(r.duration_s for r in ok)
        spent = sum(r.cost_usd for r in recs)
        total += spent
        per_min = spent / seconds * 60 if seconds else 0.0
        if run.simulated:  # the fake voice times every word: show the registry instead
            spec = next((v for v in run.voices if v.name == voice), None)
            timed = "oui (registre)" if spec and spec.word_timings else "non (registre)"
        else:
            timed = "oui" if any(r.words for r in ok) else "non"
        wait = sum(r.total_s for r in ok) / len(ok) if ok else 0.0
        lines.append(
            f"| {series} | {voice} | {len(recs)} | {len(recs) - len(ok)} "
            f"| {sum(r.chars for r in ok)} | {seconds:.1f} | {spent:.4f} | {per_min:.4f} "
            f"| {timed} | {wait:.2f} |"
        )
    lines += ["", f"**Total : {total:.4f} $** (plafond {run.budget_usd:.2f} $)", ""]
    lines += lesson_wait(run)
    lines += gribou_costs(run)
    lines += local_compute(run)
    from app.providers.voices import get_voices
    from app.voice import latence  # SV5: the first sound streamed (`cli voix latence`), kept

    registry = {**get_voices(), **{v.name: v for v in run.voices}}
    lines += latence.section(run.out_dir, registry)
    if run.failed:
        lines += ["## Voix en erreur", ""]
        lines += [f"- `{v}` : {msg}" for v, msg in sorted(run.failed.items())]
        lines.append("")
    return "\n".join(lines)


def lesson_wait(run: SampleRun) -> list[str]:
    """SV2: series « lecon-2 » (SV3: and « tuteurs-inworld »): price, cost per minute of speech
    and wait before the first sound of each voice."""
    out: list[str] = []
    for series in LESSON_SERIES:
        out += _series_wait(run, series)
    return out


def _series_wait(run: SampleRun, series: str) -> list[str]:
    rows: dict[str, list[TtsCallRecord]] = {}
    for r in run.journal.records:
        if r.series == series and r.outcome == "ok":
            rows.setdefault(r.voice, []).append(r)
    if not rows:
        return []
    specs = {v.name: v for v in run.voices}
    title = {
        LECON2_SERIES: "Écoute d'une leçon entière",
        TUTEURS_INWORLD_SERIES: "Voix des tuteurs sur Inworld, extrait de la leçon",
        TUTEURS2_SERIES: "Voix des tuteurs, Gemini Flash-Lite avec consigne de ton, extrait "
        "et réactions adaptées",
    }.get(series, series)
    lines = [
        f"## {title} (série {series})",
        "",
        "_Premier son : attente de l'appel de la 1re phrase (une leçon commence quand sa 1re "
        "phrase est dite ; appel entier, sans flux). Attente médiane : d'une phrase. Coût par "
        "minute de parole : coût réel / durée du son._",
        "",
        "| Voix | Prix officiel | Phrases | Parole (s) | Coût ($) | $ / min de parole "
        "| Premier son (s) | Attente médiane (s) |",
        "|---|---|---:|---:|---:|---:|---:|---:|",
    ]
    for voice, recs in sorted(rows.items()):
        timing = lesson_timings(recs)
        spec = specs.get(voice)
        price = price_text(spec) if spec else "?"
        lines.append(
            f"| {voice} | {price} | {len(recs)} | {sum(r.duration_s for r in recs):.1f} "
            f"| {sum(r.cost_usd for r in recs):.4f} | {timing['cout_par_min_usd']:.4f} "
            f"| {timing['premier_son_s']:.2f} | {timing['attente_mediane_s']:.2f} |"
        )
    if series == TUTEURS2_SERIES:
        lines += _reaction_wait(rows)
    return [*lines, ""]


def _reaction_wait(rows: dict[str, list[TtsCallRecord]]) -> list[str]:
    """SV4: the first sound of a short adapted reaction (said live after the answer)."""
    lines = [
        "",
        "_Réactions adaptées (dites en direct juste après la réponse de l'élève : le délai "
        "compte). Premier son = appel entier d'une réaction (une ou deux phrases, sans flux)._",
        "",
        "| Voix | Réactions | Premier son médian (s) | Premier son max (s) |",
        "|---|---:|---:|---:|",
    ]
    for voice, recs in sorted(rows.items()):
        timing = lesson_timings(recs)
        if "reaction_premier_son_s" in timing:
            n = sum(r.phrase in TUTEURS2_REACTIONS for r in recs)
            lines.append(
                f"| {voice} | {n} | {timing['reaction_premier_son_s']:.2f} "
                f"| {timing['reaction_premier_son_max_s']:.2f} |"
            )
    return lines


def local_compute(run: SampleRun) -> list[str]:
    """SV1: compute time per second of audio of the voices computed on this machine."""
    local = {v.name for v in run.voices if v.local and v.provider != "fake"}
    rows: dict[str, list[TtsCallRecord]] = {}
    for r in run.journal.records:
        if r.outcome == "ok" and (r.voice in local or r.provider == "pocket"):
            rows.setdefault(r.voice, []).append(r)
    if not rows:
        return []
    lines = [
        "## Calcul local (voix libres)",
        "",
        "_Coût : 0 $ (calcul sur cette machine). Temps de calcul par seconde de son : moins "
        "de 1, la voix va plus vite que le temps réel. Le modèle est chargé avant "
        "le premier appel (non compté)._",
        "",
        "| Voix | Appels | Parole (s) | Calcul (s) | Calcul par s de son |",
        "|---|---:|---:|---:|---:|",
    ]
    for voice, recs in sorted(rows.items()):
        audio_s = sum(r.duration_s for r in recs)
        calc_s = sum(r.total_s for r in recs)
        ratio = calc_s / audio_s if audio_s else 0.0
        lines.append(f"| {voice} | {len(recs)} | {audio_s:.1f} | {calc_s:.1f} | {ratio:.3f} |")
    return [*lines, ""]


def gribou_costs(run: SampleRun) -> list[str]:
    """S13f: official price and cost per lesson of each Gribou voice of the folder."""
    prefixes = tuple(f"{s}-" for s in GRIBOU_SERIES_ALL)
    names = sorted(
        {r.voice for r in run.journal.records if r.series in GRIBOU_SERIES_ALL}
        | {v.name for v in run.voices if v.name.startswith(prefixes)}
    )
    specs = {v.name: v for v in run.voices}
    if not names:
        return []
    from app.providers.voices import get_voices

    try:
        registry = get_voices()
    except Exception:  # noqa: BLE001 - a missing registry only hides the table
        registry = {}
    threshold = LESSON_COST_USD * 0.05
    lines = [
        "## Coût par leçon de Gribou",
        "",
        f"_≈ {GRIBOU_CHARS_PER_LESSON} caractères de questions dites au fil par leçon (phrases "
        f"d'entrée en cache non comptées) ; une leçon coûte ≈ {LESSON_COST_USD:.2f} $. "
        f"⚠ : plus de 5 % d'une leçon (≈ {threshold:.3f} $)._",
        "",
        "| Voix | Prix officiel | Coût par leçon ($) | Part d'une leçon |",
        "|---|---|---:|---:|",
    ]
    for name in names:
        spec = specs.get(name) or registry.get(name)
        if spec is None:
            continue
        per = lesson_cost(spec)
        flag = " ⚠" if per > threshold else ""
        lines.append(
            f"| {name} | {price_text(spec)} | {per:.4f}{flag} | {per / LESSON_COST_USD:.0%} |"
        )
    return [*lines, ""]
