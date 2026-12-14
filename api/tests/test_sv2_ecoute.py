"""SV2: blind listening of a whole lesson after M2 (series « lecon-2 »).

Voxtral TTS adapter (request, errors, new attempts) on a simulated transport, the Inworld
TTS-1.5 Max and Mini voices of the registry, and `cli voix ecoute` in simulated mode. No
network, no real call.
"""

import asyncio
import json
from pathlib import Path

import httpx2 as httpx
import pytest

from app.config import Settings
from app.providers.errors import (
    ProviderConfigError,
    ProviderCreditError,
    ProviderHTTPError,
    ProviderRetriesExhaustedError,
)
from app.providers.inworld_tts import InworldTTS
from app.providers.mistral_tts import DEFAULT_MODEL, MistralTTS
from app.providers.tts import LimitedTTS, TTSRequest, build_tts, reset_credit
from app.providers.voices import load
from app.scenario.cli import main as cli_main
from app.voice import samples
from app.voice.journal import TtsJsonlJournal
from tests.test_voices import B64_MP3, MP3_SECONDS, body_of, limited, transport


@pytest.fixture(autouse=True)
def _no_credit_memory():
    reset_credit()
    yield
    reset_credit()


def voxtral(handler, seen: list[httpx.Request]) -> LimitedTTS:
    return limited(MistralTTS("secret", transport=transport(handler, seen)))


# --- Voxtral adapter ---------------------------------------------------------------------


def test_voxtral_request_and_answer() -> None:
    seen: list[httpx.Request] = []
    tts = voxtral(lambda r: httpx.Response(200, json={"audio_data": B64_MP3}), seen)
    result = asyncio.run(tts.synthesize(TTSRequest("Bonjour", voice="voice_592")))
    (request,) = seen
    assert request.method == "POST" and str(request.url) == "https://api.mistral.ai/v1/audio/speech"
    assert request.headers["authorization"] == "Bearer secret"
    assert body_of(request) == {
        "model": DEFAULT_MODEL,
        "input": "Bonjour",
        "voice_id": "voice_592",
        "response_format": "mp3",
    }
    assert result.mime_type == "audio/mpeg" and result.audio.startswith(b"ID3")
    assert result.duration_s == pytest.approx(MP3_SECONDS)
    assert result.words == []  # no word timings: estimated by the player, like Gemini
    assert result.billed_chars == len("Bonjour") and result.model == DEFAULT_MODEL


def test_voxtral_retries_429_and_5xx_then_succeeds() -> None:
    answers = iter(
        [
            httpx.Response(429, json={"message": "rate limited"}, headers={"retry-after": "0"}),
            httpx.Response(503, text="busy"),
            httpx.Response(200, json={"audio_data": B64_MP3}),
        ]
    )
    seen: list[httpx.Request] = []
    result = asyncio.run(voxtral(lambda r: next(answers), seen).synthesize(TTSRequest("x")))
    assert len(seen) == 3 and result.audio


def test_voxtral_client_error_not_retried_and_gives_up_after_retries() -> None:
    seen: list[httpx.Request] = []
    tts = voxtral(lambda r: httpx.Response(400, json={"message": "bad voice"}), seen)
    with pytest.raises(ProviderHTTPError) as err:
        asyncio.run(tts.synthesize(TTSRequest("x")))
    assert err.value.status == 400 and len(seen) == 1
    seen = []
    tts = voxtral(lambda r: httpx.Response(500, text="boom"), seen)
    with pytest.raises(ProviderRetriesExhaustedError):
        asyncio.run(tts.synthesize(TTSRequest("x")))
    assert len(seen) == 3  # 1 + provider_max_retries (2)


def test_voxtral_answer_without_audio_is_an_error() -> None:
    seen: list[httpx.Request] = []
    with pytest.raises(ProviderRetriesExhaustedError):
        asyncio.run(
            voxtral(lambda r: httpx.Response(200, json={}), seen).synthesize(TTSRequest("x"))
        )
    assert len(seen) == 3  # treated as a server error: retried


def test_voxtral_out_of_credit_stops_at_once() -> None:
    """The key answered 402 on 12/12: no new attempt, and no call while the pause runs."""
    seen: list[httpx.Request] = []
    tts = voxtral(lambda r: httpx.Response(402, json={"detail": "payment required"}), seen)
    with pytest.raises(ProviderCreditError):
        asyncio.run(tts.synthesize(TTSRequest("x")))
    with pytest.raises(ProviderCreditError) as again:
        asyncio.run(tts.synthesize(TTSRequest("y")))
    assert again.value.skipped and len(seen) == 1


def test_voxtral_timeout_is_bounded() -> None:
    async def slow(request: httpx.Request) -> httpx.Response:
        await asyncio.sleep(5)
        return httpx.Response(200, json={"audio_data": B64_MP3})

    inner = MistralTTS("k", transport=httpx.MockTransport(slow))
    tts = limited(inner, provider_timeout_s=0.05, provider_max_retries=0)
    with pytest.raises(Exception) as err:
        asyncio.run(tts.synthesize(TTSRequest("x")))
    assert "Timeout" in type(err.value).__name__ or "timeout" in str(err.value).lower()


def test_voxtral_key_factory_and_voice_list() -> None:
    with pytest.raises(ProviderConfigError):
        MistralTTS("")
    settings = Settings(_env_file=None, mistral_api_key="k")
    assert isinstance(build_tts(settings, "mistral").inner, MistralTTS)
    pages = {
        "": {
            "data": [
                {"id": "voice_592", "name": "Marie", "gender": "female", "languages": ["fr_fr"]},
                {"id": "voice_478", "name": "Sheila", "gender": "female", "languages": ["en_us"]},
            ],
            "next_page_token": "p2",
        },
        "p2": {
            "data": [{"id": "voice_3137", "name": "Manon", "languages": ["fr"]}],
            "next_page_token": None,
        },
    }
    seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=pages[request.url.params.get("page_token", "")])

    voices = asyncio.run(limited(MistralTTS("k", transport=transport(handler, seen))).voices())
    assert [v.id for v in voices] == ["voice_592", "voice_3137"]
    assert seen[0].url.path == "/v2/audio/voices" and seen[0].url.params["type"] == "preset"
    assert len(seen) == 2


# --- registry: Inworld 1.5 and Voxtral ------------------------------------------------------


def test_inworld_15_voices_selected_from_the_registry() -> None:
    voices = load()
    max_, mini = voices["inworld15-max-etienne"], voices["inworld15-mini-etienne"]
    assert (max_.provider, max_.model) == ("inworld", "inworld-tts-1.5-max")
    assert (mini.provider, mini.model) == ("inworld", "inworld-tts-1.5-mini")
    assert max_.word_timings and mini.word_timings
    assert max_.per_million_chars > mini.per_million_chars > 0
    # the spec's request carries the model and the voice to the adapter
    seen: list[httpx.Request] = []
    answer = {"audioContent": B64_MP3, "usage": {"processedCharactersCount": 3}}
    tts = limited(
        InworldTTS("k", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    )
    for spec in (max_, mini):
        asyncio.run(tts.synthesize(spec.request("Oui")))
    assert [body_of(r)["modelId"] for r in seen] == ["inworld-tts-1.5-max", "inworld-tts-1.5-mini"]
    assert {body_of(r)["voiceId"] for r in seen} == {"Étienne"}
    voxtral_spec = voices["voxtral-marie"]
    assert voxtral_spec.provider == "mistral" and not voxtral_spec.word_timings
    assert voxtral_spec.request("x").model == "voxtral-mini-tts-3-0"


def test_lecon2_voices_exist() -> None:
    voices = load()
    assert all(name in voices for name in samples.LECON2_VOICES)
    providers = [voices[n].provider for n in samples.LECON2_VOICES]
    assert providers == ["speechify", "inworld", "inworld", "mistral"]


# --- series « lecon-2 » -----------------------------------------------------------------------


def test_spoken_phrases_are_the_lesson_as_said() -> None:
    raw = samples.lesson_phrases("reservoir")
    said = samples.spoken_phrases("reservoir")
    assert said and set(said) <= set(raw)
    assert all("$" not in t and "**" not in t for t in said.values())


def test_cli_ecoute_simulated(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert cli_main(["voix", "ecoute", "--simule", "--sortie", str(tmp_path)]) == 0
    out = capsys.readouterr().out
    assert "coût estimé" in out
    listing = json.loads((tmp_path / "echantillons.json").read_text("utf-8"))["echantillons"]
    assert len(listing) == 4 and {s["serie"] for s in listing} == {"lecon-2"}
    assert all("voix" not in s for s in listing)  # blind: the key is apart
    key = json.loads((tmp_path / "cle.json").read_text("utf-8"))["echantillons"]
    assert sorted(e["voix"] for e in key.values()) == sorted(samples.LECON2_VOICES)
    marie = next(e for e in key.values() if e["voix"] == "voxtral-marie")
    assert marie["horodatage"] == "estimé" and marie["prix"].startswith("13 $")
    for entry in key.values():
        assert {"premier_son_s", "attente_mediane_s", "cout_par_min_usd"} <= set(entry)
        assert entry["cout_par_min_usd"] > 0
    couts = (tmp_path / "couts.md").read_text("utf-8")
    assert "série lecon-2" in couts and "Premier son" in couts
    calls = len(TtsJsonlJournal.read(tmp_path / "journal.jsonl"))
    # started again: nothing said twice
    assert cli_main(["voix", "ecoute", "--simule", "--sortie", str(tmp_path)]) == 0
    assert len(TtsJsonlJournal.read(tmp_path / "journal.jsonl")) == calls


def test_cli_ecoute_budget_stops_before(tmp_path: Path) -> None:
    code = cli_main(["voix", "ecoute", "--simule", "--sortie", str(tmp_path), "--budget", "0.01"])
    assert code == 3
    spent = sum(r.cost_usd for r in TtsJsonlJournal.read(tmp_path / "journal.jsonl"))
    assert spent <= 0.01


def test_lesson_timings() -> None:
    from app.voice.journal import TtsCallRecord

    def rec(phrase: str, total: float) -> TtsCallRecord:
        r = TtsCallRecord("lecon-2", "", "v", "p", "m", "x", phrase, 10)
        r.total_s, r.duration_s, r.cost_usd = total, 3.0, 0.001
        return r

    t = samples.lesson_timings(
        [rec("reservoir-02", 0.4), rec("reservoir-01", 1.2), rec("reservoir-03", 0.6)]
    )
    assert t == {
        "premier_son_s": 1.2,
        "attente_mediane_s": 0.6,
        "cout_par_min_usd": pytest.approx(0.02),
    }


def test_no_key_in_the_adapter_source() -> None:
    source = Path(samples.__file__).parents[1] / "providers" / "mistral_tts.py"
    text = source.read_text("utf-8")
    assert "MISTRAL_API_KEY" in text and "Bearer " in text
    assert not any(len(w) > 30 and w.isalnum() for w in text.split())
