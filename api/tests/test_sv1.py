"""SV1: Pocket TTS (open source, on our CPU) with a simulated model; series « libres »."""

import argparse
import asyncio
import json
from pathlib import Path

import pytest

from app.config import Settings
from app.providers.audio import wav_duration
from app.providers.errors import ProviderConfigError, ProviderError
from app.providers.pocket_tts import PocketTTS, estimate_words, load_pocket_model, pcm16
from app.providers.tts import TTSRequest, build_tts
from app.providers.voices import get_voices, parse, price_text
from app.voice import samples


class FakeModel:
    """Stands for `pocket_tts.TTSModel`: 0.1 s of audio per word, at 24 kHz."""

    sample_rate = 24000

    def __init__(self) -> None:
        self.states: list[str] = []
        self.texts: list[str] = []

    def get_state_for_audio_prompt(self, voice: str) -> str:
        self.states.append(voice)
        return f"state:{voice}"

    def generate_audio(self, state: str, text: str) -> list[float]:
        self.texts.append(text)
        return [0.5, -2.0] * int(len(text.split()) * self.sample_rate * 0.05)


def adapter(model: FakeModel | None = None, loads: list[str] | None = None) -> PocketTTS:
    model = model or FakeModel()

    def loader(language: str) -> FakeModel:
        if loads is not None:
            loads.append(language)
        return model

    return PocketTTS("french", loader=loader)


def test_audio_is_wav_with_estimated_word_timings() -> None:
    model = FakeModel()
    loads: list[str] = []
    tts = adapter(model, loads)
    text = "U indice p moins 3x au carré."
    result = asyncio.run(tts.synthesize(TTSRequest(text, voice="alba")))
    assert result.mime_type == "audio/wav"
    assert result.duration_s == pytest.approx(0.7, abs=0.01)  # 7 words
    assert wav_duration(result.audio) == pytest.approx(result.duration_s, abs=0.01)
    assert [w.word for w in result.words] == text.split()
    assert result.raw_usage["horodatage"] == "estime"
    assert result.billed_chars == 0
    asyncio.run(tts.synthesize(TTSRequest("encore", voice="alba")))
    assert loads == ["french"] and model.states == ["alba"]  # loaded once, voice state cached


def test_estimated_timings_follow_letters_and_pauses() -> None:
    words = estimate_words("Le gradient descent, puis le learning rate.", 3.0)
    assert words[0].start_s > 0 and words[-1].end_s <= 3.0
    assert all(a.end_s <= b.start_s for a, b in zip(words, words[1:], strict=False))
    long, short = words[1], words[0]  # « gradient » lasts longer than « Le »
    assert long.end_s - long.start_s > short.end_s - short.start_s
    comma_gap = words[3].start_s - words[2].end_s  # pause after « descent, »
    assert comma_gap > words[2].start_s - words[1].end_s
    assert estimate_words("", 2.0) == [] and estimate_words("mot", 0) == []


def test_pcm_is_clipped_16_bit() -> None:
    assert pcm16([0.0, 1.0, -1.0, 3.0]) == b"\x00\x00\xff\x7f\x01\x80\xff\x7f"


def test_model_failure_is_a_provider_error() -> None:
    class Broken(FakeModel):
        def generate_audio(self, state: str, text: str) -> list[float]:
            raise RuntimeError("boom")

    with pytest.raises(ProviderError, match="boom"):
        asyncio.run(adapter(Broken()).synthesize(TTSRequest("salut")))


def test_missing_package_says_how_to_install(monkeypatch: pytest.MonkeyPatch) -> None:
    import builtins

    real_import = builtins.__import__

    def no_pocket(name: str, *args, **kwargs):
        if name == "pocket_tts":
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_pocket)
    with pytest.raises(ProviderConfigError, match="voix-libres"):
        load_pocket_model("french")


def test_chosen_by_configuration_through_the_limiter() -> None:
    tts = build_tts(Settings(tts_provider="pocket"))
    assert tts.name == "pocket" and isinstance(tts.inner, PocketTTS)
    assert tts.inner.language == "french"  # nothing loaded until the first call


def test_registry_pocket_voices_are_free_with_estimated_timings() -> None:
    pocket = {n: v for n, v in get_voices().items() if v.provider == "pocket"}
    assert set(pocket) == {"pocket-estelle"}  # SV1b: the cloned voice was removed
    for spec in pocket.values():
        assert spec.local and not spec.word_timings
        assert price_text(spec) == "0 $ (calcul local)"
    with pytest.raises(ValueError, match="no price"):
        parse({"voix": {"x": {"fournisseur": "speechify", "modele": "m", "voix": "v"}}})


def test_libres_series_blind_with_compute_time(tmp_path: Path) -> None:
    from app.voice.cli import run

    args = argparse.Namespace(
        voix_command="libres",
        voix="pocket",
        reference=True,
        budget=0.10,
        sortie=tmp_path,
        simule=True,
    )
    assert run(args) == 0
    key = json.loads((tmp_path / "cle.json").read_text("utf-8"))["echantillons"]
    assert {e["serie"] for e in key.values()} == {"libres"}
    voices = {e["voix"] for e in key.values()}
    assert voices == {
        *(n for n in get_voices() if n.startswith("pocket-")),
        "speechify-lea",
        "speechify-romain",
    }
    assert {e["phrase"] for e in key.values()} == set(samples.LIBRES_PHRASES)
    assert {"formule", "anglais", "cours"} <= set(samples.LIBRES_PHRASES)
    pocket = [e for e in key.values() if e["fournisseur"] == "pocket"]
    assert all(e["prix"] == "0 $ (calcul local)" and e["horodatage"] == "estimé" for e in pocket)
    assert all("calcul_par_s" in e and e["cout_usd"] == 0 for e in pocket)
    speechify = [e for e in key.values() if e["fournisseur"] == "speechify"]
    assert all(e["horodatage"] == "natif" and "calcul_par_s" not in e for e in speechify)
    listing = (tmp_path / "echantillons.json").read_text("utf-8")
    assert "pocket" not in listing and "calcul_par_s" not in listing  # blind
    costs = (tmp_path / "couts.md").read_text("utf-8")
    assert "## Calcul local (voix libres)" in costs and "pocket-" in costs
