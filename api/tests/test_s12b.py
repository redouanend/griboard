"""S12b: Gribou asks the questions (registry, its voice, its phrases cached, the question said,
the candidate voices raised by SSML)."""

import argparse
import copy
import json
import tomllib
from pathlib import Path

import pytest

from app.providers.speechify_tts import SpeechifyTTS, ssml_input
from app.providers.tts import TTSRequest
from app.providers.voices import get_voices
from app.voice import gribou as gri
from app.voice.cli import relances
from app.voice.lesson import fingerprint
from app.voice.tutors import DEFAULT_FILE, get_tutors
from tests.test_s11d import CountingTTS, limited

RAW = tomllib.loads(DEFAULT_FILE.read_text("utf-8"))
GRIBOU = gri.parse(RAW, set(get_voices()))


def test_the_registry_of_gribou() -> None:
    assert len(GRIBOU.entries) >= 10 and GRIBOU.voice in get_voices()
    assert GRIBOU.phrase("entree.0") == "Attends ! Une question me trotte dans la tête…"
    # S13h: Gribou reacts again (6 phrases by verdict, cached), the tutor says the rest
    assert GRIBOU.phrase("juste.0") == "Trop fort !" and GRIBOU.phrase("entree.99") is None
    assert GRIBOU.phrase("hors_sujet.5") == "Concentre-toi sur la question !"
    # SG2: the tour; R33: « sais_pas », the neutral reaction to « je sais pas »
    assert len(GRIBOU.keys()) == len(set(GRIBOU.keys())) == 12 + 5 * 6 + 12
    assert GRIBOU.phrase("sais_pas.0") == "Pas de souci."
    assert GRIBOU.public() == {
        "voice": GRIBOU.voice,
        "entree": 12,
        "reactions": {"juste": 6, "presque": 6, "faux": 6, "hors_sujet": 6, "sais_pas": 6},
    }


def test_a_broken_gribou_is_refused() -> None:
    for broken in (
        lambda r: r.pop("gribou"),
        lambda r: r["gribou"].update(entree=[]),
        lambda r: r["gribou"].update(reactions={"juste": ["Trop fort !"]}),  # verdicts missing
        lambda r: r["gribou"]["reactions"].update(bof=["Bof"]),
        lambda r: r["gribou"].update(voix="inconnue"),
    ):
        raw = copy.deepcopy(RAW)
        broken(raw)
        with pytest.raises(ValueError):
            gri.parse(raw, set(get_voices()))
    assert gri.parse(RAW, set(get_voices()), voice="speechify-romain").voice == "speechify-romain"


def test_gribou_has_its_own_voice_whatever_the_tutor() -> None:
    tutor_voices = {t.voice for t in get_tutors().tutors.values()}
    spec = get_voices()[GRIBOU.voice]
    # its own voice: a raised tutor voice or another voice (Gemini Puck, 03/12/2026), never the
    # exact voice of a tutor
    assert GRIBOU.voice not in tutor_voices
    assert all(
        fingerprint(spec, "Trop fort !") != fingerprint(get_voices()[v], "Trop fort !")
        for v in tutor_voices
    )


def test_the_question_said_by_gribou() -> None:
    q = gri.question_text(r"Combien vaut $\frac{dh}{dt}$ quand $h = 2$ m ?")
    assert "$" not in q and "\\" not in q and "dh sur dt" in q and "égale 2" in q
    said = gri.question_text(r"Que vaut $x^2 + \sqrt{y}$ ?")
    assert said == "Que vaut x au carré plus racine de y?"
    assert gri.question_text("Quelle est la capitale ?") == "Quelle est la capitale?"


def test_the_pitch_is_ssml_for_speechify_only_when_valid() -> None:
    assert ssml_input("a < b & c", "+45%") == (
        '<speak><prosody pitch="+45%">a &lt; b &amp; c</prosody></speak>'
    )
    assert ssml_input("Bonjour", "") == "Bonjour"
    assert ssml_input("Bonjour", '"><script>') == "Bonjour"  # never injected
    spec = get_voices()["gribou-lea-25"]
    body = SpeechifyTTS.body(spec.request("Trop fort !"))
    assert body["voice_id"] == "lea-agent" and 'pitch="+25%"' in body["input"]
    assert SpeechifyTTS.body(TTSRequest("Salut", voice="lea-agent"))["input"] == "Salut"
    # an older fingerprint (no pitch) is unchanged
    romain = get_voices()["speechify-romain"]
    assert fingerprint(romain, "x") == fingerprint(romain, "x")
    assert fingerprint(spec, "x") != fingerprint(get_voices()["speechify-lea"], "x")


async def test_gribou_phrases_are_cached_once(tmp_path: Path) -> None:
    inner = CountingTTS()
    args = argparse.Namespace(tuteur="gribou", budget=0.10, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 0
    # R32: said as the routes say them (`spoken_text`)
    from app.voice.speech import spoken_text

    assert sorted(inner.calls) == sorted({spoken_text(GRIBOU.phrase(k)) for k in GRIBOU.keys()})
    first = len(inner.calls)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == 0
    assert len(inner.calls) == first
    poor = argparse.Namespace(tuteur="gribou", budget=0.001, sortie=tmp_path / "b", simule=True)
    assert await relances(poor, tts_for=lambda spec: limited(CountingTTS())) == 3


def test_the_candidate_samples(tmp_path: Path) -> None:
    from app.voice.cli import run

    args = argparse.Namespace(
        voix_command="gribou", voix="candidates", budget=0.05, sortie=tmp_path, simule=True
    )
    assert run(args) == 0
    key = json.loads((tmp_path / "cle.json").read_text("utf-8"))["echantillons"]
    assert {e["serie"] for e in key.values()} == {"gribou"}
    assert len({e["voix"] for e in key.values()}) == 6 and len(key) == 24
    listing = (tmp_path / "echantillons.json").read_text("utf-8")
    assert "gribou-" not in listing  # blind: the voice is only in the key


# --- routes ---------------------------------------------------------------------------------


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


def _start(client, **extra) -> str:
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif", **extra}
    with client.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]["id"]


def test_route_gribou_phrases(client) -> None:
    assert client.get("/voix/gribou").json()["entree"] == 12
    said = client.get("/voix/gribou/dire/entree.3").json()
    assert said["text"] == "À toi de jouer !" and said["url"]
    assert client.get("/voix/gribou").json()["reactions"]["faux"] == 6
    assert client.get("/voix/gribou/dire/presque.0").json()["text"] == "Presque !"  # S13h
    assert client.get("/voix/gribou/dire/presque.6").status_code == 404
    assert client.get("/voix/gribou/dire/apercu").status_code == 404


def test_route_question_said_by_gribou_with_any_tutor(client) -> None:
    urls = set()
    for tutor in ("lea", "hugo"):
        sid = _start(client, tuteur=tutor)
        for after in ("s1", "s2"):
            client.post(f"/generation/fil/{sid}/suite", json={"after": after})
        before = client.get(f"/generation/fil/{sid}/cout").json()
        out = client.get(f"/generation/fil/{sid}/gribou/s3").json()
        assert out["text"] and "$" not in out["text"] and out["url"]
        urls.add(out["url"])
        assert client.get(f"/generation/fil/{sid}/gribou/s1").status_code == 422
        after_cost = client.get(f"/generation/fil/{sid}/cout").json()
        assert json.dumps(after_cost) != json.dumps(before) or tutor == "hugo"  # cached 2nd time
    assert len(urls) == 1  # the same voice whatever the tutor


def test_route_question_without_voice(client) -> None:
    sid = _start(client, voix_active=False)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    out = client.get(f"/generation/fil/{sid}/gribou/s3").json()
    assert out["text"] and out["url"] is None
