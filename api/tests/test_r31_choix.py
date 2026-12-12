"""R31: the reaction to a clicked choice comes from the cache only (`?cache=seul`): never
synthesized at that moment (no wait); not cached, its text alone (url null), shown by the
browser. FakeTTS: no paid call."""

from pathlib import Path

import pytest

from app.voice.tutors import get_tutors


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


def _files(folder: Path) -> list[str]:
    return sorted(p.name for p in folder.iterdir())


def test_a_tutor_reaction_from_the_cache_only(client, tmp_path: Path) -> None:
    got = client.get("/voix/tuteurs/lea/dire/bonne.0?cache=seul").json()
    # not cached: its text, no sound, nothing synthesized
    assert got["text"] == "Bravo, c'est exactement ça." and got["url"] is None
    assert _files(tmp_path) == []
    said = client.get("/voix/tuteurs/lea/dire/bonne.0").json()  # said once (the warm-up)
    assert said["url"]
    files = _files(tmp_path)
    again = client.get("/voix/tuteurs/lea/dire/bonne.0?cache=seul").json()
    assert again["url"] == said["url"] and again["duration"] == said["duration"]
    assert _files(tmp_path) == files


def test_a_gribou_reaction_from_the_cache_only(client, tmp_path: Path) -> None:
    got = client.get("/voix/gribou/dire/juste.0?cache=seul").json()
    assert got["text"] == "Trop fort !" and got["url"] is None and _files(tmp_path) == []
    said = client.get("/voix/gribou/dire/juste.0").json()
    assert said["url"]
    assert client.get("/voix/gribou/dire/juste.0?cache=seul").json()["url"] == said["url"]
    assert client.get("/voix/gribou/dire/juste.99?cache=seul").status_code == 404


def test_every_tutor_has_three_reactions_by_verdict() -> None:
    for tutor in get_tutors().tutors.values():
        for situation in ("bonne", "presque", "erreur"):
            assert len(tutor.relances[situation]) >= 3, (tutor.id, situation)
