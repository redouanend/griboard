"""S13u: faster base pace (Speechify rate), cache key with the rate, method rule in the prompt."""

import pytest

from app.providers.speechify_tts import SpeechifyTTS, ssml_input
from app.providers.tts import TTSRequest
from app.providers.voices import get_voices, parse, rate_factor
from app.voice.lesson import fingerprint


def test_speechify_voices_get_the_new_base_rate() -> None:
    voices = get_voices()
    assert voices["speechify-romain"].rate == "+15%"
    assert voices["gemini-lite-zephyr"].rate == ""  # only Speechify takes the SSML rate
    body = SpeechifyTTS.body(voices["speechify-romain"].request("Bonjour"))
    assert body["input"] == '<speak><prosody rate="+15%">Bonjour</prosody></speak>'


def test_ssml_pitch_and_rate_together_and_invalid_rate_ignored() -> None:
    assert ssml_input("a", "+30%", "+15%") == '<speak><prosody pitch="+30%" rate="+15%">a</prosody></speak>'
    assert ssml_input("a", "", "vite") == "a"
    assert SpeechifyTTS.body(TTSRequest("a"))["input"] == "a"


def test_rate_factor_and_voice_override() -> None:
    assert rate_factor("+15%") == pytest.approx(1.15)
    assert rate_factor("fast") == 1.0
    raw = {"fournisseur": "speechify", "modele": "m", "voix": "v", "par_million_caracteres": 1}
    got = parse({"debit_speechify": "+15%", "voix": {"x": raw, "y": {**raw, "debit": "+0%"}}})
    assert got["x"].words_per_s == pytest.approx(3.5 * 1.15)
    assert got["y"].rate == "+0%" and got["y"].words_per_s == pytest.approx(3.5)


def test_cache_key_includes_the_rate() -> None:
    spec = get_voices()["speechify-romain"]
    from dataclasses import replace

    assert fingerprint(spec, "Bonjour") != fingerprint(replace(spec, rate=""), "Bonjour")
