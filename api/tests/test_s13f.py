"""S13f: Gribou's second series of voices (other providers), its cost per lesson."""

import argparse
import json
from dataclasses import replace
from pathlib import Path

import pytest

from app.providers.google_tts import GoogleTTS
from app.providers.tts import TTSRequest
from app.providers.voices import GRIBOU_CHARS_PER_LESSON, get_voices, lesson_cost, price_text
from app.voice.lesson import fingerprint


def test_gribou2_candidates_come_from_other_providers_without_elevenlabs() -> None:
    found = {n: v for n, v in get_voices().items() if n.startswith("gribou2-")}
    assert 6 <= len(found) <= 10
    assert {v.provider for v in found.values()} >= {"gemini", "google", "speechify"}
    assert not any("eleven" in n or v.provider == "elevenlabs" for n, v in found.items())
    for v in found.values():
        if v.provider == "gemini":
            assert "enfant" in v.style  # the style is asked in the request


def test_price_and_cost_per_lesson() -> None:
    voices = get_voices()
    speechify = voices["gribou2-speechify-lea"]
    assert price_text(speechify) == "15 $ / million de caractères"
    assert abs(lesson_cost(speechify) - GRIBOU_CHARS_PER_LESSON * 15 / 1e6) < 1e-9
    gemini = voices["gribou2-gemini-leda"]
    assert "par million de tokens" in price_text(gemini)
    assert 0.003 < lesson_cost(gemini) < 0.02


def test_google_pitch_in_semitones_but_not_for_chirp() -> None:
    raised = GoogleTTS.body(TTSRequest("Salut", voice="fr-FR-Neural2-F", pitch="+4st"))
    assert raised["audioConfig"]["pitch"] == 4.0
    capped = GoogleTTS.body(TTSRequest("Salut", voice="fr-FR-Neural2-F", pitch="+40st"))
    assert capped["audioConfig"]["pitch"] == 20.0
    chirp = GoogleTTS.body(TTSRequest("Salut", voice="fr-FR-Chirp3-HD-Leda", pitch="+4st"))
    assert "pitch" not in chirp["audioConfig"]
    assert "pitch" not in GoogleTTS.body(TTSRequest("Salut", pitch="+25%"))["audioConfig"]


def test_style_changes_the_cache_key_only_when_given() -> None:
    voices = get_voices()
    leda, puck = voices["gribou2-gemini-leda"], voices["gribou2-gemini-puck"]
    plain = voices["gribou2-speechify-lea"]

    assert fingerprint(leda, "Salut") != fingerprint(replace(leda, style="autre"), "Salut")
    assert fingerprint(leda, "Salut") != fingerprint(puck, "Salut")
    # no style: the key of S12b (older cache entries still found)
    assert fingerprint(plain, "x") == fingerprint(replace(plain, style=""), "x")


def test_gribou2_samples_with_their_cost(tmp_path: Path) -> None:
    from app.voice.cli import run

    args = argparse.Namespace(
        voix_command="gribou",
        voix="candidates",
        serie="gribou2",
        budget=0.05,
        sortie=tmp_path,
        simule=True,
    )
    assert run(args) == 0
    key = json.loads((tmp_path / "cle.json").read_text("utf-8"))["echantillons"]
    assert {e["serie"] for e in key.values()} == {"gribou2"}
    assert all(e["prix"] and e["cout_lecon_usd"] > 0 for e in key.values())
    listing = (tmp_path / "echantillons.json").read_text("utf-8")
    assert "gribou2-" not in listing and "prix" not in listing  # blind until « Révéler »
    costs = (tmp_path / "couts.md").read_text("utf-8")
    assert "## Coût par leçon de Gribou" in costs and "gribou2-gemini-leda" in costs
    bad = argparse.Namespace(**{**vars(args), "serie": "gribou3"})
    assert run(bad) == 2


def test_loop_extent_is_the_players() -> None:
    """Same numbers as board/marks.ts loopExtent (printed by Vitest on 03/12/2026)."""
    from app.scenario.layout import Rect
    from app.scenario.marks import loop_extent, loop_start

    web = {
        (40, 40): [(74.071, 174.071, 91.859, 91.859), (78.679, 178.679, 82.641, 82.641)],
        (620, 90): [(-45.709, 160.759, 911.418, 168.482), (62.096, 159.035, 695.809, 171.93)],
    }
    for (w, h), want in web.items():
        for level, ext in enumerate(want):
            e = loop_extent(Rect(100, 200, w, h), level)
            assert [round(v, 3) for v in (e.x, e.y, e.w, e.h)] == list(ext)
    assert loop_start(Rect(0, 0, 40, 40)) == 0 and loop_start(Rect(0, 0, 620, 90)) == 1


def test_s13g_two_circled_formulas_keep_round_loops() -> None:
    """S13g: a circled block under a circled block comes down just enough for both loops to
    keep their roundest shape without touching; an uncircled block does not move."""
    from app.scenario.layout import BLOCK_GAP
    from app.scenario.marks import loop_extent

    from .test_cahier import lesson, placed

    def math(el_id: str, tex: str) -> dict:
        return {"do": "draw", "el": {"type": "math", "id": el_id, "tex": tex}}

    f1 = math("f1", r"h = \frac{1}{2} g t^2 \text{ donc } t = \sqrt{\frac{2h}{g}}")
    f2 = math("f2", r"t = \sqrt{\frac{2 \times 20}{9{,}8}} \approx 2{,}0\ \text{s}")
    circled = placed(
        lesson([f1], [{"do": "circle", "id": "f1"}], [f2], [{"do": "circle", "id": "f2"}])
    )
    a, b = circled.boxes["f1"], circled.boxes["f2"]
    assert loop_extent(a).bottom <= loop_extent(b).y <= loop_extent(a).bottom + 1.5
    assert b.y > a.bottom + BLOCK_GAP
    plain = placed(lesson([f1], [{"do": "circle", "id": "f1"}], [f2]))
    assert plain.boxes["f2"].y == pytest.approx(plain.boxes["f1"].bottom + BLOCK_GAP)
