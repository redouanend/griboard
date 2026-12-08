"""SN1: formulas and units said by the code (no call to a voice)."""
# ruff: noqa: E501

import pytest

from app.providers.voices import VoiceSpec
from app.voice.lesson import fingerprint
from app.voice.speech import spoken_text

# formulas of the statements of the recette (docs/recette/ENONCES.md) and of the same kinds
SPOKEN = [
    ("On a dh/dt = 1/(2π) m/min.", "On a dh sur dt = 1 sur (2 pi) m/min."),
    (
        "f(x) = (x+1)e^(−x) sur [0 ; +∞[",
        "f de x = (x+1)e puissance moins x sur l'intervalle de 0 inclus à plus l'infini exclu",
    ),
    ("à 10⁻² près", "à 10 puissance moins 2 près"),
    ("2√(h(2 − h))", "2 racine de (h(2 moins h))"),
    ("$\\frac{dh}{dt} = \\frac{1}{4}$", "dh sur dt = 1 sur 4"),
    (
        "(a+b)² puis x^2 et x^{n+1}",
        "(a+b), le tout au carré puis x au carré et x puissance n plus 1",
    ),
    ("\\sqrt{3} ≈ 1,73", "racine de 3 environ 1,73"),
    ("3/4 du réservoir, 1/2 puis 7/10", "trois quarts du réservoir, un demi puis 7 sur 10"),
    (
        "]-∞ ; 2] et ]0 ; 1[ et [0 ; 1]",
        "l'intervalle de moins l'infini exclu à 2 inclus et l'intervalle ouvert de 0 à 1 et l'intervalle fermé de 0 à 1",
    ),
    ("3 m·s⁻¹ et 2 g/L et 5 N·m", "3 mètres par seconde et 2 grammes par litre et 5 newtons mètre"),
    (
        "3 kW·h et 1,5 mol/L et 2 m·s⁻²",
        "3 kilowattheures et 1,5 mole par litre et 2 mètres par seconde carrée",
    ),
]


@pytest.mark.parametrize(("say", "spoken"), SPOKEN)
def test_formulas_said_in_oral_french(say: str, spoken: str) -> None:
    assert spoken_text(say) == spoken


# sentences read as before SN1: their spoken text, hence the cache key of their voice, is the
# same (a changed key would have every cached voice synthesized, and paid, again)
UNCHANGED = [
    ("Le débit est de 0,5 m³/min.", "Le débit est de 0,5 mètre cube par minute."),
    ("9,8 m/s² et 90 km/h", "9,8 mètres par seconde carrée et 90 kilomètres par heure"),
    (
        "Le 12/05/2026, et/ou peut-être [voir ; plus loin].",
        "Le 12/05/2026, et/ou peut-être [voir; plus loin].",
    ),
    (
        "Bien vu ! Et maintenant, que se passe-t-il quand t devient grand ?",
        "Bien vu! Et maintenant, que se passe-t-il quand t devient grand?",
    ),
    ("Donc −3x² + U_p ≈ 2 × π", "Donc moins 3x au carré + u pé environ 2 fois pi"),
    (
        "Regarde [la figure](x) : **attention** au signe - ici.",
        "Regarde la figure: attention au signe moins ici.",
    ),
]


@pytest.mark.parametrize(("say", "spoken"), UNCHANGED)
def test_plain_sentences_keep_their_spoken_text(say: str, spoken: str) -> None:
    assert spoken_text(say) == spoken


def test_cache_key_of_a_plain_sentence_is_the_one_of_before() -> None:
    spec = VoiceSpec(
        name="speechify-romain", provider="speechify", model="simba-multilingual", voice="raphael"
    )
    text = spoken_text(
        "Une suite géométrique de raison q, c'est une suite où l'on multiplie par q."
    )
    # computed on main (a89ac5b) with the same spec and sentence
    assert fingerprint(spec, text) == "8a6a1acb3fe3314ee2f60578c8013afb"


# --- groups of sentences (off by default) -------------------------------------------------

import asyncio  # noqa: E402
from pathlib import Path  # noqa: E402

from app.config import Settings  # noqa: E402
from app.providers.audio import mp3_duration, mp3_silence  # noqa: E402
from app.providers.limits import CallLimiter  # noqa: E402
from app.providers.tts import FakeTTS, LimitedTTS  # noqa: E402
from app.voice import samples  # noqa: E402
from app.voice.lesson import LessonVoice, VoiceCache, group_beats  # noqa: E402

SAYS = [
    "On cherche dh/dt.",
    "Le volume vaut π r² h, donc on dérive.",
    "Combien vaut le débit ?",
    "…",
    "Une phrase. Deux phrases. Trois phrases.",
    "Quatre. Cinq.",
]


class CountingTTS(FakeTTS):
    def __init__(self) -> None:
        self.texts: list[str] = []

    async def synthesize(self, request):
        self.texts.append(request.text)
        return await super().synthesize(request)


def _voice(tmp_path: Path, groups: bool) -> tuple[LessonVoice, CountingTTS]:
    tts = CountingTTS()
    spec = VoiceSpec(name="v", provider="fake", model="m", voice="x", word_timings=True)
    limited = LimitedTTS(
        tts,
        CallLimiter(
            "fake",
            max_concurrency=4,
            timeout_s=30.0,
            max_retries=0,
            backoff_base_s=0.0,
            backoff_max_s=0.0,
        ),
    )
    voice = LessonVoice(spec, limited, VoiceCache(tmp_path), groups=groups)
    return voice, tts


def _step(voice: LessonVoice) -> dict:
    async def go() -> dict:
        voice.prepare({"id": "e1", "beats": [{"say": s} for s in SAYS]})
        return await voice.step_voice("e1")

    return asyncio.run(go())


def test_groups_are_off_by_default_and_change_nothing(tmp_path: Path) -> None:
    assert Settings(_env_file=None).voix_groupes is False
    voice, tts = _voice(tmp_path, groups=False)
    out = _step(voice)
    assert sorted(tts.texts) == sorted(spoken_text(s) for s in SAYS if spoken_text(s))
    assert all(b is None or ("start" not in b and "gap" not in b) for b in out["beats"])


def test_group_beats_by_sentences() -> None:
    assert group_beats(SAYS) == [[0, 1, 2], [3], [4], [5]]


def test_a_group_is_one_call_and_each_beat_keeps_its_words(tmp_path: Path) -> None:
    voice, tts = _voice(tmp_path, groups=True)
    out = _step(voice)
    assert len(tts.texts) == 3  # the group of three beats, then two beats alone
    assert tts.texts[0] == " ".join(spoken_text(s) for s in SAYS[:3])
    first, second, third = out["beats"][:3]
    assert first["url"] == second["url"] == third["url"]
    assert first["start"] == 0 and second["start"] > 0 and third["start"] > second["start"]
    for beat, say in zip(out["beats"][:3], SAYS[:3], strict=True):
        # the words of the beat as written, timed from 0: an interruption cuts on the right word
        assert [w["word"] for w in beat["words"]] == say.split()
        assert beat["words"][0]["start"] >= 0
        assert beat["words"][-1]["end"] <= beat["duration"] + 1e-6
    assert out["beats"][3] is None  # a silent beat
    assert "start" not in out["beats"][4]  # alone: said as before, same cache key
    assert fingerprint(voice.spec, spoken_text(SAYS[4])) in out["beats"][4]["url"]


def test_mp3_silence_has_the_format_and_the_length_asked() -> None:
    frame = bytes([0xFF, 0xFB, 0x90, 0x64]) + b"\x11" * 413  # MPEG-1 layer III, 128 kbps, 44.1 kHz
    quiet = mp3_silence(frame * 3, 0.6)
    assert abs(mp3_duration(quiet) - 0.6) < 0.03
    assert mp3_silence(b"not an mp3", 0.6) == b""


def test_listening_series_sentences_against_groups(tmp_path: Path) -> None:
    spec = VoiceSpec(name="v", provider="fake", model="m", voice="x", label="Voix")
    tts = CountingTTS()
    limited = LimitedTTS(
        tts,
        CallLimiter(
            "fake",
            max_concurrency=4,
            timeout_s=30.0,
            max_retries=0,
            backoff_base_s=0.0,
            backoff_max_s=0.0,
        ),
    )
    run = samples.SampleRun(
        tmp_path, [spec], lambda _p: limited, 1.0, simulated=True, log=lambda _m: None
    )
    asyncio.run(run.groups())
    entries = [e for e in run.key.values() if e["serie"] == samples.GROUPES_SERIES]
    assert len(entries) == 2 * len(samples.GROUPES_PASSAGES)
    assert {e["voix"] for e in entries} == {"v+phrases", "v+groupes"}
    by = {(e["phrase"], e["voix"]): e for e in entries}
    assert by[("formule", "v+groupes")]["appels"] == 1
    assert by[("formule", "v+phrases")]["appels"] == len(samples.GROUPES_PASSAGES["formule"])
    calls = len(tts.texts)
    asyncio.run(run.groups())  # already there: nothing said again
    assert len(tts.texts) == calls
