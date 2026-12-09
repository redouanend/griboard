import pytest
from fastapi.testclient import TestClient

from app.config import Settings, get_settings
from app.main import app
from app.providers.check import provider_modes, simulated


@pytest.fixture
def env(monkeypatch: pytest.MonkeyPatch):
    def set_(**values: str) -> None:
        for name, value in values.items():
            monkeypatch.setenv(name, value)
        get_settings.cache_clear()

    yield set_
    get_settings.cache_clear()


def test_health_says_the_providers_are_simulated(env) -> None:
    env(
        LLM_PROVIDER="simule",
        TTS_PROVIDER="fake",
        STT_PROVIDER="fake",
        LIVE_ENABLED="false",
        EMAIL_PROVIDER="fake",
        GOOGLE_OAUTH_PROVIDER="fake",
        STRIPE_PROVIDER="fake",
    )
    response = TestClient(app).get("/health")
    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "base": "aucune",  # B0f: the database is checked (none here)
        "providers": {
            "llm": "simule",
            "tts": "fake",
            "stt": "fake",
            "live": "off",
            "email": "fake",
            "google": "fake",
            "paiement": "fake",
        },
        "simulated": True,
    }


def test_health_says_when_real_providers_answer_without_any_secret(env) -> None:
    # S13k2: the e2e stop on this (web/e2e/guard.ts)
    env(
        LLM_PROVIDER="registre",
        TTS_PROVIDER="registre",
        STT_PROVIDER="fake",
        ANTHROPIC_API_KEY="sk-ant-secret-key",
        GEMINI_API_KEY="gemini-secret-key",
    )
    body = TestClient(app).get("/health")
    assert body.json()["simulated"] is False
    assert body.json()["providers"]["llm"] == "registre"
    assert "secret" not in body.text and "sk-ant" not in body.text


@pytest.mark.parametrize(
    ("changed", "free"),
    [
        ({}, True),
        ({"llm_provider": "fake"}, True),
        ({"llm_provider": "anthropic"}, False),
        ({"llm_provider": "Registre "}, False),
        ({"tts_provider": "gemini"}, False),
        ({"stt_provider": "mistral"}, False),
        ({"live_enabled": True}, False),
        ({"email_provider": "resend"}, False),
        ({"google_oauth_provider": "google"}, False),
        ({"stripe_provider": "stripe"}, False),
    ],
)
def test_one_real_provider_is_enough_to_refuse(changed: dict, free: bool) -> None:
    base = {
        "llm_provider": "simule",
        "tts_provider": "fake",
        "stt_provider": "fake",
        "live_enabled": False,
    }
    settings = Settings(_env_file=None, **(base | changed))
    assert simulated(settings) is free
    kinds = {"llm", "tts", "stt", "live", "email", "google", "paiement"}
    assert set(provider_modes(settings)) == kinds
