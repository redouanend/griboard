"""B2: the replay of a board shared by a public link. The link is random and works without an
account; « Arrêter le partage » kills it; the voice comes from the cache only (a beat not in
the cache plays without sound: no synthesis, no call); never the first name, never the
document; the questions only when the box is ticked. SQLite file per test, voice cache in a
temporary folder."""

import base64
import copy
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import replay as rp
from app.config import get_settings
from app.db import get_engine
from app.main import app
from app.providers.voices import get_voices
from app.voice.lesson import VoiceCache, fingerprint
from app.voice.speech import spoken_text
from tests import test_b0a_comptes as base
from tests.test_b0g import sign_by_link

csrf = base.csrf
EXAMPLE = Path(__file__).resolve().parents[1] / "app" / "scenario" / "exemples" / "cone-cahier.json"
JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64


@pytest.fixture
def voice_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("VOIX_CACHE_DIR", str(tmp_path / "voix"))
    monkeypatch.setenv("TTS_PROVIDER", "fake")


@pytest.fixture
def client(voice_dir, tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'replay.db'}")
    monkeypatch.setenv("DB_CREATE_ALL", "true")
    monkeypatch.setenv("EMAIL_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_OAUTH_PROVIDER", "fake")
    monkeypatch.setenv("PUBLIC_URL", base.PUBLIC)
    monkeypatch.setenv("COOKIE_SECURE", "true")
    base._clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        c.portal.call(get_engine().dispose)
    base._clear()


def lesson(name: str = "") -> dict:
    data = json.loads(EXAMPLE.read_text(encoding="utf-8"))
    out = {"header": data["header"], "steps": data["steps"]}
    if name:
        out["steps"][0]["beats"][0]["say"] = f"Bonjour {name}, on y va."
    return out


def cache_say(say: str, voice: str = "") -> str:
    """Puts a sentence in the voice cache as the lesson would have (no synthesis)."""
    settings = get_settings()
    spec = get_voices(settings)[voice or settings.voix_lecon]
    folder = Path(settings.voix_cache_dir)
    digest = fingerprint(spec, spoken_text(say))
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{digest}.mp3").write_bytes(b"ID3fake")
    words = [
        {"word": w, "start": i * 0.3, "end": i * 0.3 + 0.25}
        for i, w in enumerate(spoken_text(say).split())
    ]
    meta = {"ext": "mp3", "duration_s": 2.0, "words": words, "voice": spec.name}
    (folder / f"{digest}.json").write_text(json.dumps(meta), "utf-8")
    return digest


def board(c, board_id: str = "lecon1") -> None:
    saved = {
        "id": board_id,
        "title": "Réservoir conique",
        "mode": "exercise",
        "subject": "maths",
        "date": "2026-12-11T10:00:00.000Z",
        "state": "terminee",
        "query": "enonce=r%C3%A9servoir",
    }
    assert c.put(f"/tableaux/{board_id}", json=saved, headers=csrf(c)).status_code == 200


def signed(c, name: str = "Léa") -> None:
    sign_by_link(c, "replay@exemple.fr")
    assert c.post("/compte/prenom", json={"prenom": name}, headers=csrf(c)).status_code == 200
    board(c)


def share(c, board_id: str = "lecon1", **extra):
    body = {"lecon": lesson("Léa"), **extra}
    return c.post(f"/tableaux/{board_id}/replay", json=body, headers=csrf(c))


def test_link_public_random_and_revocable(client) -> None:
    assert share(client).status_code == 401  # signed in first
    signed(client)
    assert client.post("/tableaux/lecon1/replay", json={"lecon": lesson()}).status_code == 403
    assert share(client, "autre").status_code == 404  # not a board of « Mes tableaux »
    out = share(client).json()
    token = out["token"]
    assert len(token) >= 22 and out["lien"] == f"/replay/{token}"
    assert share(client).json()["token"] == token  # shared again: the same link
    assert client.get("/tableaux/replays").json()["replays"]["lecon1"]["token"] == token
    # another visitor, no account
    client.cookies.clear()
    seen = client.get(f"/replay/{token}")
    assert seen.status_code == 200
    assert seen.json()["scenario"]["header"]["title"].startswith("Réservoir conique")
    assert client.get("/replay/AAAAAAAAAAAAAAAAAAAAAA").status_code == 404
    assert client.get("/replay/../etc").status_code == 404
    # stopped: dead at once
    signed_again(client)
    stop = client.delete("/tableaux/lecon1/replay", headers=csrf(client))
    assert stop.json() == {"arrete": True}
    assert client.get(f"/replay/{token}").status_code == 404
    assert client.get("/tableaux/replays").json()["replays"] == {}
    assert share(client).json()["token"] != token  # shared again: a new link


def signed_again(c) -> None:
    c.get("/auth/moi")
    sign_by_link(c, "replay@exemple.fr")


def test_nothing_private_in_the_replay(client) -> None:
    signed(client)
    questions = [{"after": "s1", "text": "Pourquoi Léa met un cône ?"}]
    token = share(client, questions=questions).json()["token"]
    raw = client.get(f"/replay/{token}").text
    assert "Léa" not in raw and "Lea" not in raw  # the first name taken out of every text
    assert "replay@exemple.fr" not in raw and "enonce" not in raw  # no account, no request
    body = json.loads(raw)
    assert body["scenario"]["steps"][0]["beats"][0]["say"] == "Bonjour, on y va."
    assert "questions" not in body  # the box not ticked: the questions never kept
    assert set(body) <= {"titre", "apercu", "v", "scenario", "voices", "fil", "rhythm", "pauses"}
    # ticked: the questions come, without the first name, after their step
    token = share(client, questions=questions, inclure_questions=True).json()["token"]
    body = client.get(f"/replay/{token}").json()
    assert body["questions"] == [{"after": "s1", "text": "Pourquoi met un cône ?"}]
    # an export of the account lists the link; erased with the account
    assert client.get("/compte/export").json()["replays_partages"][0]["lien"] == f"/replay/{token}"
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    assert client.get(f"/replay/{token}").status_code == 404


def test_voice_from_the_cache_only(client, monkeypatch) -> None:
    signed(client)
    first = lesson()["steps"][0]["beats"]
    digest = cache_say(first[1]["say"])

    def never(*_a, **_k):
        raise AssertionError("no synthesis for a replay")

    from app.providers import tts

    monkeypatch.setattr(tts.LimitedTTS, "synthesize", never)
    token = share(client).json()["token"]
    voices = client.get(f"/replay/{token}").json()["voices"]
    beats = voices["s1"]["beats"]
    assert beats[0] is None  # « Bonjour Léa… » was never cached as such: silent
    assert beats[1]["url"] == f"/api/voix/lecon/{digest}.mp3" and beats[1]["duration"] == 2.0
    assert beats[1]["words"]
    assert all(b is None for b in beats[2:])
    assert "s2" not in voices  # a step without any sound in the cache is left out
    assert client.get(f"/api/voix/lecon/{digest}.mp3").status_code in (200, 404)
    assert client.get(f"/voix/lecon/{digest}.mp3").content == b"ID3fake"  # served from it


def test_preview_and_invalid_lessons(client) -> None:
    signed(client)
    token = share(client, apercu=base64.b64encode(JPEG).decode()).json()["token"]
    img = client.get(f"/replay/{token}/apercu.jpg")
    assert img.status_code == 200 and img.headers["content-type"] == "image/jpeg"
    assert client.get(f"/replay/{token}").json()["apercu"] == f"/api/replay/{token}/apercu.jpg"
    # not a JPEG: no preview kept, the link still made
    token2 = share(client, apercu=base64.b64encode(b"<svg/>").decode()).json()["token"]
    assert token2 == token
    bad = copy.deepcopy(lesson())
    bad["steps"] = []
    out = client.post("/tableaux/lecon1/replay", json={"lecon": bad}, headers=csrf(client))
    assert out.status_code == 422


def test_scrub_and_groups_unit() -> None:
    pattern = rp.name_pattern(["Élodie"])
    assert rp.scrub("Bravo elodie !", pattern) == "Bravo !"
    assert rp.scrub("Bravo, Élodie, tu as trouvé.", pattern) == "Bravo, tu as trouvé."
    assert rp.scrub({"a": ["Élodiette reste"]}, pattern) == {"a": ["Élodiette reste"]}
    assert rp.name_pattern(["", "A"]) is None
    assert rp.scrub("Bonjour", None) == "Bonjour"


def test_beats_said_in_groups_found_by_their_group(tmp_path) -> None:
    from app.voice.lesson import Said

    spec = (
        next(s for s in get_voices().values() if s.word_timings)
        if any(s.word_timings for s in get_voices().values())
        else None
    )
    if spec is None:
        pytest.skip("no voice with word timings in the registry")
    cache = VoiceCache(tmp_path)
    says = ["Le cône se remplit.", "L'eau monte vite."]
    joined = " ".join(spoken_text(s) for s in says)
    words = [
        {"word": w, "start": i * 0.4, "end": i * 0.4 + 0.3} for i, w in enumerate(joined.split())
    ]
    digest = fingerprint(spec, joined)
    (tmp_path / f"{digest}.mp3").write_bytes(b"x")
    (tmp_path / f"{digest}.json").write_text(
        json.dumps({"ext": "mp3", "duration_s": 3.5, "words": words}), "utf-8"
    )
    assert isinstance(cache.get(digest), Said)
    out = rp.cached_beats(says, [spec], cache)
    assert out[0] and out[1] and out[0]["url"] == out[1]["url"]
    assert out[1]["start"] > 0
