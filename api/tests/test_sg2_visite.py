"""SG2: the guided tour by Gribou (its phrases: one file, one per step, cached, short)."""

import argparse
import copy
import tomllib
from pathlib import Path

import pytest

from app.providers.voices import get_voices
from app.voice import gribou as gri
from app.voice.cli import relances
from app.voice.tutors import DEFAULT_FILE
from tests.test_s11d import CountingTTS, limited
from tests.test_s12b import client  # noqa: F401 -- the fixture

RAW = tomllib.loads(DEFAULT_FILE.read_text("utf-8"))
GRIBOU = gri.parse(RAW, set(get_voices()))


def test_one_short_phrase_per_step() -> None:
    assert tuple(GRIBOU.tour) == gri.TOUR_STEPS
    for step, text in GRIBOU.tour.items():
        assert 0 < len(text.split()) <= 15, step
        assert GRIBOU.phrase(f"visite.{step}") == text
    assert GRIBOU.phrase("visite.inconnue") is None
    assert [k for k in GRIBOU.keys() if k.startswith("visite.")] == [
        f"visite.{s}" for s in gri.TOUR_STEPS
    ]


def test_a_broken_tour_is_refused() -> None:
    for broken in (
        lambda t: t.pop("focus"),  # a step without its phrase
        lambda t: t.update(bonus="Hop"),  # an unknown step
        lambda t: t.update(main=" ".join(["mot"] * 16)),  # too long
    ):
        raw = copy.deepcopy(RAW)
        broken(raw["gribou"]["visite"])
        with pytest.raises(ValueError):
            gri.parse(raw, set(get_voices()))
    raw = copy.deepcopy(RAW)
    raw["gribou"].pop("visite")
    assert gri.parse(raw, set(get_voices())).tour == {}  # no tour: none offered


async def test_tour_phrases_are_cached_once(tmp_path: Path) -> None:
    inner = CountingTTS()
    args = argparse.Namespace(tuteur="gribou", budget=0.10, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 0
    from app.voice.speech import spoken_text  # R32: as the routes say them

    assert {spoken_text(t) for t in GRIBOU.tour.values()} <= set(inner.calls)
    first = len(inner.calls)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 0
    assert len(inner.calls) == first


def test_route_tour(client) -> None:  # noqa: F811
    steps = client.get("/voix/gribou/visite").json()["etapes"]
    assert list(steps) == list(gri.TOUR_STEPS)
    said = client.get("/voix/gribou/dire/visite.focus").json()
    assert said["text"] == steps["focus"] and said["url"]
    assert client.get("/voix/gribou/dire/visite.rien").status_code == 404
