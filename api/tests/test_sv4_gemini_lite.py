"""SV4: Gemini 3.8 Flash-Lite TTS with a tutor's tone and an emotion per sentence.

Voices of the registry (2 men, 2 women, price until 31/12/2026 and from 01/01/2027), the tone
and the emotion sent in the request (Gemini only; the other providers unchanged), the series
« tuteurs-2 » (`cli voix ecoute --serie tuteurs-2`, simulated) listed by the API, and the cost
at the Flash-Lite price. No network, no real call.
"""

import asyncio
import base64
import json
from pathlib import Path

import httpx2 as httpx
import pytest

from app.providers.audio import wav_from_pcm
from app.providers.gemini_tts import GeminiTTS
from app.providers.inworld_tts import InworldTTS
from app.providers.tts import FakeTTS, TTSRequest, TTSResult
from app.providers.voices import cost, emotion_style, emotions, load, price_text
from app.scenario.cli import main as cli_main
from app.voice import samples
from app.voice.journal import TtsCallRecord
from tests.test_voices import B64_MP3, body_of, limited, transport

VOICES = load()
LITE = (
    "gemini-lite-tuteur-charon",
    "gemini-lite-tuteur-puck",
    "gemini-lite-tuteur-zephyr",
    "gemini-lite-tuteur-sulafat",
)


def gemini_answer(seconds: float = 1.0) -> dict:
    wav = wav_from_pcm(b"\x00\x00" * int(24000 * seconds), rate=24000)
    audio = {"type": "audio", "mime_type": "audio/wav", "data": base64.b64encode(wav).decode()}
    return {"steps": [{"type": "model_output", "content": [audio]}]}


# --- 1. the voices ---------------------------------------------------------------------------


def test_four_flash_lite_voices_two_men_two_women() -> None:
    specs = [VOICES[n] for n in LITE]
    assert {s.provider for s in specs} == {"gemini"}
    assert {s.model for s in specs} == {"gemini-3.8-flash-lite-tts"}
    assert [s.voice for s in specs] == ["Charon", "Puck", "Zephyr", "Sulafat"]
    assert [s.timbre for s in specs] == ["grave", "grave", "aigue", "aigue"]
    for spec in specs:
        # price of the docs until 31/12/2026, and the one announced for 2027
        assert (spec.input_per_million_tokens, spec.output_per_million_tokens) == (0.5, 6.0)
        assert spec.tokens_per_second == 25 and "12 $" in spec.price_2027
        assert "01/01/2027" in spec.price_2027
        assert not spec.word_timings  # no word timings in the docs: estimated by the player
        assert "chaleureu" in spec.style and "viva" in spec.style  # the tutor's default tone
    assert all(n in VOICES for n in samples.TUTEURS2_VOICES)


def test_cost_at_the_flash_lite_price() -> None:
    spec = VOICES["gemini-lite-tuteur-puck"]
    result = TTSResult(b"", "audio/wav", 60.0, [], input_tokens=100, audio_tokens=1500)
    assert cost(spec, "x", result) == pytest.approx((100 * 0.5 + 1500 * 6) / 1e6)
    # without the provider's counts: 25 tokens per second of audio
    measured = TTSResult(b"", "audio/wav", 60.0, [])
    assert cost(spec, "x" * 40, measured) == pytest.approx((10 * 0.5 + 1500 * 6) / 1e6)
    assert "0.0090 $ / min" in price_text(spec)
    flash = VOICES["gemini-flash-charon"]
    assert cost(flash, "x", result) > cost(spec, "x", result)


# --- 2. the tone and the emotion of one sentence ---------------------------------------------


def test_emotions_of_the_registry() -> None:
    known = emotions()
    assert {"etonne", "malicieux", "amuse", "encourageant", "bluffe", "enthousiaste"} <= set(known)
    assert emotion_style("", "gemini") == ""
    assert "étonné" in emotion_style("etonne", "gemini")  # French for Gemini
    assert "disbelief" in emotion_style("etonne", "inworld")  # English for Inworld
    for by in known.values():
        assert by["gemini"] and by["inworld"]
    assert emotion_style("etonne", "speechify") == ""  # no line: the usual tone
    with pytest.raises(ValueError, match="unknown emotion"):
        emotion_style("furieux", "gemini")


def test_the_tone_and_the_emotion_reach_the_gemini_request() -> None:
    seen: list[httpx.Request] = []
    answer = gemini_answer()
    tts = GeminiTTS("g", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    spec = VOICES["gemini-lite-tuteur-charon"]
    asyncio.run(limited(tts).synthesize(spec.request("Bonjour.")))
    asyncio.run(
        limited(tts).synthesize(spec.request("Oh là là…", emotion=emotion_style("amuse", "gemini")))
    )
    plain, moved = body_of(seen[0]), body_of(seen[1])
    assert plain["model"] == moved["model"] == "gemini-3.8-flash-lite-tts"
    assert plain["generation_config"]["speech_config"] == [{"voice": "Charon"}]
    style = plain["input"][0]["content"][0]["annotations"][0]["style"]
    assert style == spec.style  # the default tone of the voice
    styled = moved["input"][0]["content"][0]["annotations"][0]["style"]
    assert styled.startswith(spec.style) and styled.endswith(emotion_style("amuse", "gemini"))
    # the text stays a verbatim transcript: no instruction in it
    assert moved["input"][0]["content"][0]["text"] == "Oh là là…"


def test_an_emotion_alone_without_a_style() -> None:
    body = GeminiTTS.body(TTSRequest("Presque !", emotion="Pour cette phrase : encourageant."))
    assert body["input"][0]["content"][0]["annotations"][0]["style"] == (
        "Pour cette phrase : encourageant."
    )
    assert "annotations" not in GeminiTTS.body(TTSRequest("x"))["input"][0]["content"][0]


def inworld_bodies(name: str) -> tuple[dict, dict]:
    seen: list[httpx.Request] = []
    answer = {"audioContent": B64_MP3, "usage": {"processedCharactersCount": 7}}
    tts = InworldTTS("k", transport=transport(lambda r: httpx.Response(200, json=answer), seen))
    spec = VOICES[name]
    mood = emotion_style("bluffe", "inworld")
    asyncio.run(limited(tts).synthesize(spec.request("Du premier coup ?!")))
    asyncio.run(limited(tts).synthesize(spec.request("Du premier coup ?!", emotion=mood)))
    return body_of(seen[0]), body_of(seen[1])


@pytest.mark.parametrize("name", ["inworld2-flash-mercedes", "inworld15-mini-mathieu"])
def test_inworld_flash_and_15_get_no_instruction(name: str) -> None:
    plain, moved = inworld_bodies(name)
    assert plain == moved and moved["text"] == "Du premier coup ?!"


def test_inworld_tts2_gets_the_instruction_in_brackets() -> None:
    plain, moved = inworld_bodies("inworld2-mercedes")
    assert moved["modelId"] == "inworld-tts-2" and plain["text"] == "Du premier coup ?!"
    assert moved["text"] == f"[{emotion_style('bluffe', 'inworld')}] Du premier coup ?!"
    assert VOICES["inworld2-mercedes"].per_million_chars == 25.0
    assert VOICES["inworld2-mathieu"].timbre == "grave"


# --- 3. the series « tuteurs-2 » -------------------------------------------------------------


def test_the_passage_and_our_adapted_reactions() -> None:
    passage = samples.tutors2_passage()
    assert list(passage)[:6] == list(samples.tutors_passage())
    assert list(passage)[6:] == list(samples.TUTEURS2_REACTIONS)
    reacts = samples.TUTEURS2_REACTIONS.values()
    reactions = " ".join(text for _, text, _ in reacts).lower()
    for copied in ("mon dieu", "tu blagues"):  # not Koro's
        assert copied not in reactions
    assert set(samples.TUTEURS2_EMOTIONS.values()) <= set(emotions())
    # adapted: each reaction takes up what the student said (a word of the answer)
    for said, text, _ in reacts:
        words = {w.strip(".,?!") for w in said.lower().split() if len(w.strip(".,?!")) > 2}
        assert words & {w.strip(".,?!…") for w in text.lower().split()}, said
    assert "cœur" in reactions and "moelle" in reactions and "tiers" in reactions
    assert "bluffé" in reactions  # and one right answer
    for mocking in ("nul", "idiot", "bête", "n'importe quoi"):
        assert mocking not in reactions
    # short: one or two sentences, said live
    assert all(len(text) < 140 for _, text, _ in reacts)


class Recording(FakeTTS):
    def __init__(self, name: str) -> None:
        super().__init__()
        self.name = name
        self.calls: list[TTSRequest] = []

    async def synthesize(self, request: TTSRequest):
        self.calls.append(request)
        return await super().synthesize(request)


def test_the_series_sends_the_emotion_of_each_reaction(tmp_path: Path) -> None:
    fakes = {"gemini": Recording("gemini"), "inworld": Recording("inworld")}
    voices = [VOICES["gemini-lite-tuteur-zephyr"], VOICES["inworld2-flash-mercedes"]]
    run = samples.SampleRun(
        tmp_path, voices, lambda p: limited(fakes[p]), 0.30, simulated=True, log=lambda _: None
    )
    phrases = samples.tutors2_passage()
    asyncio.run(
        run.lesson("reservoir", phrases, samples.TUTEURS2_SERIES, samples.TUTEURS2_EMOTIONS)
    )
    calls = fakes["gemini"].calls
    assert len(calls) == 10
    assert all(c.emotion == "" for c in calls[:6])
    assert calls[6].emotion == emotion_style("etonne", "gemini")
    assert calls[9].emotion == emotion_style("bluffe", "gemini")
    # Inworld gets its own (English) instruction; its Flash adapter leaves it out of the text
    inworld = fakes["inworld"].calls
    assert inworld[6].emotion == emotion_style("etonne", "inworld")
    assert len(run.key) == 2 and {e["serie"] for e in run.key.values()} == {"tuteurs-2"}


def test_cli_ecoute_tuteurs_2_simulated(tmp_path: Path, capsys) -> None:
    out = tmp_path / "voix"
    assert (
        cli_main(["voix", "ecoute", "--serie", "tuteurs-2", "--simule", "--sortie", str(out)]) == 0
    )
    printed = capsys.readouterr().out
    guess = float(printed.split("coût estimé ")[1].split(" $")[0])
    assert guess < samples.TUTEURS2_BUDGET_USD == 0.30
    key = json.loads((out / "cle.json").read_text("utf-8"))["echantillons"]
    assert sorted(e["voix"] for e in key.values()) == sorted(samples.TUTEURS2_VOICES)
    lite = next(e for e in key.values() if e["voix"] == "gemini-lite-tuteur-charon")
    assert lite["horodatage"] == "estimé" and "6 $" in lite["prix"]
    assert {"premier_son_s", "attente_mediane_s", "cout_par_min_usd"} <= set(lite)
    # SV4: the first sound of a short reaction, said live
    assert {"reaction_premier_son_s", "reaction_premier_son_max_s"} <= set(lite)
    couts = (out / "couts.md").read_text("utf-8")
    assert "série tuteurs-2" in couts and "Premier son" in couts
    assert "Réactions adaptées" in couts and "Premier son médian" in couts


def test_first_sound_is_the_first_sentence_not_a_reaction() -> None:
    def rec(phrase: str, total: float) -> TtsCallRecord:
        r = TtsCallRecord("tuteurs-2", "", "v", "p", "m", "x", phrase, 10)
        r.total_s, r.duration_s, r.cost_usd = total, 3.0, 0.001
        return r

    t = samples.lesson_timings(
        [rec("reservoir-03", 2.5), rec("reaction-1", 0.9), rec("reaction-2", 1.5)]
    )
    assert t["premier_son_s"] == 2.5
    assert (t["reaction_premier_son_s"], t["reaction_premier_son_max_s"]) == (1.2, 1.5)
    assert "reaction_premier_son_s" not in samples.lesson_timings([rec("reservoir-03", 2.5)])


@pytest.fixture
def client(monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        yield TestClient(app)
    finally:
        get_settings.cache_clear()


def test_the_series_is_listed_by_the_api(tmp_path: Path, monkeypatch, client) -> None:
    from app.routes import voix as voix_routes

    out = tmp_path / "voix"
    cli_main(["voix", "ecoute", "--serie", "tuteurs-2", "--simule", "--sortie", str(out)])
    monkeypatch.setattr(voix_routes, "samples_dir", lambda simulated: out)
    listing = client.get("/voix/echantillons?simule=1").json()["echantillons"]
    assert {s["serie"] for s in listing} == {"tuteurs-2"} and len(listing) == 9
    assert all("voix" not in s for s in listing)  # blind
