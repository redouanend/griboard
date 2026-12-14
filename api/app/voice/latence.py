"""SV5: `cli voix latence`: the first sound of each voice, streamed, and the whole call.

Four sentences of a step (the passage of « tuteurs-inworld ») and the four adapted reactions
of « tuteurs-2 » (with their emotion), said once by each voice through its adapter's `stream`
(`LimitedTTS.stream`: same limits and retries as any call). For each sentence: the time to the
first piece of sound received (`premier_s`) and to the end of the call (`total_s`); a provider
that cannot stream gives one piece (first = whole, column « flux » = non). Results appended to
`flux.jsonl` of the samples folder (docs/recette/voix), and a table « Premier son en flux » in
its `couts.md` (kept by `cli voix echantillons`, which writes that file again).

The decision of Redouane (14/12): Gemini if the median first sound of the four tutor voices
streamed is ≤ 1.5 s, and their maximum ≤ 3 s; else Inworld or Speechify by their cost per
minute (Inworld has no French woman's voice). Written by `decision()` under the table.
"""

import json
import statistics
import time
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from app.providers.errors import ProviderCreditError, ProviderError
from app.providers.tts import LimitedTTS, TTSResult
from app.providers.voices import VoiceSpec, cost, emotion_style, estimate
from app.voice import samples

# The four tutor voices of SV5 (voix_gemini of tuteurs.toml), Gemini Flash Charon, and for
# comparison Inworld 1.5 Mini (Mathieu) and Speechify (Romain)
TUTOR_VOICES = (
    "gemini-lite-tuteur-zephyr",
    "gemini-lite-tuteur-puck",
    "gemini-lite-tuteur-sulafat",
    "gemini-lite-tuteur-charon",
)
INWORLD, SPEECHIFY = "inworld15-mini-mathieu", "speechify-romain"
VOICES = (*TUTOR_VOICES, "gemini-flash-charon", INWORLD, SPEECHIFY)
BUDGET_USD = 0.10
STEP_SENTENCES = 4
FIRST_MEDIAN_MAX_S = 1.5  # the rule of 14/12
FIRST_MAX_S = 3.0  # « a reasonable maximum »
FILE = "flux.jsonl"
SECTION = "## Premier son en flux"


@dataclass
class Measure:
    run: str
    voice: str
    provider: str
    phrase: str
    kind: str  # "etape" or "reaction"
    chars: int
    first_s: float = 0.0
    total_s: float = 0.0
    duration_s: float = 0.0
    cost_usd: float = 0.0
    streamed: bool = True
    pieces: int = 0
    error: str = ""


def sentences() -> list[tuple[str, str, str, str]]:
    """(phrase, kind, text, emotion): four sentences of a step, then the four reactions."""
    # the shortest sentences of the passage, in their order (a step's sentence, under budget)
    passage = list(samples.tutors_passage().items())
    keep = sorted(passage, key=lambda kv: len(kv[1]))[:STEP_SENTENCES]
    passage = [kv for kv in passage if kv in keep]
    out = [(key, "etape", text, "") for key, text in passage]
    for key, (_said, text, emotion) in samples.TUTEURS2_REACTIONS.items():
        out.append((key, "reaction", text, emotion))
    return out


def estimated_cost(voices: list[VoiceSpec]) -> float:
    return sum(estimate(v, text) for v in voices for _k, _t, text, _e in sentences())


async def measure_one(
    spec: VoiceSpec, tts: LimitedTTS, phrase: str, kind: str, text: str, emotion: str, run: str
) -> Measure:
    """One sentence streamed: first piece, end of the call, cost."""
    m = Measure(run, spec.name, spec.provider, phrase, kind, len(text))
    m.streamed = tts.streams
    style = emotion_style(emotion, spec.provider) if emotion else ""
    request = spec.request(text, emotion=style)
    t0 = time.monotonic()
    result: TTSResult | None = None
    async for chunk in tts.stream(request):
        if chunk.result is not None:
            result = chunk.result
            continue
        if chunk.pcm and not m.pieces:
            m.first_s = round(time.monotonic() - t0, 3)
        m.pieces += 1 if chunk.pcm else 0
    m.total_s = round(time.monotonic() - t0, 3)
    if result is None:
        raise ProviderError(f"{spec.name}: stream ended without the whole sentence")
    if not m.pieces:  # one whole answer (no stream): the first sound is the whole call
        m.first_s, m.pieces = m.total_s, 1
    m.duration_s = round(result.duration_s, 3)
    m.cost_usd = round(cost(spec, text, result), 6)
    return m


@dataclass
class LatencyRun:
    out_dir: Path
    voices: list[VoiceSpec]
    tts_for: Callable[[str], LimitedTTS]
    budget_usd: float = BUDGET_USD
    cut: set[str] = field(default_factory=set)
    measures: list[Measure] = field(default_factory=list)
    skipped: dict[str, str] = field(default_factory=dict)
    run: str = field(default_factory=lambda: datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%S"))

    @property
    def spent(self) -> float:
        return sum(m.cost_usd for m in self.measures)

    async def go(self) -> None:
        for spec in self.voices:
            if spec.provider in self.cut:
                self.skipped[spec.name] = "fournisseur coupé (VOIX_FOURNISSEURS_COUPES)"
                continue
            tts = self.tts_for(spec.provider)
            for phrase, kind, text, emotion in sentences():
                if self.spent + estimate(spec, text) > self.budget_usd:
                    self.skipped.setdefault(spec.name, "plafond atteint")
                    break
                try:
                    m = await measure_one(spec, tts, phrase, kind, text, emotion, self.run)
                except ProviderCreditError as err:
                    self.skipped[spec.name] = f"pas de crédit ({str(err)[:80]})"
                    break  # sautée, as the session asks
                except ProviderError as err:
                    m = Measure(self.run, spec.name, spec.provider, phrase, kind, len(text))
                    m.error = (str(err) or repr(err))[:200]
                self.measures.append(m)
        self.save()

    def save(self) -> None:
        self.out_dir.mkdir(parents=True, exist_ok=True)
        with (self.out_dir / FILE).open("a", encoding="utf-8") as f:
            for m in self.measures:
                f.write(json.dumps(asdict(m), ensure_ascii=False) + "\n")
        write_section(self.out_dir, self.voices)


def read(folder: Path) -> list[Measure]:
    path = folder / FILE
    if not path.exists():
        return []
    names = set(Measure.__dataclass_fields__)
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            raw = json.loads(line)
            out.append(Measure(**{k: v for k, v in raw.items() if k in names}))
    return out


def latest(measures: list[Measure]) -> dict[str, list[Measure]]:
    """The measures of the last run of each voice."""
    last: dict[str, str] = {}
    for m in measures:
        last[m.voice] = max(last.get(m.voice, ""), m.run)
    out: dict[str, list[Measure]] = {}
    for m in measures:
        if m.run == last[m.voice]:
            out.setdefault(m.voice, []).append(m)
    return out


def _stats(values: list[float]) -> tuple[float, float]:
    return (statistics.median(values), max(values)) if values else (0.0, 0.0)


def per_minute(spec: VoiceSpec | None, rows: list[Measure]) -> float:
    """$ per minute of speech: measured when there is sound, else from the registry."""
    ok = [m for m in rows if not m.error]
    seconds = sum(m.duration_s for m in ok)
    if seconds:
        return sum(m.cost_usd for m in ok) / seconds * 60
    if spec is None:
        return 0.0
    if spec.token_priced:
        return spec.tokens_per_second * 60 * spec.output_per_million_tokens / 1_000_000
    return spec.per_million_chars * 15 * 60 / 1_000_000  # ≈ 15 characters per second


def table(by_voice: dict[str, list[Measure]], registry: dict[str, VoiceSpec]) -> list[str]:
    lines = [
        SECTION,
        "",
        "_`cli voix latence` (SV5) : 4 phrases d'étape et 4 réactions courtes par voix, "
        "chacune dite une fois **en flux** (premier morceau de son reçu) ; « appel entier » = "
        "jusqu'au dernier morceau. Dernier lancement de chaque voix._",
        "",
        "| Voix | Flux | Phrases | Erreurs | 1er son médian (s) | 1er son max (s) "
        "| Réactions : 1er son médian / max (s) | Appel entier médian (s) | Coût ($) "
        "| $ / min |",
        "|---|---|---:|---:|---:|---:|---|---:|---:|---:|",
    ]
    for voice, rows in by_voice.items():
        ok = [m for m in rows if not m.error]
        med, top = _stats([m.first_s for m in ok])
        r_med, r_top = _stats([m.first_s for m in ok if m.kind == "reaction"])
        whole, _ = _stats([m.total_s for m in ok])
        streamed = "oui" if any(m.streamed for m in ok) else "non"
        lines.append(
            f"| {voice} | {streamed} | {len(rows)} | {len(rows) - len(ok)} | {med:.2f} "
            f"| {top:.2f} | {r_med:.2f} / {r_top:.2f} | {whole:.2f} "
            f"| {sum(m.cost_usd for m in rows):.4f} "
            f"| {per_minute(registry.get(voice), rows):.4f} |"
        )
    return lines


def decision(by_voice: dict[str, list[Measure]], registry: dict[str, VoiceSpec]) -> list[str]:
    """The rule of 14/12 applied to the measures (French, for ETAT and couts.md)."""
    firsts = [
        m.first_s
        for voice in TUTOR_VOICES
        for m in by_voice.get(voice, [])
        if not m.error and m.streamed
    ]
    if not firsts:
        return ["**Décision** : pas encore de mesure en flux des 4 voix Gemini des tuteurs."]
    med, top = _stats(firsts)
    head = (
        f"Voix Gemini des tuteurs en flux : 1er son médian **{med:.2f} s**, max {top:.2f} s "
        f"({len(firsts)} phrases ; règle : médiane ≤ {FIRST_MEDIAN_MAX_S} s et max ≤ "
        f"{FIRST_MAX_S} s)."
    )
    if med <= FIRST_MEDIAN_MAX_S and top <= FIRST_MAX_S:
        return [
            head,
            "",
            "**Décision : Gemini** (VOIX_TUTEURS=gemini, VOIX_FLUX=gemini ; ACTIONS_REDOUANE).",
        ]
    inworld = per_minute(registry.get(INWORLD), by_voice.get(INWORLD, []))
    speechify = per_minute(registry.get(SPEECHIFY), by_voice.get(SPEECHIFY, []))
    cheaper = "Inworld 1.5 Mini" if inworld <= speechify else "Speechify"
    return [
        head,
        "",
        f"**Décision : pas Gemini.** Coût par minute : Inworld 1.5 Mini {inworld:.4f} $, "
        f"Speechify {speechify:.4f} $ ; le moins cher : **{cheaper}**. Attention : Inworld n'a "
        "pas de voix de femme française (Léa et Inès en voix TTS-2 « cross-lingual »).",
    ]


def section(folder: Path, registry: dict[str, VoiceSpec]) -> list[str]:
    """The table and the decision, from `flux.jsonl` (empty when there is no measure)."""
    by_voice = latest(read(folder))
    if not by_voice:
        return []
    return [*table(by_voice, registry), "", *decision(by_voice, registry), ""]


def write_section(folder: Path, voices: list[VoiceSpec]) -> None:
    """The section « Premier son en flux » of `couts.md`, replaced (the rest kept)."""
    from app.providers.voices import get_voices

    registry = {**get_voices(), **{v.name: v for v in voices}}
    path = folder / "couts.md"
    old = path.read_text(encoding="utf-8") if path.exists() else "# Coûts des échantillons\n"
    path.write_text(replace_section(old, section(folder, registry)), "utf-8")


def replace_section(text: str, lines: list[str]) -> str:
    start = text.find(SECTION)
    if start >= 0:
        end = text.find("\n## ", start + len(SECTION))
        text = text[:start] + (text[end + 1 :] if end >= 0 else "")
    text = text.rstrip("\n") + "\n\n"
    return text + "\n".join(lines) if lines else text
