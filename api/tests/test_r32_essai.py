"""R32 (trial of 12/12, 5 h 55): the API side of the session's bugs. FakeTTS: no paid call."""

import argparse
from pathlib import Path

import pytest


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


async def _relances(tmp_path: Path, tuteur: str) -> None:
    from app.voice.cli import relances
    from tests.test_s11d import CountingTTS, limited

    one = limited(CountingTTS())
    args = argparse.Namespace(tuteur=tuteur, budget=10.0, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: one) == 0


async def test_every_gribou_phrase_cached_by_relances_is_found_from_the_cache_only(
    client, tmp_path
):
    """Point 2: « Pas grave, on regarde ensemble ! » (`faux.2`) was cached as written by
    `voix relances` and looked up as said (`spoken_text`: no space before « ! »): never found."""
    from app.voice.gribou import get_gribou

    await _relances(tmp_path, "gribou")
    files = _files(tmp_path)
    keys = [k for k in get_gribou().keys() if not k.startswith("visite.")]
    assert "faux.2" in keys and "entree.5" in keys
    for key in keys:
        got = client.get(f"/voix/gribou/dire/{key}?cache=seul").json()
        assert got["url"], key
    assert _files(tmp_path) == files  # nothing said now


async def test_a_tutor_reaction_cached_by_relances_is_found_from_the_cache_only(client, tmp_path):
    await _relances(tmp_path, "lea")
    for key in ("bonne.0", "erreur.0", "erreur.1"):
        assert client.get(f"/voix/tuteurs/lea/dire/{key}?cache=seul").json()["url"], key


async def test_a_phrase_cached_as_written_before_r32_is_still_found(client, tmp_path):
    """The caches made before R32 (text as written) stay usable, never paid again."""
    from app.config import get_settings
    from app.providers.voices import get_voices
    from app.routes.generation import lesson_voice
    from app.voice.gribou import get_gribou

    settings = get_settings()
    gribou = get_gribou(settings)
    text = gribou.phrase("faux.2")
    assert text == "Pas grave, on regarde ensemble !"
    voice = lesson_voice(settings, gribou.voice, "", "", True)
    assert get_voices(settings)[gribou.voice] == voice.spec
    said = await voice.say(text)  # as `voix relances` said it before R32
    assert said is not None
    got = client.get("/voix/gribou/dire/faux.2?cache=seul").json()
    assert got["url"] == said.url
    # and `voix relances` does not say it again
    from app.voice.cli import relances
    from tests.test_s11d import CountingTTS, limited

    tts = CountingTTS()
    args = argparse.Namespace(tuteur="gribou", budget=10.0, sortie=tmp_path, simule=True)
    await relances(args, tts_for=lambda spec: limited(tts))
    assert tts.calls and not [t for t in tts.calls if "Pas grave" in t]


# --- point 7: /admin/tableau without migration 0021 -----------------------------------------

from tests.test_b0b_temps import env, google, run  # noqa: E402, F401 (the fixture)
from tests.test_b0h import client as admin_client  # noqa: E402, F401
from tests.test_b0h import paying  # noqa: E402, F401


def test_admin_board_says_the_migration_is_missing(admin_client) -> None:  # noqa: F811
    """The trial's 500: `start_delays` (migration 0021) missing on the PC. Now a 503 that says
    what to do."""
    from sqlalchemy import text

    google(admin_client)
    assert admin_client.get("/admin/tableau").status_code == 200

    async def drop(db):
        await db.execute(text("DROP TABLE start_delays"))
        await db.commit()

    run(admin_client, drop)
    res = admin_client.get("/admin/tableau")
    assert res.status_code == 503
    body = res.json()
    assert body["code"] == "migration"
    assert "start_delays" in body["detail"] and "alembic upgrade head" in body["detail"]


def test_missing_schema_reads_sqlite_and_postgres_errors() -> None:
    from app.routes.admin import missing_schema

    assert missing_schema(Exception("no such table: start_delays"))
    assert missing_schema(Exception('relation "start_delays" does not exist'))
    assert missing_schema(Exception("connection refused")) is None


# --- point 4: « retourne à l'étape une » ------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "step"),
    [
        ("Retourne à l'étape une", 1),
        ("Retourne à l'étape une.", 1),
        ("retourne à l'étape numéro une", 1),
        ("retourne à la une", 1),
        ("reviens à la première", 1),
        ("retourne à la première étape", 1),
        ("reviens à la deux", 2),
        ("on retourne à l'étape trois", 3),
    ],
)
def test_a_step_said_in_words_is_the_step(said: str, step: int) -> None:
    from app.generation.orders import match
    from app.generation.settle import step_asked

    assert match(said) == {"ordre": "etape", "etape": step}
    assert step_asked(said, 3, 5) == step


def test_la_une_is_not_taken_inside_a_longer_sentence() -> None:
    from app.generation.settle import step_asked

    assert step_asked("reviens à la une des journaux d'hier", 3, 5) is None


# --- R2 G3: Gribou's backup voice, a phrase being said ------------------------------------------


async def test_cache_only_finds_gribou_phrase_in_its_backup_voice(client, tmp_path) -> None:
    from app.config import get_settings
    from app.routes.generation import lesson_voice
    from app.voice.gribou import get_gribou

    settings = get_settings()
    gribou = get_gribou(settings)
    assert gribou.backup
    backup = lesson_voice(settings, gribou.backup, "", "", True)
    said = await backup.beat("x", gribou.phrase("juste.1"))  # said once by the backup voice
    assert said is not None
    assert client.get("/voix/gribou/dire/juste.1?cache=seul").json()["url"] == said["url"]


async def test_cache_only_waits_a_little_for_a_phrase_being_said(tmp_path) -> None:
    import asyncio

    from app.config import get_settings
    from app.routes import generation
    from app.routes.generation import lesson_voice
    from app.voice.lesson import fingerprint
    from app.voice.speech import spoken_text

    settings = get_settings()
    generation._CACHES.clear()
    voice = lesson_voice(settings, None, "", "", True)
    voice.cache.folder = tmp_path
    text = "Bravo, tu y es."
    digest = fingerprint(voice.spec, spoken_text(text))
    future = asyncio.get_running_loop().create_future()
    voice.cache.inflight[digest] = future
    late = asyncio.create_task(voice.cached_beat(text))
    await asyncio.sleep(0.05)
    said = await voice.say("Autre phrase.")  # a real Said to hand over
    future.set_result(said)
    got = await late
    assert got is not None and got["url"] == said.url
    voice.cache.inflight.pop(digest, None)
    generation._CACHES.clear()


# --- point 9: the old paid routes closed in production -----------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "/generation/lecon",
        "/generation/fil/x/suite",
        "/generation/fil/x/intervention",
        "/generation/fil/x/main",
    ],  # fmt: skip
)
def test_old_paid_routes_are_404_in_production(client, monkeypatch, path: str) -> None:
    from app.config import get_settings

    monkeypatch.setenv("ENV", "production")
    get_settings.cache_clear()
    assert client.post(path, json={}).status_code == 404
    monkeypatch.setenv("ENV", "")
    get_settings.cache_clear()
    assert client.post(path, json={}).status_code != 404 or path != "/generation/lecon"


def test_the_routes_of_the_lesson_stay_open_in_production(client, monkeypatch) -> None:
    from app.config import get_settings

    monkeypatch.setenv("ENV", "production")
    get_settings.cache_clear()
    for path in ("/generation/fil/x/suite/flux", "/generation/fil/x/intervention/flux",
                 "/generation/fil/x/question", "/generation/fil/x/reponse"):  # fmt: skip
        assert (
            client.post(path, json={}).status_code != 404
            or "Session" in client.post(path, json={}).text
        ), path
