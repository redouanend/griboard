"""P2: more teaching lessons (feedback 93) and one loudness for every voice (feedback 92).

The pedagogy rules in the base prompt (under its size limit) and in the step messages, the
bench of the 16 statements (recorded lessons and simulated play: no paid call); the voice
normalized at VOIX_SONIE_LUFS by ffmpeg loudnorm (tests skipped without ffmpeg), as it enters
the cache, and the cache renormalized by `app.voice.cli normaliser`."""

import asyncio
import json
import math
import struct
import subprocess

import pytest

from app.generation import banc_pedagogie as banc
from app.generation.questions import (
    FIL_QUESTION_GENRE,
    FIL_QUESTIONS_PLAN,
    FIRST_GENRE,
    METHOD_AGAIN,
    METHOD_NOTE,
    first_question_note,
)
from app.providers.audio import silent_wav, wav_duration, wav_from_pcm
from app.providers.tts import TTSResult
from app.providers.voices import get_voices
from app.scenario import prompt
from app.scenario.models import Step
from app.voice import cli as voice_cli
from app.voice import loudness
from app.voice.lesson import VoiceCache

ffmpeg = pytest.mark.skipif(not loudness.available(), reason="ffmpeg not installed")

# --- 1. pedagogy in the prompts -----------------------------------------------------------


def test_base_prompt_carries_the_five_rules_under_its_limit():
    text = prompt.PROMPT_FILE.read_text(encoding="utf-8")
    for rule in banc.RULE_SYSTEM:
        assert rule in text
    assert "On pourrait penser à" in text and "l'élève le fait" in text
    # exercises (chat, 11/12): the method first, the big steps ticked, checked by the student
    assert "Avant chaque pas, demande d'abord ce qu'on fait" in text
    assert "cochées (`tick`)" in text and "vérification finale est faite par l'élève" in text
    # Q3: the error is struck out and refuted (no longer circled), never invented
    assert "écrite, barrée, réfutée par une vraie raison" in text
    assert "seule l'erreur d'une solution se barre" in text
    assert prompt.prompt_sizes(text)["tokens_without_examples"] < 11950


def test_plan_prompt_asks_the_trap_of_each_question():
    plan = (prompt.REPO / "docs" / "PROMPT_PLAN.md").read_text(encoding="utf-8")
    assert "piège: l'erreur la plus tentante et pourquoi" in plan
    assert "Du concret d'abord" in plan


def _step(sid: str, genre: str | None) -> Step:
    question = {
        "ask": "Combien ?",
        "answer": {"type": "number", "value": 2},
        "hints": ["Regarde."],
        "solution": [{"say": "C'est 2."}],
    } | ({"genre": genre} if genre else {})
    return Step.model_validate(
        {"id": sid, "kind": "question", "beats": [{"say": "On cherche."}], "question": question}
    )


def test_first_question_is_a_prediction_but_not_in_the_mock_exam():
    assert first_question_note([]) == FIRST_GENRE
    assert first_question_note([], exercise=True) == METHOD_NOTE
    assert first_question_note([_step("s2", "qcm")], exercise=True) == METHOD_AGAIN
    assert first_question_note([], exam=True, exercise=True) == ""
    assert banc.RULE_METHOD in METHOD_NOTE and "(`tick`)" in METHOD_NOTE
    assert first_question_note([], exam=True) == ""
    assert first_question_note([_step("s2", "predire")]) == ""
    # Q3: in a notion, never before an example; in an exercise, on the step that resists
    assert "jamais avant un exemple" in FIL_QUESTIONS_PLAN and "après l'exemple" in FIRST_GENRE
    rule = FIL_QUESTION_GENRE.format(previous="", ways="")
    assert "erreur la" in rule and "barrée" in rule  # Q11: no single way to bring it
    assert "On pourrait penser à" not in rule


# --- 2. the bench -------------------------------------------------------------------------

GOOD = {
    "header": {"title": "La vitesse", "mode": "notion"},
    "steps": [
        {
            "id": "s1",
            "kind": "explain",
            "beats": [
                {"say": "Imagine que tu montes une rue en pente à vélo."},
                {"say": "Autrement dit, la vitesse dit combien de mètres en une seconde."},
            ],
        },
        {
            "id": "s2",
            "kind": "question",
            "beats": [{"say": "Regarde la courbe."}],
            "question": {
                "ask": "Ça monte plus vite ou moins vite ?",
                "genre": "predire",
                "answer": {"type": "choice", "index": 1},
                "choices": ["Plus vite", "Moins vite"],
                "hints": ["La pente."],
                "solution": [
                    {
                        "say": "On pourrait penser à plus vite, parce que l'eau monte.",
                        "do": [
                            {"do": "draw", "el": {"type": "text", "id": "f", "text": "Plus vite"}},
                            {"do": "circle", "id": "f", "color": "#C0392B"},
                        ],
                    }
                ],
            },
        },
        {
            "id": "s3",
            "kind": "question",
            "beats": [{"say": "À toi."}],
            "question": {
                "ask": "Calcule v.",
                "genre": "calcul",
                "answer": {"type": "number", "value": 2},
                "hints": ["d / t"],
                "solution": [{"say": "v = 2."}],
            },
        },
    ],
}


def test_marks_find_the_six_signs_of_a_good_lesson():
    found = banc.marks(GOOD)
    assert found == dict.fromkeys(banc.MARKS, True) | {"methode": None}  # a notion
    bare = {"steps": [{"id": "s1", "kind": "explain", "beats": [{"say": "La dérivée."}]}]}
    assert not any(banc.marks(bare).values())
    row = banc.Row(1, found)
    assert row.complete and "piège ✓" in banc.line(row) and "méthode d'abord –" in banc.line(row)


def _ask(ask: str) -> dict:
    return {
        "id": "s",
        "kind": "question",
        "beats": [{"say": "On regarde."}],
        "question": {
            "ask": ask,
            "answer": {"type": "number", "value": 5},
            "hints": ["a"],
            "solution": [{"say": "5."}],
        },
    }


def test_an_exercise_asks_the_method_before_each_step():
    asked = {
        "header": {"mode": "exercise"},
        "steps": [
            _ask("Pour enlever le −7, quelle opération fais-tu des deux côtés ?"),
            _ask("Calcule 3x."),
            _ask("Et maintenant, que fais-tu pour trouver x ?"),
            _ask("Vérifie : que vaut 3 × 5 + 5 ?"),
        ],
    }
    assert banc.marks(asked)["methode"] is True
    told = {"header": {"mode": "exercise"}, "steps": [_ask("Calcule x."), _ask("Que fais-tu ?")]}
    assert banc.marks(told)["methode"] is False  # the answer asked first
    skipped = {
        "header": {"mode": "exercise"},
        "steps": [_ask("Quelle opération fais-tu ?"), _ask("Calcule 3x."), _ask("Calcule x.")],
    }
    assert banc.marks(skipped)["methode"] is False  # a step without its method question
    rows = [banc.Row(1, banc.marks(asked)), banc.Row(2, banc.marks(GOOD))]
    assert "méthode d'abord 1/1" in banc.summary(rows, "x")


def test_marks_a_prediction_said_in_the_expose_mode_and_skip_mini_steps():
    said = {
        "steps": [
            {"id": "q1", "kind": "explain", "beats": [{"say": "Imagine une bille."}]},
            {"id": "s1", "kind": "explain", "beats": [{"say": "Bonjour."}]},
            {"id": "s2", "kind": "explain", "beats": [{"say": "À ton avis, elle accélère ?"}]},
        ]
    }
    found = banc.marks(said)
    assert found["prediction"] and not found["situation"]


def test_recorded_lessons_of_before_are_measured_without_any_call():
    rows = banc.recorded()
    assert [r.num for r in rows] == list(banc.NUMS)
    assert all(r.status == "valide" for r in rows)
    text = banc.summary(rows, "Avant")
    assert "les trois essentiels" in text and "/16" in text
    report = banc.report(rows, rows)
    assert report.count("| 01 |") == 2


def test_bench_plays_lessons_with_the_simulated_model_and_sees_the_rules_sent(tmp_path):
    from app.providers.llm import get_llm

    out: list[str] = []
    rows = asyncio.run(
        banc.play(
            (1, 13),
            lambda spec: get_llm(provider="simule"),
            real=False,
            out=tmp_path,
            say=out.append,
        )
    )
    assert [r.num for r in rows] == [1, 13] and all(r.status == "valide" for r in rows)
    for row in rows:
        assert row.rules and all(row.rules.values()), row.rules
        assert row.cost_usd == 0.0
    assert "méthode" in rows[0].rules and "1re question" in rows[1].rules  # exercise, notion
    assert json.loads((tmp_path / "01.json").read_text(encoding="utf-8"))["steps"]
    assert len(out) == 2 and "consignes 3/3" in out[0]


def test_bench_real_run_announces_its_cost_and_stops_at_the_budget(monkeypatch, capsys):
    played = {}

    async def fake_play(nums, llm_for, *, real, budget_usd, out):
        played.update(nums=nums, real=real, budget=budget_usd, out=out)
        return [banc.Row(n, {}) for n in nums]

    monkeypatch.setattr(banc, "play", fake_play)
    monkeypatch.setattr(banc, "OUT_DIR", None)
    assert banc.main(["--reel", "--enonces", "9,13", "--budget", "0.2"]) == 0
    shown = capsys.readouterr().out
    assert "Coût estimé : ≈ 0.04 $ par leçon, 2 leçons ≈ 0.08 $ (plafond 0.20 $)" in shown
    assert played == {"nums": (9, 13), "real": True, "budget": 0.2, "out": None}


def test_bench_files_only_makes_no_call(monkeypatch, capsys):
    monkeypatch.setattr(banc, "play", None)  # never reached
    assert banc.main(["--fichiers", "--enonces", "1"]) == 0
    assert "avant 01 valide" in capsys.readouterr().out


# --- 3. the loudness of the voice ---------------------------------------------------------


def _voice_like(amp: float, secs: float = 2.5, rate: int = 24000) -> bytes:
    """A vowel-like tone with a syllable rhythm (crest factor of a voice)."""
    samples = []
    for i in range(int(secs * rate)):
        t = i / rate
        env = max(0.0, math.sin(2 * math.pi * 2.5 * t)) ** 0.5
        s = 0.6 * math.sin(2 * math.pi * 180 * t) + 0.3 * math.sin(2 * math.pi * 720 * t)
        samples.append(int(max(-1.0, min(1.0, amp * env * s)) * 32767))
    return wav_from_pcm(struct.pack(f"<{len(samples)}h", *samples), rate)


def _mp3(wav: bytes) -> bytes:
    done = subprocess.run(
        ["ffmpeg", "-v", "quiet", "-i", "pipe:0", "-f", "mp3", "pipe:1"],
        input=wav,
        capture_output=True,
        check=True,
    )
    return done.stdout


@ffmpeg
@pytest.mark.parametrize("amp", [0.01, 1.0], ids=["trop-faible", "trop-fort"])
@pytest.mark.parametrize("kind", ["audio/wav", "audio/mpeg"])
def test_a_quiet_and_a_loud_sentence_come_out_at_minus_16_lufs(amp, kind):
    audio = _voice_like(amp)
    if kind == "audio/mpeg":
        audio = _mp3(audio)
    before = asyncio.run(loudness.loudness(audio))
    assert before is not None and abs(before + 16) > 3  # far from the target
    out = asyncio.run(loudness.normalize(audio, kind))
    found = asyncio.run(loudness.measure(out))
    assert abs(float(found["input_i"]) + 16) <= 1
    assert float(found["input_tp"]) <= -1.5 + 0.5
    assert found["rate"] == "24000"
    if kind == "audio/wav":
        assert abs(wav_duration(out) - wav_duration(audio)) < 0.01  # timings unchanged
        assert out[:4] == b"RIFF" and struct.unpack("<I", out[4:8])[0] == len(out) - 8


def test_silent_or_unknown_audio_is_kept_and_never_sent_to_ffmpeg(monkeypatch):
    async def never(*a, **k):
        raise AssertionError("ffmpeg called")

    monkeypatch.setattr(loudness, "_ffmpeg", never)
    silent = silent_wav(1.0)
    assert asyncio.run(loudness.normalize(silent, "audio/wav")) is silent
    assert asyncio.run(loudness.normalize(b"", "audio/wav")) == b""


def test_without_ffmpeg_the_voice_is_kept_as_said(monkeypatch, caplog):
    monkeypatch.setattr(loudness, "available", lambda: False)
    monkeypatch.setattr(loudness, "_warned", False)
    audio = _voice_like(0.5, secs=0.5)
    assert asyncio.run(loudness.normalize(audio, "audio/wav")) is audio
    assert "ffmpeg not found" in caplog.text


def _said(audio: bytes) -> TTSResult:
    return TTSResult(audio=audio, mime_type="audio/wav", duration_s=2.5, words=[])


@ffmpeg
def test_every_sentence_entering_the_cache_is_normalized(tmp_path):
    spec = next(iter(get_voices().values()))
    cache = VoiceCache(tmp_path, lufs=-16.0)
    quiet = _voice_like(0.01)
    said = asyncio.run(cache.put(spec, "Bonjour", "a" * 32, _said(quiet)))
    stored = (tmp_path / f"{said.hash}.wav").read_bytes()
    assert abs(asyncio.run(loudness.loudness(stored)) + 16) <= 1
    meta = json.loads((tmp_path / f"{said.hash}.json").read_text(encoding="utf-8"))
    assert meta["sonie"] == -16.0 and cache.get(said.hash) is not None


def test_a_loudness_of_zero_keeps_the_voice_as_said(tmp_path, monkeypatch):
    async def never(*a, **k):
        raise AssertionError("normalized")

    monkeypatch.setattr("app.voice.lesson.normalize", never)
    spec = next(iter(get_voices().values()))
    cache = VoiceCache(tmp_path, lufs=0.0)
    quiet = _voice_like(0.01, secs=0.5)
    said = asyncio.run(cache.put(spec, "Bonjour", "b" * 32, _said(quiet)))
    assert (tmp_path / f"{said.hash}.wav").read_bytes() == quiet
    assert "sonie" not in json.loads((tmp_path / f"{said.hash}.json").read_text("utf-8"))


def test_the_setting_is_read_once_from_the_environment(monkeypatch, tmp_path):
    from app.config import get_settings

    monkeypatch.setenv("VOIX_SONIE_LUFS", "-14")
    get_settings.cache_clear()
    try:
        assert VoiceCache(tmp_path).target_lufs() == -14.0
    finally:
        get_settings.cache_clear()
    assert VoiceCache(tmp_path, lufs=0).target_lufs() is None


@ffmpeg
def test_cli_normaliser_renormalizes_the_cache_without_any_provider(tmp_path, capsys):
    loud, quiet = _voice_like(1.0), _mp3(_voice_like(0.01))
    for name, audio, ext in (("c" * 32, loud, "wav"), ("d" * 32, quiet, "mp3")):
        (tmp_path / f"{name}.{ext}").write_bytes(audio)
        meta = {"ext": ext, "duration_s": 2.5, "words": [], "voice": "x"}
        (tmp_path / f"{name}.json").write_text(json.dumps(meta), "utf-8")
    (tmp_path / "e.json").write_text("not json", "utf-8")
    assert voice_cli.main(["normaliser", "--dossier", str(tmp_path), "--sonie", "-16"]) == 1
    assert "Normalisées : 2, inchangées : 0, illisibles : 1" in capsys.readouterr().out
    for name, ext in (("c" * 32, "wav"), ("d" * 32, "mp3")):
        level = asyncio.run(loudness.loudness((tmp_path / f"{name}.{ext}").read_bytes()))
        assert abs(level + 16) <= 1
    (tmp_path / "e.json").unlink()
    assert voice_cli.main(["normaliser", "--dossier", str(tmp_path), "--sonie", "-16"]) == 0
    assert "Normalisées : 0, inchangées : 2" in capsys.readouterr().out  # done once


def test_cli_normaliser_says_what_is_missing(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(loudness, "available", lambda: False)
    assert voice_cli.main(["normaliser", "--dossier", str(tmp_path), "--sonie", "-16"]) == 2
    assert "ffmpeg introuvable" in capsys.readouterr().out
    assert voice_cli.main(["normaliser", "--dossier", str(tmp_path), "--sonie", "0"]) == 0
