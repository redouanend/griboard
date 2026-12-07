"""S11f: lesson length and pace (voice speed, counts given to the model, slips of labels)."""

import json

import pytest
from pathlib import Path

from app.generation.fil import FilSession
from app.generation.fil_compare import FilFigures, render
from app.generation.loop import LessonRequest
from app.generation.prompts import fil_next_message, system_prompt
from app.providers.voices import DEFAULT_WORDS_PER_S, get_voices, parse
from app.scenario import pace
from app.scenario.clock import MUTE_MAX_S, WRITE_CPS, write_floor
from app.scenario.models import Scenario
from app.scenario.slips import fix_slips
from app.voice.tutors import next_text

EXAMPLES = Path(__file__).resolve().parents[1] / "app" / "scenario" / "exemples"


def _example(name: str) -> Scenario:
    return Scenario.model_validate(json.loads((EXAMPLES / f"{name}.json").read_text("utf-8")))


# --- 1. the speed of the voice ----------------------------------------------------------------


def test_the_registry_gives_the_measured_speed() -> None:
    voices = get_voices()
    # S13u: measured at the normal rate (3.5), said at « +15% »: the new 1×
    assert voices["speechify-romain"].words_per_s == pytest.approx(3.5 * 1.15)
    assert voices["gemini-lite-zephyr"].words_per_s < 3
    # a voice not measured takes the default of the file, else the code's
    raw = {"fournisseur": "fake", "modele": "m", "voix": "v"}
    assert parse({"voix": {"x": raw}})["x"].words_per_s == DEFAULT_WORDS_PER_S
    assert parse({"mots_par_s_defaut": 3.1, "voix": {"x": raw}})["x"].words_per_s == 3.1


def test_a_lesson_said_is_estimated_at_the_speed_of_its_voice() -> None:
    sc = _example("reservoir")
    slow = pace.lesson_min(sc.header, sc.steps)  # 2.7 words a second without voice
    fast = pace.lesson_min(sc.header, sc.steps, 3.5, programme=True)
    assert fast < slow
    # words, pauses, passages through the plan (S11g2: « Au programme » written by the player)
    assert not pace.has_programme(sc.steps)
    beats = sum(len(pace.said_beats(s)) for s in sc.steps)
    floor = (
        pace.lesson_words(sc.header, sc.steps) / 3.5
        + beats * pace.PAUSE_BEAT_S
        + len(sc.steps) * pace.PAUSE_STEP_S
        + (len(sc.steps) - 1) * pace.TRANSITION_S
    )
    assert fast * 60 >= floor - 0.01


def test_writing_lengthens_a_beat_with_a_short_line() -> None:
    sc = _example("reservoir")
    beat = next(b for s in sc.steps for b in s.beats if write_floor(list(b.do)) > 0)
    floor = write_floor(list(beat.do))
    texts = [a for a in beat.do if getattr(a, "do", "") == "draw" and a.el.type == "text"]
    assert all(len(a.el.text) / WRITE_CPS <= floor for a in texts if not a.fade)
    short = beat.model_copy(update={"say": "Oui."})
    # S13n: longer than its voice, but never more than MUTE_MAX_S of silent writing
    voice = pace.beat_s(short, 3.5) - pace.PAUSE_BEAT_S
    assert voice >= min(floor, MUTE_MAX_S) - 0.01
    assert voice <= floor


# --- 2. counts for the model -------------------------------------------------------------------


def test_words_aimed_by_length_follow_the_speed() -> None:
    assert pace.WORDS_LENGTH["court"] == (240, 490)  # S13h: TRANSITION_S 4.2 s
    assert pace.WORDS_LENGTH["moyen"] == (490, 650)
    assert pace.WORDS_LENGTH["long"] == (650, 970)
    # the steps of each length can hold their words (4 to 6 beats of about 20 words)
    for length, (lo, hi) in pace.WORDS_LENGTH.items():
        smin, smax = pace.STEPS_LENGTH[length]
        assert 50 <= lo / smin <= 130 and 50 <= hi / smax <= 130


def test_the_prompt_gives_the_words_of_each_length() -> None:
    text = system_prompt()
    assert "250 à 490 mots" in text and "490 à 660 mots" in text and "660 à 980 mots" in text
    assert "4 à 6 temps par étape" in text


def test_the_prompt_examples_reach_their_words() -> None:
    for name in ("reservoir", "probas-cahier"):
        sc = _example(name)
        lo, hi = pace.target_words(sc.header)
        assert lo <= pace.lesson_words(sc.header, sc.steps) <= hi, name


def _session(length: str = "court") -> FilSession:
    sc = _example("probas-cahier")
    session = FilSession(LessonRequest("Un énoncé."), "interactif")
    session.header = sc.header.model_copy(update={"length": length})
    session.steps = list(sc.steps[:2])
    return session


def test_each_step_call_gives_its_share_of_words() -> None:
    session = _session()
    said = sum(pace.step_words(s) for s in session.steps)
    text = fil_next_message(session, "s2", "s3")
    share = pace.step_words_aimed(session.header, session.steps, "s3")
    assert f"cette étape ≈ {share} mots dits" in text
    assert f"Déjà dit : {said} mots en 2 étapes, pour 240 à 490 mots visés" in text
    # what is left of the middle of the target, shared by the steps left (s3, s4, s5)
    assert share == int(round(max(50, (365 - said) / 3) / 5) * 5)


def test_comparer_shows_words_said_and_aimed() -> None:
    f = FilFigures(
        num=1, file="", status="valide", reason="", steps=5, minis=0, discarded=0, calls=5,
        repairs=0, escalations=0, cost_usd=0.01, first_step_s=3.0, words_said=300,
        words_aimed="260-510",
    )  # fmt: skip
    table = render([("haiku", f)])
    assert "| mots dits | mots visés |" in table and "| 300 | 260-510 |" in table


# --- 4. labels with near / side / gap ------------------------------------------------------


def _step(el: dict) -> dict:
    return {"id": "s1", "beats": [{"say": "x", "do": [{"do": "draw", "el": el, "fade": True}]}]}


def test_near_side_gap_on_a_label_go_into_at() -> None:
    # the element of the measure (comparaison-voix-s11d, 02-cone): « schema:
    # steps[0].beats[0].do[7].el{lbl_l}.near: Extra inputs are not permitted »
    el = {"in": "scene", "type": "text", "id": "lbl_l", "text": "5 m", "size": "s",
          "near": "dim_l", "side": "right", "gap": 16}  # fmt: skip
    raw = _step(el)
    fixes = fix_slips(raw)
    assert fixes == [("s1", "lbl_l", "`near` / `side` / `gap` moved into `at`")]
    drawn = raw["beats"][0]["do"][0]["el"]
    assert drawn["at"] == {"near": "dim_l", "side": "right", "gap": 16} and "near" not in drawn


def test_stray_anchor_fields_are_removed_when_at_is_there() -> None:
    el = {"type": "text", "id": "t", "text": "a", "at": {"near": "b"}, "gap": 8}
    raw = _step(el)
    assert fix_slips(raw)[0][2] == "`gap` removed (not in `at`)"
    assert raw["beats"][0]["do"][0]["el"] == {
        "type": "text",
        "id": "t",
        "text": "a",
        "at": {"near": "b"},
    }
    # an engine keeps its own `gap`
    assert not fix_slips(_step({"type": "tree", "id": "arbre", "gap": 110}))


# --- 6. passage through the plan ----------------------------------------------------------------


def test_the_announce_names_the_next_step() -> None:
    assert next_text("Le volume et sa dérivée") == "Étape suivante : le volume et sa dérivée."
    assert next_text("") == ""
