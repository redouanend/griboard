"""S11c: the voice in the lessons (all simulated: FakeTTS, no paid call)."""

import asyncio
import json
from pathlib import Path

import pytest

from app.config import Settings
from app.providers.audio import wav_duration
from app.providers.errors import ProviderError
from app.providers.limits import CallLimiter
from app.providers.tts import FakeTTS, LimitedTTS, TTSRequest, WordTiming
from app.providers.voices import get_voices
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache, fingerprint
from app.voice.speech import align_words, spoken_text

SPEC = get_voices(Settings(_env_file=None))["speechify-romain"]


def limited(inner) -> LimitedTTS:
    s = Settings(_env_file=None, provider_backoff_base_s=0.001, provider_backoff_max_s=0.001)
    return LimitedTTS(inner, CallLimiter.from_settings("tts", s))


class CountingTTS(FakeTTS):
    def __init__(self) -> None:
        super().__init__()
        self.calls: list[str] = []

    async def synthesize(self, request: TTSRequest):
        self.calls.append(request.text)
        await asyncio.sleep(0.01)
        return await super().synthesize(request)


class FailingTTS(FakeTTS):
    async def synthesize(self, request: TTSRequest):
        raise ProviderError("tts:speechify: HTTP 400 bad request")


def voice(tmp_path: Path, inner=None, **kw) -> tuple[LessonVoice, FakeTTS]:
    inner = inner or CountingTTS()
    journal = MemoryTtsJournal()
    v = LessonVoice(SPEC, limited(inner), VoiceCache(tmp_path), journal, "L1", "eleve-7", **kw)
    return v, inner


STEP = {
    "id": "s1",
    "beats": [{"say": "Le volume vaut **12 m³**."}, {"say": "On cherche la hauteur."}],
    "question": {"solution": [{"say": "La hauteur vaut 3 m."}]},
}


# --- text to say ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("say", "spoken"),
    [
        ("Le débit est de **0,2 m³/min**.", "Le débit est de 0,2 mètre cube par minute."),
        ("Il entre 5 m³/min.", "Il entre 5 mètres cubes par minute."),
        ("Donc V ≈ 3,14 × r² × h.", "Donc V environ 3,14 fois r au carré fois h."),
        ("π vaut à peu près 3,14.", "pi vaut à peu près 3,14."),
        ("Une baisse de 20 %.", "Une baisse de 20 pour cent."),
        ("On roule à 90 km/h pendant 2 h.", "On roule à 90 kilomètres par heure pendant 2 heures."),
        ("La tension E vaut 12 V.", "La tension E vaut 12 volts."),
        ("Voir [la figure](#f1) et `x`.", "Voir la figure et x."),
        ("0.16 * 25 donne 4.", "0.16 fois 25 donne 4."),
        ("Sa *dérivée* est $2x$.", "Sa dérivée est 2x."),
        ("Le point M est en haut.", "Le point M est en haut."),  # a letter alone: no unit
        # unknown symbols: left as written (SN1: « h(t) » is said « h de t »)
        ("On note h(t) ↦ ∫ f.", "On note h de t ↦ ∫ f."),
    ],
)
def test_spoken_text(say: str, spoken: str) -> None:
    assert spoken_text(say) == spoken


# --- word timings put back on the `say` -----------------------------------------------------


def timings(text: str, step: float = 0.5) -> list[WordTiming]:
    return [WordTiming(w, i * step, (i + 1) * step) for i, w in enumerate(text.split())]


def test_words_are_put_back_on_the_say() -> None:
    say = "Le débit vaut **0,2 m³/min**, donc V ≈ 4."
    spoken = spoken_text(say)
    words = align_words(say, timings(spoken))
    assert words is not None
    assert [w.word for w in words] == say.split()
    starts = [w.start for w in words]
    assert starts == sorted(starts)
    # « **0,2 » matches « 0,2 »; « m³/min**, » takes the time of « mètre cube par minute, »
    unit = next(w for w in words if w.word.startswith("m³"))
    assert unit.start == pytest.approx(2.0) and unit.end == pytest.approx(4.0)


def test_an_alignment_that_fails_gives_none() -> None:
    assert align_words("Bonjour à tous.", timings("Hello everyone over there")) is None
    assert align_words("", timings("x")) is None
    assert align_words("Bonjour.", []) is None


# --- cache, failures, setting ---------------------------------------------------------------


async def test_the_same_text_is_said_once(tmp_path: Path) -> None:
    v, inner = voice(tmp_path)
    a, b = await asyncio.gather(v.say("Bonjour à tous."), v.say("Bonjour  à tous."))
    assert a == b and len(inner.calls) == 1
    again, _ = voice(tmp_path, inner)  # another lesson, same cache folder
    assert (await again.say("Bonjour à tous.")) == a
    assert len(inner.calls) == 1
    assert len(v.journal.records) == 1 and v.journal.records[0].lesson == "L1"
    assert v.journal.records[0].student == "eleve-7"
    assert v.journal.records[0].cost_usd > 0


def test_the_file_name_says_nothing_of_the_text() -> None:
    digest = fingerprint(SPEC, "Le secret de la leçon")
    assert len(digest) == 32 and "secret" not in digest
    assert fingerprint(SPEC, "Le  secret de la leçon") == digest


async def test_a_step_is_said_with_its_solution(tmp_path: Path) -> None:
    v, inner = voice(tmp_path)
    v.prepare(STEP)
    out = await v.step_voice("s1")
    assert len(out["beats"]) == 2 and len(out["solution"]) == 1
    first = out["beats"][0]
    assert first["url"].startswith("/api/voix/lecon/") and first["url"].endswith(".wav")
    assert [w["word"] for w in first["words"]] == STEP["beats"][0]["say"].split()
    # the beat lasts as long as its audio
    path = tmp_path / first["url"].rsplit("/", 1)[1]
    assert first["duration"] == pytest.approx(wav_duration(path.read_bytes()), abs=0.01)
    assert first["duration"] == pytest.approx(0.3 * len(inner.calls[0].split()))
    v.prepare(STEP)  # the same step again: nothing new
    assert len(inner.calls) == 3


async def test_a_failed_synthesis_gives_a_beat_without_sound(tmp_path: Path) -> None:
    v, _ = voice(tmp_path, FailingTTS())
    v.prepare(STEP)
    out = await v.step_voice("s1")
    assert out["beats"] == [None, None] and out["solution"] == [None]
    assert {r.outcome for r in v.journal.records} == {"erreur"}
    assert "HTTP 400" in v.journal.records[0].error
    assert v.cost_usd == 0


async def test_voice_off_no_call(tmp_path: Path) -> None:
    v, inner = voice(tmp_path, enabled=False)
    v.prepare(STEP)
    assert await v.step_voice("s1") is None
    assert inner.calls == []


# --- routes -----------------------------------------------------------------------------------


def _start(client, **extra) -> list[dict]:
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif", **extra}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    return [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app
    from app.routes import generation

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    generation._CACHES.clear()
    try:
        yield TestClient(app)
    finally:
        get_settings.cache_clear()
        generation._CACHES.clear()


def test_routes_say_the_steps(client) -> None:
    events = _start(client)
    hello = events[0]
    assert hello["voice"] == {
        "name": "inworld15-mini-etienne",
        "active": True,
        "pause": 0.6,
        "step_pause": 1.2,
        "pauses": {"linked": 0.3, "definition": 0.5, "before": 0.7},  # SN1
    }
    sid = hello["id"]
    said = client.get(f"/generation/fil/{sid}/voix/s1").json()
    assert said["type"] == "voice" and said["beats"] and all(said["beats"])
    audio = client.get(said["beats"][0]["url"].removeprefix("/api"))
    assert audio.status_code == 200 and audio.headers["content-type"] == "audio/wav"
    assert "immutable" in audio.headers["cache-control"]
    nxt = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    said2 = client.get(f"/generation/fil/{sid}/voix/{nxt['step']['id']}").json()
    assert said2["type"] == "voice"
    # S11f: « Étape suivante : … » said with every step of the plan but the first
    assert "announce" not in said and said2["announce"]["url"]
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["voice_cost_usd"] > 0 and cost["voice_s"] > 0
    assert cost["total_cost_usd"] == pytest.approx(cost["text_cost_usd"] + cost["voice_cost_usd"])
    # the setting turned off during the lesson: the next steps are not said
    s2 = nxt["step"]["id"]
    out = client.post(f"/generation/fil/{sid}/suite", json={"after": s2, "voix_active": False})
    assert client.get(f"/generation/fil/{sid}/voix/{out.json()['step']['id']}").json() == {
        "type": "none",
        "step": out.json()["step"]["id"],
    }
    assert client.get("/voix/lecon/../../secret.mp3").status_code == 404
    assert client.get("/voix/lecon/" + "0" * 32 + ".mp3").status_code == 404


def test_routes_voice_off_from_the_start(client) -> None:
    events = _start(client, voix_active=False)
    sid = events[0]["id"]
    assert client.get(f"/generation/fil/{sid}/voix/s1").json()["type"] == "none"
    assert client.get(f"/generation/fil/{sid}/cout").json()["voice_calls"] == 0


def test_an_unknown_voice_is_refused(client) -> None:
    body = {"statement": "Un réservoir.", "voix": "inconnue"}
    assert client.post("/generation/fil", json=body).status_code == 422


# --- comparer --fil --voix -------------------------------------------------------------------


async def test_compare_fil_says_the_lessons_within_the_budget(tmp_path: Path) -> None:
    from app.generation.fil_compare import compare_fil
    from app.providers.registry import get_registry
    from app.voice.journal import TtsJsonlJournal
    from tests.test_fil_compare import _Spy

    cache = VoiceCache(tmp_path / "voix-cache")
    journal = TtsJsonlJournal(tmp_path / "voix-journal.jsonl")
    inner = CountingTTS()

    def voice_for(lesson: str) -> LessonVoice:
        return LessonVoice(SPEC, limited(inner), cache, journal, lesson)

    rows, complete = await compare_fil(
        get_registry(),
        ["haiku"],
        [1],
        tmp_path,
        budget_usd=1.0,
        llm_for=_Spy(),
        say=lambda _: None,
        voice_for=voice_for,
    )
    assert complete
    ((_, f),) = rows
    assert f.voice == "speechify-romain" and f.voice_chars > 0 and f.speech_min > 0
    assert f.voice_cost_usd == pytest.approx(journal.spent_usd)
    assert f.said_min > f.speech_min and f.per_minute > 0
    assert "Leçons dites" in (tmp_path / "SYNTHESE-FIL.md").read_text(encoding="utf-8")
    # the voice spent counts in the budget: nothing more is played past it
    rows, complete = await compare_fil(
        get_registry(),
        ["haiku"],
        [2],
        tmp_path,
        budget_usd=journal.spent_usd,
        llm_for=_Spy(),
        say=lambda _: None,
        voice_for=voice_for,
    )
    assert not complete
