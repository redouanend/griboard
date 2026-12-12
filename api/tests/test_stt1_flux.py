"""STT1: recognition in a stream (Soniox, Voxtral Realtime) behind the STT module. Never a real
call: HTTP by a mock transport, WebSockets by a fake socket."""

import asyncio
import json
import math
import struct
import wave
from pathlib import Path

import httpx2 as httpx
import pytest

from app.config import Settings
from app.generation import banc_stt
from app.providers.errors import ProviderHTTPError
from app.providers.limits import CallLimiter
from app.providers.stt import LimitedSTT, build_stt
from app.providers.stt_flux import MistralFluxSTT, SonioxSTT
from tests.test_judge import client, start  # noqa: F401 (the fixture)


def run(coro):
    return asyncio.run(coro)


def limiter(retries: int = 2) -> CallLimiter:
    return CallLimiter(
        "stt",
        max_concurrency=2,
        timeout_s=10,
        max_retries=retries,
        backoff_base_s=0.001,
        backoff_max_s=0.002,
    )


# --- tokens: the browser gets a temporary token, never the key --------------------------------


def test_soniox_ticket_carries_a_temporary_key_only() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["auth"] = request.headers["authorization"]
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, json={"api_key": "snx_temp_abc", "expires_at": "x"})

    stt = SonioxSTT("cle-secrete", transport=httpx.MockTransport(handler))
    ticket = run(LimitedSTT(stt, limiter()).ticket())
    public = ticket.public()
    assert seen["url"] == "https://api.soniox.com/v1/auth/temporary-api-key"
    assert seen["auth"] == "Bearer cle-secrete"
    assert seen["body"]["usage_type"] == "transcribe_websocket"
    assert seen["body"]["expires_in_seconds"] == 60
    assert public["protocoles"] == ["soniox-api-key", "snx_temp_abc"]
    assert public["url"].startswith("wss://stt-rt.soniox.com/")
    assert (
        public["debut"]["audio_format"] == "pcm_s16le" and public["debut"]["sample_rate"] == 16000
    )
    assert (
        public["debut"]["language_hints"] == ["fr"] and public["debut"]["enable_endpoint_detection"]
    )
    assert "api_key" not in public["debut"]
    assert "cle-secrete" not in json.dumps(public)


def test_mistral_ticket_and_session() -> None:
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["body"] = json.loads(request.content)
        return httpx.Response(201, json={"client_secret": {"value": "rt_xyz"}})

    stt = MistralFluxSTT("cle-secrete", delay_ms=250, transport=httpx.MockTransport(handler))
    public = run(LimitedSTT(stt, limiter()).ticket()).public()
    assert seen["url"] == "https://api.mistral.ai/v1/client/sessions"
    assert seen["body"] == {"purpose": "realtime", "model": stt.model}
    assert public["protocoles"] == ["realtime", "rt_xyz"]
    assert public["url"] == (
        "wss://api.mistral.ai/v1/audio/transcriptions/realtime"
        "?model=voxtral-mini-transcribe-realtime-latest"
    )
    session = public["debut"]["session"]
    assert public["debut"]["type"] == "session.update" and session["language"] == "fr"
    assert session["target_streaming_delay_ms"] == 240  # a multiple of 80
    assert session["turn_detection"]["min_silence_ms"] == 500
    assert "cle-secrete" not in json.dumps(public)


def test_ticket_retried_on_429_through_the_module() -> None:
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(1)
        if len(calls) == 1:
            return httpx.Response(429, json={"error": "busy"})
        return httpx.Response(201, json={"api_key": "snx_temp_2"})

    stt = LimitedSTT(SonioxSTT("k", transport=httpx.MockTransport(handler)), limiter())
    assert run(stt.ticket()).protocols[1] == "snx_temp_2" and len(calls) == 2


def test_factories_and_check() -> None:
    from app.providers.check import unknown_providers

    for name in ("soniox", "mistral-flux"):
        settings = Settings(stt_provider=name, soniox_api_key="k", mistral_api_key="k")
        stt = build_stt(settings)
        assert stt.streams and stt.name == name and stt.price_per_min > 0
        assert not [m for m in unknown_providers(settings) if "STT" in m]
    assert not build_stt(Settings(stt_provider="fake")).streams
    with pytest.raises(Exception, match="SONIOX_API_KEY"):
        build_stt(Settings(stt_provider="soniox", soniox_api_key=""))


# --- the stream, server side (bench) ------------------------------------------------------------


def tone(seconds: float, loud: bool) -> list[int]:
    n = int(seconds * 16000)
    return [int(8000 * math.sin(i / 8)) if loud else 0 for i in range(n)]


def pcm(samples: list[int]) -> bytes:
    return struct.pack(f"<{len(samples)}h", *samples)


def test_soniox_run_endpoint_and_text() -> None:
    def connect_with(sentence):
        async def connect(url, headers):
            assert headers == {"Authorization": "Bearer k"}
            return banc_stt._FakeSocket("soniox", sentence)

        return connect

    stt = SonioxSTT("k", connect=connect_with("retourne à la première étape"))
    audio = pcm(tone(0.3, False) + tone(1.0, True) + tone(1.5, False))
    got = run(stt.run(audio, pace=0.05))
    assert got.text == "retourne à la première étape"
    assert got.by_provider and got.end_s is not None and got.final_s is not None
    assert got.first_text_s is not None and got.first_text_s <= got.final_s
    # the stream stops at the endpoint: the rest of the silence is never sent
    assert got.audio_s < 2.5 and got.cost_usd == pytest.approx(got.audio_s / 60 * 0.002, abs=1e-6)


def test_mistral_run_turn_end_then_done() -> None:
    async def connect(url, headers):
        assert "realtime?model=" in url
        return banc_stt._FakeSocket("mistral-flux", "c'est la dérivée")

    stt = MistralFluxSTT("k", connect=connect)
    got = run(stt.run(pcm(tone(1.0, True) + tone(1.5, False)), pace=0))
    assert got.text == "c'est la dérivée" and got.by_provider and got.final_s is not None
    assert got.cost_usd == pytest.approx(got.audio_s / 60 * 0.008, abs=1e-6)


class ErrorSocket:
    def __init__(self, code: int) -> None:
        self.code = code
        self.sent: list = []

    async def send(self, message) -> None:
        self.sent.append(message)

    async def recv(self) -> str:
        await asyncio.sleep(0)
        return json.dumps({"tokens": [], "error_code": self.code, "error_message": "busy"})

    async def close(self) -> None:
        return None


def test_stream_error_retried_then_given_up() -> None:
    sockets = []

    async def connect(url, headers):
        sockets.append(ErrorSocket(503))
        return sockets[-1]

    stt = LimitedSTT(SonioxSTT("k", connect=connect), limiter(retries=1))
    with pytest.raises(Exception, match="503|retries|attempt"):
        run(stt.run(pcm(tone(0.5, True)), 0))
    assert len(sockets) == 2  # one retry of a 5xx, through the module
    with pytest.raises(ProviderHTTPError):
        SonioxSTT.read({"error_code": 400, "error_message": "bad"}, [])


def test_soniox_read_markers() -> None:
    finals: list[str] = []
    prov, end, fin = SonioxSTT.read(
        {"tokens": [{"text": "Bon", "is_final": True}, {"text": "jour", "is_final": False}]}, finals
    )
    assert (finals, prov, end, fin) == (["Bon"], "jour", False, False)
    prov, end, fin = SonioxSTT.read({"tokens": [{"text": "<end>", "is_final": True}]}, finals)
    assert end and not fin and finals == ["Bon"]
    assert MistralFluxSTT.read({"type": "turn.end", "time_s": 1.2}) == ("fin_tour", "")
    assert MistralFluxSTT.read({"type": "transcription.done", "text": "x"}) == ("final", "x")


def test_mistral_flux_fallback_is_voxtral_in_batch() -> None:
    from app.providers.stt import STTRequest

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).endswith("/v1/audio/transcriptions")
        return httpx.Response(200, json={"text": "oui", "usage": {"prompt_audio_seconds": 2}})

    stt = MistralFluxSTT("k", transport=httpx.MockTransport(handler))
    assert run(stt.transcribe(STTRequest(b"x", "audio/webm"))).text == "oui"


# --- the bench ------------------------------------------------------------------------------


def write_wav(path: Path, samples: list[int], rate: int = 16000) -> None:
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(pcm(samples))


def test_bench_simulated_and_budget(tmp_path: Path, capsys) -> None:
    said = banc_stt.sentences()
    numbers = sorted(said)[:2]
    for n in numbers:
        write_wav(tmp_path / f"{n}.wav", tone(0.5, False) + tone(0.8, True) + tone(0.5, False))
    write_wav(tmp_path / "03b.wav", tone(0.2, True))  # not a number of the corpus: ignored
    assert banc_stt.pcm16k(tmp_path / f"{numbers[0]}.wav")[:2] == b"\x00\x00"
    for provider in ("soniox", "mistral-flux"):
        stt = banc_stt.simulated(provider, tmp_path)
        found = run(banc_stt.bench(tmp_path, provider, stt, pace=0))
        assert found["fichiers"] == 2 and found["tem"] == 0.0
        assert found["fin_par_fournisseur"] == 2 and found["cout_usd"] > 0
        assert [r["texte"] for r in found["lignes"]] == [said[n] for n in numbers]
    # real run above the budget: refused before any connection
    assert banc_stt.main([str(tmp_path), "--reel", "--budget", "0"]) == 3
    assert "Au-dessus du budget" in capsys.readouterr().out
    assert banc_stt.estimate(tmp_path, ["soniox"]) < banc_stt.estimate(tmp_path, ["mistral-flux"])


def test_pcm16k_resamples(tmp_path: Path) -> None:
    write_wav(tmp_path / "a.wav", tone(1.0, True)[:1000] * 48, rate=48000)
    data = banc_stt.pcm16k(tmp_path / "a.wav")
    seconds = len(data) / 2 / 16000
    assert seconds == pytest.approx(1.0 + banc_stt.TAIL_S, abs=0.01)


# --- routes ---------------------------------------------------------------------------------


def test_routes_browser_when_not_a_stream(client) -> None:  # noqa: F811
    sid = start(client)
    assert client.post(f"/generation/fil/{sid}/flux/jeton").json() == {"fournisseur": "navigateur"}
    body = {"fournisseur": "soniox", "secondes": 2}
    assert client.post(f"/generation/fil/{sid}/flux/fin", json=body).status_code == 409


def test_routes_ticket_report_and_cost(client, monkeypatch) -> None:  # noqa: F811
    from app.routes import flux

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(201, json={"api_key": "snx_temp_route"})

    stt = LimitedSTT(SonioxSTT("cle-secrete", transport=httpx.MockTransport(handler)), limiter())
    monkeypatch.setattr(flux, "get_stt", lambda: stt)
    sid = start(client)
    out = client.post(f"/generation/fil/{sid}/flux/jeton").json()
    assert out["fournisseur"] == "soniox" and out["protocoles"][1] == "snx_temp_route"
    assert "cle-secrete" not in json.dumps(out)
    reports = [
        {"fournisseur": "soniox", "secondes": 3.0, "final_ms": 320, "par_fournisseur": True},
        {"fournisseur": "soniox", "secondes": 600, "final_ms": 700},  # clamped to 70 s
        {"fournisseur": "soniox", "secondes": 0, "secours": True},
    ]
    for body in reports:
        assert client.post(f"/generation/fil/{sid}/flux/fin", json=body).status_code == 200
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["stt_seconds"] == 73.0
    assert cost["stt_cost_usd"] == pytest.approx(73 / 60 * 0.002, abs=1e-6)
    flux_out = cost["stt_flux"]
    assert flux_out["enonces"] == 3 and flux_out["minutes_envoyees"] == pytest.approx(73 / 60, 1e-3)
    assert flux_out["final_ms_p50"] == 510 and flux_out["fin_par_fournisseur"] == 1
    assert flux_out["secours"] == 1
    # the ceiling of the tokens of a lesson
    monkeypatch.setattr(flux, "TICKETS_MAX", 1)
    assert client.post(f"/generation/fil/{sid}/flux/jeton").status_code == 429


def test_routes_ticket_failure_is_a_502(client, monkeypatch) -> None:  # noqa: F811
    from app.routes import flux

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"error": "bad key"})

    stt = LimitedSTT(SonioxSTT("k", transport=httpx.MockTransport(handler)), limiter())
    monkeypatch.setattr(flux, "get_stt", lambda: stt)
    sid = start(client)
    assert client.post(f"/generation/fil/{sid}/flux/jeton").status_code == 502
