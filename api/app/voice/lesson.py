"""The voice of a lesson (S11c): each beat said, cached, logged.

- `VoiceCache`: audio by fingerprint (voice + model + spoken text): `<hash>.<ext>` and
  `<hash>.json` (duration, word timings) in VOIX_CACHE_DIR, one row in `tts_cache` when there
  is a database. A text already said is never synthesized again; the same text asked twice at
  once is synthesized once. The file name says nothing of the text.
- `LessonVoice`: the voice of one lesson. `prepare(step)` starts the synthesis of every beat
  of a step (solution beats included) in background, priority VOICE (3) of the call queue;
  `step_voice(step_id)` waits for it and gives, per beat, the audio URL, its duration and the
  word timings put back on the `say` (None for a beat whose synthesis failed: the beat plays
  without sound, the error is logged, the lesson never stops).
- Every synthesis (not the cache hits) is a `tts_calls` record with the lesson and the student.
- SV1b: `backup` (a voice of the registry and its TTS, VOIX_SECOURS) says again a sentence
  whose voice failed at the provider (retries exhausted, timeout); cached under the backup
  voice's own fingerprint, logged as its own record (never the text). The lesson voice and the
  tutor are unchanged: the next sentence asks the lesson voice again.
  SV3: a chain of backup voices (`backups`, VOIX_SECOURS « inworld,pocket-estelle »): each one
  tried in order until one says the sentence; `backup` is the first one.
- S11d: `start(...)` says the spoken start while step 1 is written (« Voyons ça… », the
  statement, `_debut`), `announce(titles)` the plan once the header is there (`_plan`);
  `switch(spec)` changes the voice (another tutor): the steps already said are said again
  with it, their texts unchanged.
- SV5: `flux` (VOIX_FLUX names the provider): a sentence is synthesized in pieces and given to
  the player as soon as its first piece is there (same URL, served from `app/voice/flux.py`
  while it comes, from the cache once whole); its duration is estimated from the text, its
  words are estimated by the player (as for the voices without word timings). The cost, the
  record and the cache are written when the last piece is there. `say(..., emotion=…)`: one
  sentence said with an emotion of config/voix.toml (`[emotions]`), in the words of each
  provider (the backup voices included), cached apart.
"""

import asyncio
import contextlib
import hashlib
import json
import logging
import re
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import DateTime, Float, Integer, String, Text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base
from app.providers.errors import ProviderConfigError, ProviderCreditError, ProviderError
from app.providers.limits import Priority, call_context
from app.providers.tts import LimitedTTS, TTSResult, WordTiming
from app.providers.voices import VoiceSpec, cost, emotion_style
from app.scenario.models import Step
from app.voice import flux as flux_audio
from app.voice.journal import TtsCallRecord
from app.voice.loudness import normalize
from app.voice.speech import align_words, normalized, spoken_text

log = logging.getLogger(__name__)
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[2] / "voix-cache"
AUDIO_ROUTE = "/api/voix/lecon"  # served by GET /voix/lecon/{hash}.{ext}, behind /api
EXTENSIONS = {"audio/mpeg": "mp3", "audio/wav": "wav"}
START, PLAN = "_debut", "_plan"  # S11d: parts of the spoken start (never ids of steps)


def says_of(step: Step | dict) -> tuple[str, list[str], list[str]]:
    """(id, says of the beats, says of the solution beats) of a step or of its JSON."""
    if isinstance(step, Step):
        step = step.model_dump()
    question = step.get("question") or {}
    beats = [str(b.get("say", "")) for b in step.get("beats") or []]
    solution = [str(b.get("say", "")) for b in question.get("solution") or []]
    return str(step.get("id", "")), beats, solution


# --- SN1: beats said by groups of sentences (off by default, VOIX_GROUPES) ---------------

GROUP_SENTENCES = 4  # a group says at most this many sentences (and at least two beats)
GROUP_CHARS = 600  # and at most this many characters: one call stays short


def group_beats(says: list[str]) -> list[list[int]]:
    """Indexes of the beats said together: consecutive beats of a step while the group has at
    most GROUP_SENTENCES sentences and GROUP_CHARS characters; a beat without speech is alone."""
    groups: list[list[int]] = []
    current: list[int] = []
    count = chars = 0
    for i, say in enumerate(says):
        text = spoken_text(say)
        if not text:
            groups += [current, [i]] if current else [[i]]
            current, count, chars = [], 0, 0
            continue
        n = max(1, len(re.findall(r"[.!?…]+(?=\s|$)", text)))
        if current and (count + n > GROUP_SENTENCES or chars + len(text) > GROUP_CHARS):
            groups.append(current)
            current, count, chars = [], 0, 0
        current.append(i)
        count, chars = count + n, chars + len(text)
    return groups + ([current] if current else [])


def split_group(says: list[str], said: "Said") -> list[dict] | None:
    """The beats of a group said in one file: each one starts `start` s into it (cut in the
    middle of the silence between two beats), keeps its own word timings (from 0, so that an
    interruption stops on the right word) and tells the silence the voice already left after
    it (`gap`). None when the words cannot be put back on the beats (said one by one then)."""
    timings = [WordTiming(w["word"], w["start"], w["end"]) for w in said.words]
    aligned = align_words(" ".join(says), timings)
    counts = [len(s.split()) for s in says]
    if not aligned or len(aligned) != sum(counts) or not all(counts):
        return None
    parts, pos = [], 0
    for n in counts:
        parts.append(aligned[pos : pos + n])
        pos += n
    cuts = [0.0]
    for before, after in zip(parts, parts[1:], strict=False):
        if after[0].start < before[-1].end:
            return None
        cuts.append((before[-1].end + after[0].start) / 2)
    cuts.append(max(said.duration_s, parts[-1][-1].end))
    out = []
    for i, words in enumerate(parts):
        start, end = cuts[i], cuts[i + 1]
        gap = parts[i + 1][0].start - words[-1].end if i + 1 < len(parts) else 0.0
        out.append(
            {
                "url": said.url,
                "duration": round(end - start, 3),
                "words": [
                    {
                        "word": w.word,
                        "start": round(w.start - start, 3),
                        "end": round(w.end - start, 3),
                    }
                    for w in words
                ],
                "start": round(start, 3),
                "gap": round(max(0.0, gap), 3),
            }
        )
    return out


@dataclass(frozen=True)
class Said:
    """One text said: its audio file and timings (cached)."""

    hash: str
    ext: str
    duration_s: float
    words: list[dict]  # {"word", "start", "end"}: words of the spoken text

    @property
    def url(self) -> str:
        return f"{AUDIO_ROUTE}/{self.hash}.{self.ext}"


def fingerprint(spec: VoiceSpec, text: str, emotion: str = "") -> str:
    pitch = f"|{spec.pitch}" if spec.pitch else ""  # S12b: older hashes unchanged
    # S13u: the rate is in the key: a sentence cached at the old rate is never served again
    pitch += f"|rate:{spec.rate}" if spec.rate else ""
    # S13f: two Gemini voices that differ by their style only are two voices
    style = f"|style:{hashlib.sha256(spec.style.encode()).hexdigest()[:8]}" if spec.style else ""
    # SV5: a sentence said with an emotion is another sound (older hashes unchanged)
    style += f"|emotion:{emotion}" if emotion else ""
    key = f"{spec.provider}|{spec.model}|{spec.voice}{pitch}{style}|{normalized(text)}"
    return hashlib.sha256(key.encode("utf-8")).hexdigest()[:32]


class TtsCacheRow(Base):
    __tablename__ = "tts_cache"

    hash: Mapped[str] = mapped_column(String(32), primary_key=True)
    voice: Mapped[str] = mapped_column(String(48))
    provider: Mapped[str] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(64))
    chars: Mapped[int] = mapped_column(Integer, default=0)
    ext: Mapped[str] = mapped_column(String(8))
    duration_s: Mapped[float] = mapped_column(Float, default=0.0)
    words: Mapped[str] = mapped_column(Text, default="[]")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class CacheIndex(Protocol):
    async def add(self, spec: VoiceSpec, text: str, said: Said) -> None: ...


class DbCacheIndex:
    """One row per cached audio (table `tts_cache`, migration 0005)."""

    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
        self.sessionmaker = sessionmaker

    async def add(self, spec: VoiceSpec, text: str, said: Said) -> None:
        async with self.sessionmaker() as session:
            await session.merge(
                TtsCacheRow(
                    hash=said.hash,
                    voice=spec.name,
                    provider=spec.provider,
                    model=spec.model,
                    chars=len(text),
                    ext=said.ext,
                    duration_s=said.duration_s,
                    words=json.dumps(said.words, ensure_ascii=False),
                    created_at=datetime.now(UTC),
                )
            )
            await session.commit()


class TtsJournal(Protocol):
    async def add(self, record: TtsCallRecord) -> None: ...


class MemoryTtsJournal:
    def __init__(self) -> None:
        self.records: list[TtsCallRecord] = []

    async def add(self, record: TtsCallRecord) -> None:
        self.records.append(record)


@dataclass
class VoiceCache:
    folder: Path
    index: CacheIndex | None = None
    inflight: dict[str, asyncio.Future] = field(default_factory=dict)
    # SV6: the sentences whose stream runs (fingerprint -> what the player was given at the
    # first piece), until the stream is over (cached, or cut and said again by a backup
    # voice): asked again meanwhile, a sentence is never said (paid) a second time
    streaming: dict[str, "Said"] = field(default_factory=dict)
    # P2 (feedback 92): the loudness of every sentence cached (LUFS); None: VOIX_SONIE_LUFS;
    # 0 or more: kept as said
    lufs: float | None = None

    def target_lufs(self) -> float | None:
        if self.lufs is None:
            from app.config import get_settings

            self.lufs = get_settings().voix_sonie_lufs
        return self.lufs if self.lufs < 0 else None

    def get(self, digest: str) -> Said | None:
        meta = self.folder / f"{digest}.json"
        if not meta.is_file():
            return None
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
            said = Said(digest, data["ext"], float(data["duration_s"]), list(data["words"]))
        except (ValueError, KeyError, TypeError):
            return None
        return said if (self.folder / f"{digest}.{said.ext}").is_file() else None

    def path(self, digest: str, ext: str) -> Path:
        return self.folder / f"{digest}.{ext}"

    async def put(self, spec: VoiceSpec, text: str, digest: str, result: TTSResult) -> Said:
        ext = EXTENSIONS.get(result.mime_type, "mp3")
        words = [
            {"word": w.word, "start": round(w.start_s, 3), "end": round(w.end_s, 3)}
            for w in result.words
        ]
        said = Said(digest, ext, round(result.duration_s, 3), words)
        self.folder.mkdir(parents=True, exist_ok=True)
        audio, target = result.audio, self.target_lufs()
        if target is not None:  # P2: same loudness for every voice (tutors, Gribou, phrases)
            audio = await normalize(audio, result.mime_type, target)
        self.path(digest, ext).write_bytes(audio)
        meta = {"ext": ext, "duration_s": said.duration_s, "words": words, "voice": spec.name}
        if target is not None:
            meta["sonie"] = target
        # the metadata last: a cache entry exists only once its audio is written
        self.path(digest, "json").write_text(json.dumps(meta, ensure_ascii=False), "utf-8")
        if self.index is not None:
            try:
                await self.index.add(spec, text, said)
            except Exception:  # noqa: BLE001
                log.exception("voice cache: cannot write the tts_cache row")
        return said


_WAKES: set[asyncio.Task] = set()  # F1: the wakes under way


@dataclass
class LessonVoice:
    """The voice of one lesson (see the module docstring)."""

    spec: VoiceSpec
    tts: LimitedTTS
    cache: VoiceCache
    journal: TtsJournal = field(default_factory=MemoryTtsJournal)
    lesson: str = ""
    student: str = ""
    enabled: bool = True
    tasks: dict[str, asyncio.Task] = field(default_factory=dict)
    signatures: dict[str, tuple] = field(default_factory=dict)
    cost_usd: float = 0.0
    chars: int = 0
    seconds: float = 0.0
    calls: int = 0
    on_said: Callable[[str, Said, float], None] | None = None
    # S11d: the relances said on demand go first (LIVE), their pre-generation last (LIBRARY)
    priority: Priority = Priority.VOICE
    series: str = "lecon"
    says: dict[str, tuple[list[str], list[str]]] = field(default_factory=dict)
    planned: asyncio.Event = field(default_factory=asyncio.Event)
    announces: dict[str, str] = field(default_factory=dict)  # S11f: step id -> announce
    # SV1b: the backup voices and their TTS (through the same adapter and limits), tried in
    # order (SV3: a chain, Inworld then Pocket); empty: none
    backups: list[tuple[VoiceSpec, LimitedTTS]] = field(default_factory=list)
    # SN1: the beats of a step said by groups of sentences in one call (VOIX_GROUPES); False:
    # one call per beat, as before (same texts, same cache keys)
    groups: bool = False
    # P1: the sentences (fingerprints) of this lesson already said or served from the cache
    served: set[str] = field(default_factory=set)
    # F1: the steps said beat by beat as their beats came (never by groups: each beat said
    # alone is found in the cache when the whole step comes)
    alone: set[str] = field(default_factory=set)
    # D4: the last failure of a synthesis (None: none yet), read by `voix relances`
    last_error: Exception | None = None
    # SV5: the sentences said in pieces (VOIX_FLUX names this voice's provider, and its adapter
    # streams); the ends of the streams under way (awaited by `drain`)
    flux: bool = False
    flux_tasks: set[asyncio.Task] = field(default_factory=set)
    PLAN_WAIT_S = 120.0  # the header comes with the first answer of the model

    @property
    def backup(self) -> tuple[VoiceSpec, LimitedTTS] | None:
        """SV1b: the first backup voice (None: none)."""
        return self.backups[0] if self.backups else None

    @backup.setter
    def backup(self, value: tuple[VoiceSpec, LimitedTTS] | None) -> None:
        self.backups = [value] if value is not None else []

    # --- S11d: spoken start, change of tutor -----------------------------------------------

    def start(self, hello: str, more: list[str] | None = None) -> None:
        """S11g: « Bonjour … ! » (S11d: « Voyons ça… »), said as one part `_debut` (S11g2:
        the statement is no longer read: step 1 explains it on the board); S11h: `more`, the
        sentence that follows it while the lesson is written (one beat each)."""
        if not self.enabled:
            return
        self._part(START, [hello, *(more or [])], Priority.LIVE)  # C4: the start goes first

    def announce(self, plan: str | list[str]) -> None:
        """The plan announced (`_plan`), once the header is there (S11g2: one text per beat
        of the step `programme`)."""
        texts = [plan] if isinstance(plan, str) else [t for t in plan if t]
        if self.enabled and texts and PLAN not in self.tasks:
            self._part(PLAN, texts, Priority.LIVE)  # C4: the board's first words go first
        self.planned.set()

    def _part(self, part: str, texts: list[str], priority: Priority = Priority.VOICE) -> None:
        self.says[part] = (texts, [])
        self.signatures[part] = (tuple(texts), ())
        with call_context(priority=priority):
            self.tasks[part] = asyncio.create_task(self._step(part, texts, []))

    def switch(
        self,
        spec: VoiceSpec,
        tts: LimitedTTS | None = None,
        backups: list[tuple[VoiceSpec, LimitedTTS]] | None = None,
        flux: bool | None = None,
    ) -> None:
        """Another voice from now on: what was already said is said again with it (in
        background, the texts unchanged); the player asks for it again. SV3: with its own TTS
        when it is another provider, and the backup chain of the new tutor. SV6: `flux`, whether
        the new voice is said in pieces (None: unchanged)."""
        if backups is not None:
            self.backups = backups
        if spec == self.spec:
            return
        self.spec = spec
        if tts is not None:
            self.tts = tts
        if flux is not None:  # SV6: VOIX_FLUX names the new voice's provider, or not
            self.flux = flux
        for step_id, (beats, solution) in list(self.says.items()):
            with call_context(priority=Priority.VOICE):
                self.tasks[step_id] = asyncio.create_task(self._step(step_id, beats, solution))

    def prepare(
        self,
        step: Step | dict,
        announce: str = "",
        priority: Priority = Priority.VOICE,
        alone: bool = False,
    ) -> None:
        """Starts the synthesis of the beats of `step` (a step or its JSON); nothing when the
        voice is off. A step written again (same id, other texts) is said again. S11f:
        `announce`, the sentence of the passage through the plan before the step (« Étape
        suivante : … »), said with it (`announce` of its voice)."""
        if not self.enabled:
            return
        step_id, beats, solution = says_of(step)
        if alone:  # F1: a step coming beat by beat
            self.alone.add(step_id)
        signature = (tuple(beats), tuple(solution), announce)
        if self.signatures.get(step_id) == signature:
            return
        self.signatures[step_id] = signature
        self.says[step_id] = (beats, solution)
        if announce:
            self.announces[step_id] = announce
        with call_context(priority=priority):  # C4: the first beat of a lesson goes first
            task = asyncio.create_task(self._step(step_id, beats, solution))
        self.tasks[step_id] = task

    def warm(self, say: str, priority: Priority = Priority.VOICE) -> None:
        """S11g2: a beat of step 1 read in the stream before its step: its synthesis starts
        now (cache by fingerprint: `prepare` of the step finds it done or under way)."""
        text = spoken_text(say) if self.enabled else ""
        if not text or fingerprint(self.spec, text) in self.cache.inflight:
            return
        with call_context(priority=priority):
            task = asyncio.create_task(self.say(text, "_etape1"))
        self.tasks[f"_tot{len(self.tasks)}"] = task

    def wake(self) -> None:
        """F1: before a decision, the voice's provider (and its backup) woken in background:
        its connection opened, nothing said nor billed (`LimitedTTS.wake`)."""
        if not self.enabled:
            return
        for tts in [self.tts, *(b[1] for b in self.backups)]:
            task = asyncio.create_task(tts.wake())
            _WAKES.add(task)  # kept until done (never collected while it runs)
            task.add_done_callback(_WAKES.discard)

    async def step_voice(self, step_id: str) -> dict | None:
        """{"beats": [...], "solution": [...]} for a prepared step, None if never prepared."""
        task = self.tasks.get(step_id)
        if task is None and step_id == PLAN and self.enabled:
            with contextlib.suppress(TimeoutError):  # S11d: the header is not there yet
                await asyncio.wait_for(self.planned.wait(), self.PLAN_WAIT_S)
            task = self.tasks.get(step_id)
        if task is None:
            return None
        said = await asyncio.shield(task)
        if step_id in (START, PLAN):  # S11d: the texts said, shown while they are said
            said = {**said, "texts": self.says[step_id][0]}
        return said

    async def drain(self) -> None:
        with contextlib.suppress(Exception):
            await asyncio.gather(*self.tasks.values(), return_exceptions=True)
        with contextlib.suppress(Exception):  # SV5: the streams still coming
            await asyncio.gather(*list(self.flux_tasks), return_exceptions=True)

    async def _step(self, step_id: str, beats: list[str], solution: list[str]) -> dict:
        announce = self.announces.get(step_id, "")
        texts = beats + solution + ([announce] if announce else [])
        grouped = step_id not in (START, PLAN) and step_id not in self.alone
        if self.groups and self.spec.word_timings and grouped:
            rest = asyncio.gather(*(self.beat(step_id, s) for s in texts[len(beats) :]))
            said = [*await self._grouped(step_id, beats), *await rest]
        else:
            said = await asyncio.gather(*(self.beat(step_id, s) for s in texts))
        out = {
            "step": step_id,
            "beats": said[: len(beats)],
            "solution": said[len(beats) : len(beats) + len(solution)],
        }
        if announce:
            out["announce"] = said[-1]
        return out

    async def _grouped(self, step_id: str, says: list[str]) -> list[dict | None]:
        """SN1: the beats of a step, said group by group (a group of one beat: as before)."""

        async def group(indexes: list[int]) -> list[dict | None]:
            mine = [says[i] for i in indexes]
            if len(mine) > 1:
                said = await self.say(" ".join(spoken_text(s) for s in mine), step_id)
                parts = split_group(mine, said) if said is not None else None
                if parts is not None:
                    return parts
            return list(await asyncio.gather(*(self.beat(step_id, s) for s in mine)))

        done = await asyncio.gather(*(group(g) for g in group_beats(says)))
        return [beat for part in done for beat in part]

    async def beat(self, step_id: str, say: str) -> dict | None:
        """One beat: {"url", "duration", "words"} (words of the `say`, or null: estimated by
        the player over the duration), None when it has no speech or the synthesis failed."""
        text = spoken_text(say)
        if not text:
            return None
        said = await self.say(text, step_id)
        if said is None:
            return None
        timings = [WordTiming(w["word"], w["start"], w["end"]) for w in said.words]
        aligned = align_words(say, timings)
        return {
            "url": said.url,
            "duration": said.duration_s,
            "words": [w.as_dict() for w in aligned] if aligned else None,
        }

    INFLIGHT_WAIT_S = 1.5  # R32: `cached_beat` waits this long for a phrase being said

    async def cached_beat(self, say: str) -> dict | None:
        """R31: one beat from the cache only (never synthesized: no wait, no cost), as `beat`
        gives it; None when it is not cached (the browser shows its text instead)."""
        text = spoken_text(say)
        if not text:
            return None
        said, digest = None, ""
        # R32: the text said (`spoken_text`, as `beat` says it), then the text as written: before
        # R32, `voix relances` cached the phrases as written (« Pas grave, on regarde ensemble ! »
        # with its space before « ! »), so `?cache=seul` never found them; then the backup voice
        for spec in [self.spec, *(b[0] for b in self.backups)]:
            for variant in dict.fromkeys([text, normalized(say)]):
                digest = fingerprint(spec, variant)
                said = self.cache.get(digest)
                if said is not None:
                    break
            if said is not None:
                break
        if said is None:
            # R32 (R2 G3): being said now (the warm-up at the start of the lesson): waited for
            # a little, never synthesized here
            digest = fingerprint(self.spec, text)
            said = self._running(digest)  # SV6: its stream runs: the same URL, no wait
            pending = self.cache.inflight.get(digest) if said is None else None
            if pending is not None:
                with contextlib.suppress(TimeoutError):
                    said = await asyncio.wait_for(asyncio.shield(pending), self.INFLIGHT_WAIT_S)
        if said is None:
            return None
        await self._served(text, "", digest, said)
        timings = [WordTiming(w["word"], w["start"], w["end"]) for w in said.words]
        aligned = align_words(say, timings)
        return {
            "url": said.url,
            "duration": said.duration_s,
            "words": [w.as_dict() for w in aligned] if aligned else None,
        }

    async def say(self, text: str, phrase: str = "", emotion: str = "") -> Said | None:
        """One sentence said (cache first). SV5: `emotion`, a name of `[emotions]`."""
        digest = fingerprint(self.spec, text, emotion)
        cached = self.cache.get(digest)
        if cached is not None:
            await self._served(text, phrase, digest, cached)
            return cached
        running = self._running(digest)
        if running is not None:  # SV6: never a second paid stream for the same sentence
            await self._served(text, phrase, digest, running)
            return running
        pending = self.cache.inflight.get(digest)
        if pending is not None:
            said = await asyncio.shield(pending)
            if said is not None:
                await self._served(text, phrase, digest, said)
            return said
        future: asyncio.Future = asyncio.get_running_loop().create_future()
        self.cache.inflight[digest] = future
        try:
            said = await self._synthesize(text, digest, phrase, emotion)
            future.set_result(said)
            return said
        except BaseException:
            future.set_result(None)
            raise
        finally:
            self.cache.inflight.pop(digest, None)

    def _running(self, digest: str) -> Said | None:
        """SV6: the sentence as the player already has it while its stream runs (the same URL,
        the estimated duration), or, its stream cut, as a backup voice said it again (its own
        file, real duration and words); None: to say."""
        running = self.cache.streaming.get(digest)
        if running is not None:
            return running
        other = flux_audio.replaced(digest)
        return self.cache.get(other[0]) if other is not None else None

    def _request(self, spec: VoiceSpec, text: str, emotion: str):
        """SV5: the request of a voice, with the emotion in its provider's words."""
        return spec.request(text, emotion=emotion_style(emotion, spec.provider) if emotion else "")

    async def _synthesize(
        self, text: str, digest: str, phrase: str, emotion: str = ""
    ) -> Said | None:
        t0 = time.monotonic()
        record = TtsCallRecord(
            series=self.series,
            code="",
            lesson=self.lesson[:32],
            student=self.student[:64],
            voice=self.spec.name,
            provider=self.spec.provider,
            model=self.spec.model,
            voice_id=self.spec.voice,
            phrase=phrase[:48],
            chars=len(text),
        )
        if self.flux and self.tts.streams:  # SV5: given to the player at the first piece
            return await self._stream(text, digest, phrase, emotion, record, t0)
        try:
            with call_context(priority=self.priority):
                result = await self.tts.synthesize(self._request(self.spec, text, emotion))
            said = await self.cache.put(self.spec, text, digest, result)
            self.served.add(digest)  # P1: said for this lesson (not a sentence of the cache)
        except Exception as err:  # noqa: BLE001 - a beat without sound, never a stopped lesson
            self.last_error = err  # D4: read by `voix relances` (out of credit: it stops)
            if isinstance(err, ProviderCreditError) and err.skipped:
                # R21: the provider is known out of credit (alert already logged once): no
                # call, no line per sentence; the backup voice if there is one, else no sound
                return await self._backup(text, phrase, err, emotion)
            record.outcome, record.error = "erreur", (str(err) or repr(err))[:300]
            record.total_s = round(time.monotonic() - t0, 3)
            log.warning(
                "voice of lesson %s: synthesis failed: %s", self.lesson, str(err) or repr(err)
            )
            await self._log(record)
            return await self._backup(text, phrase, err, emotion)
        return await self._done(text, said, result, record, t0)

    async def _done(
        self, text: str, said: Said, result: TTSResult, record: TtsCallRecord, t0: float
    ) -> Said:
        """The record, the counters and `on_said` of a sentence said by the lesson's voice."""
        record.outcome = "ok"
        record.billed_chars = result.billed_chars
        record.input_tokens = result.input_tokens
        record.audio_tokens = result.audio_tokens
        record.duration_s = round(result.duration_s, 3)
        record.words = len(result.words)
        record.cost_usd = round(cost(self.spec, text, result), 6)
        record.total_s = round(time.monotonic() - t0, 3)
        self.cost_usd += record.cost_usd
        self.chars += len(text)
        self.seconds += result.duration_s
        self.calls += 1
        await self._log(record)
        if self.on_said:
            self.on_said(text, said, record.cost_usd)
        return said

    async def _stream(
        self,
        text: str,
        digest: str,
        phrase: str,
        emotion: str,
        record: TtsCallRecord,
        t0: float,
    ) -> Said | None:
        """SV5: the sentence in pieces: returned at the first piece (duration estimated from the
        text, words estimated by the player); the rest is read in background, then cached and
        logged. A failure before the first piece: the backup voices, as for a whole call.
        SV6: while the stream runs the sentence stays in `cache.streaming` (asked again: the
        same answer, no second call). Cut after the first piece (logged): the whole sentence is
        said again, once, by the backup voices and cached under their fingerprint; the URL the
        player has serves that file (`flux.replace`); without a backup voice the URL answers
        410 (`flux.mark_cut`) and the sentence is tried again the next time it is asked."""
        live = flux_audio.open_flux(digest)
        first: asyncio.Future = asyncio.get_running_loop().create_future()
        request = self._request(self.spec, text, emotion)
        estimated = Said(
            digest, "wav", round(len(text.split()) / max(self.spec.words_per_s, 0.5), 3), []
        )

        async def run() -> None:
            result: TTSResult | None = None
            try:
                with call_context(priority=self.priority):
                    async for chunk in self.tts.stream(request):
                        if chunk.result is not None:
                            result = chunk.result
                            continue
                        live.push(chunk.pcm, chunk.rate)
                        if not first.done():
                            self.cache.streaming[digest] = estimated
                            self.served.add(digest)  # P1: this lesson's own sentence
                            first.set_result(round(time.monotonic() - t0, 3))
                if result is None:
                    raise ProviderError("stream ended without the whole sentence")
                said = await self.cache.put(self.spec, text, digest, result)
                self.served.add(digest)
                flux_audio.forget(digest)
                self.cache.streaming.pop(digest, None)
                flux_audio.close_flux(digest, live)
                if not first.done():  # one piece only: it came with the end
                    first.set_result(round(time.monotonic() - t0, 3))
                await self._done(text, said, result, record, t0)
            except Exception as err:  # noqa: BLE001 - logged, never a stopped lesson
                if not first.done():
                    flux_audio.close_flux(digest, live, failed=True)
                    first.set_exception(err)
                    return
                # SV6: cut after the first piece: the URL is already with the player
                flux_audio.mark_cut(digest)
                flux_audio.close_flux(digest, live, failed=True)
                try:
                    self.last_error = err
                    record.outcome, record.error = "erreur", f"flux coupé : {err}"[:300]
                    record.total_s = round(time.monotonic() - t0, 3)
                    log.warning("voice of lesson %s: stream cut: %s", self.lesson, err)
                    await self._log(record)
                    # the whole sentence again, once, by the backup voices (their own
                    # fingerprint in the cache: the tutor's voice is never replaced there)
                    again = await self._backup(text, phrase, err, emotion)
                    if again is not None:
                        flux_audio.replace(digest, again.hash, again.ext)
                finally:
                    self.cache.streaming.pop(digest, None)

        task = asyncio.create_task(run())
        self.flux_tasks.add(task)
        task.add_done_callback(self.flux_tasks.discard)
        try:
            await asyncio.shield(first)
        except Exception as err:  # noqa: BLE001 - as a whole call that failed
            self.last_error = err
            if isinstance(err, ProviderCreditError) and err.skipped:
                return await self._backup(text, phrase, err, emotion)
            record.outcome, record.error = "erreur", (str(err) or repr(err))[:300]
            record.total_s = round(time.monotonic() - t0, 3)
            log.warning("voice of lesson %s: stream failed: %s", self.lesson, err)
            await self._log(record)
            return await self._backup(text, phrase, err, emotion)
        cached = self.cache.get(digest)
        if cached is not None:  # already whole (a short sentence)
            return cached
        return estimated

    async def _backup(
        self, text: str, phrase: str, cause: Exception, emotion: str = ""
    ) -> Said | None:
        """SV1b: the sentence said by the backup voices after a failure of the provider (not
        of the configuration, not of the disk), each in order (SV3); None when there is no
        backup or they all fail."""
        if not isinstance(cause, ProviderError) or isinstance(cause, ProviderConfigError):
            return None
        for spec, tts in self.backups:
            if tts.name == self.tts.name:
                continue
            said = await self._backup_one(spec, tts, text, phrase, cause, emotion)
            if said is not None:
                return said
        return None

    async def _backup_one(
        self,
        spec: VoiceSpec,
        tts: LimitedTTS,
        text: str,
        phrase: str,
        cause: Exception,
        emotion: str = "",
    ) -> Said | None:
        """SV1b: one backup voice says the sentence (None: it failed too)."""
        digest = fingerprint(spec, text, emotion)
        why = f"secours de {self.spec.name} ({type(cause).__name__})"
        cached = self.cache.get(digest)
        if cached is not None:
            log.warning("voice of lesson %s: %s, from the cache", self.lesson, why)
            return cached
        t0 = time.monotonic()
        record = TtsCallRecord(
            series=self.series,
            code="",
            lesson=self.lesson[:32],
            student=self.student[:64],
            voice=spec.name,
            provider=spec.provider,
            model=spec.model,
            voice_id=spec.voice,
            phrase=phrase[:48],
            chars=len(text),
        )
        try:
            await tts.warm()  # a local model is loaded outside the call timeout
            with call_context(priority=self.priority):
                result = await tts.synthesize(self._request(spec, text, emotion))
            said = await self.cache.put(spec, text, digest, result)
            self.served.add(digest)
        except Exception as err:  # noqa: BLE001 - the beat stays without sound, as before
            if isinstance(err, ProviderCreditError) and err.skipped:
                return None  # R21: the backup provider out of credit too (already logged once)
            record.outcome, record.error = "erreur", f"{why} : {err}"[:300]
            record.total_s = round(time.monotonic() - t0, 3)
            log.warning("voice of lesson %s: %s failed: %s", self.lesson, why, err)
            await self._log(record)
            return None
        record.outcome, record.error = "ok", why  # the journal says it was the backup voice
        record.billed_chars = result.billed_chars
        record.duration_s = round(result.duration_s, 3)
        record.words = len(result.words)
        record.cost_usd = round(cost(spec, text, result), 6)
        record.total_s = round(time.monotonic() - t0, 3)
        self.cost_usd += record.cost_usd
        self.chars += len(text)
        self.seconds += result.duration_s
        self.calls += 1
        log.warning("voice of lesson %s: %s, said by %s", self.lesson, why, spec.name)
        await self._log(record)
        if self.on_said:
            self.on_said(text, said, record.cost_usd)
        return said

    async def _served(self, text: str, phrase: str, digest: str, said: Said) -> None:
        """P1: a sentence of this lesson served without a synthesis of its own (already in the
        cache, or being said for another lesson) is logged once, outcome « cache », cost 0: the
        admin page counts the share of the cache. Asked again in the same lesson: not again."""
        if not self.lesson or digest in self.served:
            return
        self.served.add(digest)
        await self._log(
            TtsCallRecord(
                series=self.series,
                code="",
                lesson=self.lesson[:32],
                student=self.student[:64],
                voice=self.spec.name,
                provider=self.spec.provider,
                model=self.spec.model,
                voice_id=self.spec.voice,
                phrase=phrase[:48],
                chars=len(text),
                duration_s=said.duration_s,
                outcome="cache",
            )
        )

    async def _log(self, record: TtsCallRecord) -> None:
        try:
            await self.journal.add(record)
        except Exception:  # noqa: BLE001
            log.exception("voice journal: cannot write the call record")

    def summary(self) -> dict[str, Any]:
        return {
            "voice": self.spec.name,
            "voice_cost_usd": round(self.cost_usd, 6),
            "voice_chars": self.chars,
            "voice_s": round(self.seconds, 2),
            "voice_calls": self.calls,
        }
