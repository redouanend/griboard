"""R36 (reste de R35 : points 5 à 8, décision du 13/12 20 h 30)."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests.test_judge import client, start  # noqa: F401 - fixture

# --- point 3: « J'écoute » during the lesson ----------------------------------------------


def test_mode_change_on_a_step_played_again_never_fails(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2", "s3"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    # « recommence »: s1 shown again while s3 is the last step written; « J'écoute » there
    got = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1", "mode": "expose"})
    assert got.status_code == 200, got.text
    out = got.json()
    assert out["type"] in ("step", "end"), out
    # the answer goes after the last step written (the browser never drops s2 and s3)
    assert out.get("apres") == "s3", out


def test_without_mode_an_older_step_is_still_refused(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    got = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    assert got.status_code != 200


# --- point 5: any answer that explains draws (DECISIONS 13/12 20 h 30) ---------------------


def test_an_explanation_outside_a_question_draws_too() -> None:
    from app.generation import actes
    from app.generation.parole import Context

    # no question awaits (the exposé goes on): « c'est quoi une limite ? » draws all the same
    ctx = Context(heard="c'est quoi une limite exactement ?", step_title="La limite du taux")
    fixed, repairs = actes.repair(actes.Actes(), ctx, actes.hints_of(ctx))
    assert fixed.writes is not None and fixed.writes.type == "schema"
    assert "limite" in fixed.writes.quoi and actes.REPAIR_DRAW in repairs
    # nothing that explains: nothing drawn
    ctx = Context(heard="je garde ça en tête alors ?", step_title="La limite du taux")
    fixed, repairs = actes.repair(actes.Actes(), ctx, actes.hints_of(ctx))
    assert fixed.writes is None and actes.REPAIR_DRAW not in repairs


# --- point 4: « Bonjour Redouane, je prépare ton tableau » on the loading screen -----------


@pytest.fixture
def voice_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Path):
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


def test_the_greeting_of_the_loading_screen_is_cached(voice_client, tmp_path: Path) -> None:
    got = voice_client.get("/voix/tuteurs/lea/bonjour?prenom=Redouane").json()
    assert [p["text"] for p in got["parts"]] == ["Bonjour Redouane,", "je prépare ton tableau."]
    assert all(p["url"] for p in got["parts"])
    files = sorted(p.name for p in tmp_path.iterdir())
    # another first name: the fixed part from the cache, only the name said
    other = voice_client.get("/voix/tuteurs/lea/bonjour?prenom=Léa").json()
    assert other["parts"][1]["url"] == got["parts"][1]["url"]
    again = voice_client.get("/voix/tuteurs/lea/bonjour?prenom=Redouane").json()
    assert again == got
    assert len(list(tmp_path.iterdir())) <= len(files) + 2
    # no first name, or one refused: « Bonjour, je prépare ton tableau. »
    bare = voice_client.get("/voix/tuteurs/defaut/bonjour?prenom=").json()
    assert [p["text"] for p in bare["parts"]] == ["Bonjour, je prépare ton tableau."]
    refused = voice_client.get("/voix/tuteurs/lea/bonjour?prenom=<b>x</b>").json()
    assert [p["text"] for p in refused["parts"]] == ["Bonjour, je prépare ton tableau."]
    assert voice_client.get("/voix/tuteurs/personne/bonjour").status_code == 404


# --- point 1: the points named in the voice are drawn ---------------------------------------


def _figure_step(say: str, labels: list[str], sid: str = "s2") -> dict:
    items = [{"type": "point", "id": f"p{i}", "x": 10 * i, "y": 10} for i in range(len(labels))]
    items += [
        {"type": "text", "id": f"l{i}", "text": lab, "at": [10 * i, 0]}
        for i, lab in enumerate(labels)
    ]
    fig = {"type": "figure", "id": "f1", "w": 200, "h": 120, "items": items}
    return {"id": sid, "beats": [{"say": say, "do": [{"do": "draw", "el": fig}]}]}


def test_the_names_said_are_read() -> None:
    from app.generation.nommes import named

    assert named("On place les points A et B, puis le point C'.") == ["A", "B", "C'"]
    assert named("Le vecteur AB va de A vers B.") == ["A", "B"]
    assert named("Trace la droite (d) et le segment [MN].") == ["M", "N", "(d)"]
    assert named("Au point Ou ? Il est à droite.") == []


def test_a_vector_drawn_without_its_points_is_refused_once() -> None:
    from app.generation.nommes import missing, named_error

    bare = _figure_step("Le vecteur AB relie les points A et B.", [])
    assert missing([], bare) == ["A", "B"]
    assert "A, B" in named_error([], bare)
    placed = _figure_step("Le vecteur AB relie les points A et B.", ["A", "$B(3 ; 1)$"])
    assert missing([], placed) == []
    # placed in an earlier step: known on the board
    later = _figure_step("Le point A ne bouge pas.", [], sid="s3")
    assert missing([placed], later) == []
    # no figure in the step: nothing asked
    plain = {"id": "s4", "beats": [{"say": "Les points A et B", "do": []}]}
    assert missing([], plain) == []
