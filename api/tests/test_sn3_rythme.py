"""SN3: the pace of each tutor (config/tuteurs.toml, `rythme`), applied by the player only."""

import pytest

from app.voice.tutors import RHYTHM, get_tutors, parse


def _raw(rythme=None) -> dict:
    tutors = get_tutors()
    lea = tutors.tutors["lea"]
    raw = {
        "nom": "Léa",
        "voix": lea.voice,
        "caractere": "x",
        "presentation": "y",
        "relances": {s: list(v) for s, v in lea.relances.items()},
    }
    if rythme is not None:
        raw["rythme"] = rythme
    return {"defaut": "lea", "tuteur": {"lea": raw}}


def test_each_tutor_has_its_own_pace_within_the_bounds():
    tutors = get_tutors().tutors
    assert set(tutors) >= {"lea", "hugo", "ines", "samuel"}
    for t in tutors.values():
        assert set(t.rhythm) == set(RHYTHM)
        assert all(0.8 <= t.rhythm[k] <= 1.25 for k in ("pauses", "writing", "silences"))
        assert 0 <= t.rhythm["variation"] <= 0.3
        assert t.public()["rhythm"] == t.rhythm
    lea, hugo, ines, samuel = (tutors[k].rhythm for k in ("lea", "hugo", "ines", "samuel"))
    assert lea["pauses"] > samuel["pauses"] > hugo["pauses"]  # calm, measured, lively
    assert lea["writing"] < samuel["writing"] < hugo["writing"]
    assert ines["variation"] > 0 == samuel["variation"]
    assert samuel == RHYTHM


def test_a_tutor_without_rhythm_keeps_the_default_one():
    assert parse(_raw()).tutors["lea"].rhythm == RHYTHM
    assert parse(_raw({"pauses": 1.1})).tutors["lea"].rhythm == {**RHYTHM, "pauses": 1.1}


@pytest.mark.parametrize(
    "bad",
    [
        {"pauses": 2},
        {"ecriture": 0.5},
        {"variation": 1},
        {"vitesse": 1},
        {"pauses": "x"},
        {"silences": True},
    ],
)
def test_a_rhythm_out_of_bounds_is_refused_at_start(bad):
    with pytest.raises(ValueError):
        parse(_raw(bad))


def test_the_rhythm_never_reaches_the_prompt():
    for t in get_tutors().tutors.values():
        assert "rythme" not in t.tone() and "rhythm" not in t.tone()
