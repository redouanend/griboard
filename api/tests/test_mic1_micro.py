"""MIC1: the microphone on iPhone. An iPhone records AAC in MP4 (`audio/mp4`): accepted by
`/transcrire`, sent to Mistral as an `.m4a` file. The browser reports the microphone's stages
(`/micro/trace`): never audio nor words, a ceiling per lesson. Never a real call."""

import asyncio

import httpx2 as httpx

from app.providers.mistral_stt import MistralSTT
from app.providers.stt import STTRequest
from app.routes import flux
from tests.test_judge import client, start  # noqa: F401 (the fixture)


def test_transcribe_takes_the_iphone_recording(client) -> None:  # noqa: F811
    sid = start(client)
    files = {"audio": ("reponse.m4a", b"\x00\x00\x00\x18ftypM4A " + b"0" * 100, "audio/mp4")}
    out = client.post(f"/generation/fil/{sid}/transcrire", files=files)
    assert out.status_code == 200 and out.json()["text"] == "Transcription simulée."
    aac = {"audio": ("reponse.aac", b"0" * 50, "audio/aac")}
    assert client.post(f"/generation/fil/{sid}/transcrire", files=aac).status_code == 200


def test_mistral_gets_an_m4a_file_for_mp4() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["body"] = request.content
        return httpx.Response(200, json={"text": "Oui", "usage": {"prompt_audio_seconds": 2}})

    stt = MistralSTT("k", transport=httpx.MockTransport(handler))
    asyncio.run(stt.transcribe(STTRequest(b"audio", "audio/mp4;codecs=mp4a.40.2", "fr")))
    assert b'filename="reponse.m4a"' in seen["body"]
    asyncio.run(stt.transcribe(STTRequest(b"audio", "audio/webm", "fr")))
    assert b'filename="reponse.webm"' in seen["body"]


def test_micro_traces_kept_without_words(client) -> None:  # noqa: F811
    sid = start(client)
    url = f"/generation/fil/{sid}/micro/trace"
    ok = {"etape": "enregistre", "voie": "enregistrement", "format": "audio/mp4", "ios": True}
    assert client.post(url, json={**ok, "navigateur": "ios-chrome", "ms": 120}).status_code == 204
    assert client.post(url, json={"etape": "contexte", "contexte": "suspended"}).status_code == 204
    # an unknown stage, a sentence in a field: refused (never the student's words)
    assert client.post(url, json={"etape": "bonjour"}).status_code == 422
    assert client.post(url, json={"etape": "erreur", "erreur": "j'ai dit ça !"}).status_code == 422
    kept = client.get(f"/generation/fil/{sid}/cout").json()["micro"]
    assert kept[0] == {
        "etape": "enregistre",
        "voie": "enregistrement",
        "format": "audio/mp4",
        "ios": True,
        "navigateur": "ios-chrome",
        "ms": 120,
    }
    assert kept[1] == {"etape": "contexte", "contexte": "suspended"}


def test_micro_traces_have_a_ceiling(client, monkeypatch) -> None:  # noqa: F811
    monkeypatch.setattr(flux, "MICRO_TRACES_MAX", 3)
    sid = start(client)
    url = f"/generation/fil/{sid}/micro/trace"
    for _ in range(5):
        assert client.post(url, json={"etape": "voix"}).status_code == 204
    assert len(client.get(f"/generation/fil/{sid}/cout").json()["micro"]) == 3
