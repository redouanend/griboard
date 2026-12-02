"""Provider selection and call limits. No network, short delays."""

import asyncio
from collections.abc import AsyncIterator
from typing import Any

import pytest

from app.config import Settings
from app.providers import (
    ProviderHTTPError,
    ProviderRetriesExhaustedError,
    ProviderTimeoutError,
    UnknownProviderError,
    get_llm,
    get_stt,
    get_tts,
)
from app.providers.limits import CallLimiter
from app.providers.llm import (
    FakeLLM,
    LimitedLLM,
    LLMMessage,
    LLMRequest,
    LLMResponse,
    text_of,
)
from app.providers.stt import FakeSTT, STTRequest
from app.providers.tts import FakeTTS, TTSRequest

REQUEST = LLMRequest(messages=[LLMMessage(role="user", content="Bonjour")])


def make_settings(**overrides: Any) -> Settings:
    values: dict[str, Any] = {
        "llm_provider": "fake",
        "tts_provider": "fake",
        "stt_provider": "fake",
        "provider_timeout_s": 1.0,
        "llm_first_chunk_timeout_s": 1.0,
        "provider_max_retries": 3,
        "provider_backoff_base_s": 0.001,
        "provider_backoff_max_s": 0.01,
    }
    values.update(overrides)
    return Settings(_env_file=None, **values)


def limited(inner: Any, **overrides: Any) -> LimitedLLM:
    return LimitedLLM(inner, CallLimiter.from_settings("llm", make_settings(**overrides)))


# --- selection -------------------------------------------------------------


def test_config_selects_fake_providers() -> None:
    settings = make_settings()
    assert isinstance(get_llm(settings).inner, FakeLLM)
    assert isinstance(get_tts(settings).inner, FakeTTS)
    assert isinstance(get_stt(settings).inner, FakeSTT)


def test_default_is_fake() -> None:
    settings = Settings(_env_file=None)
    assert settings.llm_provider == settings.tts_provider == settings.stt_provider == "fake"


@pytest.mark.parametrize(
    ("factory", "field"),
    [(get_llm, "llm_provider"), (get_tts, "tts_provider"), (get_stt, "stt_provider")],
)
def test_unknown_provider_raises_clear_error(factory: Any, field: str) -> None:
    with pytest.raises(UnknownProviderError, match=r"Unknown .* provider 'nope'.*fake"):
        factory(make_settings(**{field: "nope"}))


async def test_fake_providers_answer_without_network() -> None:
    settings = make_settings()
    response = await get_llm(settings).complete(REQUEST)
    assert response.text
    chunks = [c async for c in text_of(get_llm(settings).stream(REQUEST))]
    assert "".join(chunks)
    speech = await get_tts(settings).synthesize(TTSRequest(text="un deux trois"))
    assert [w.word for w in speech.words] == ["un", "deux", "trois"]
    assert speech.words[1].start_s == speech.words[0].end_s
    transcript = await get_stt(settings).transcribe(STTRequest(audio=b""))
    assert transcript.text


# --- concurrency -----------------------------------------------------------


class CountingLLM:
    name = "counting"

    def __init__(self) -> None:
        self.in_flight = 0
        self.peak = 0
        self.calls = 0

    async def complete(self, request: LLMRequest) -> LLMResponse:
        self.calls += 1
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        try:
            await asyncio.sleep(0.02)
            return LLMResponse(text="ok", model="counting")
        finally:
            self.in_flight -= 1

    async def stream(self, request: LLMRequest) -> AsyncIterator[str]:
        self.in_flight += 1
        self.peak = max(self.peak, self.in_flight)
        try:
            for chunk in ("a", "b"):
                await asyncio.sleep(0.01)
                yield chunk
        finally:
            self.in_flight -= 1


async def test_concurrency_cap_on_complete() -> None:
    inner = CountingLLM()
    llm = limited(inner, llm_max_concurrency=2)
    results = await asyncio.gather(*(llm.complete(REQUEST) for _ in range(10)))
    assert len(results) == 10
    assert inner.calls == 10
    assert inner.peak == 2


async def test_concurrency_cap_on_stream() -> None:
    inner = CountingLLM()
    llm = limited(inner, llm_max_concurrency=2)

    async def consume() -> str:
        return "".join([c async for c in llm.stream(REQUEST)])

    results = await asyncio.gather(*(consume() for _ in range(10)))
    assert results == ["ab"] * 10
    assert inner.peak == 2


def test_get_llm_uses_configured_concurrency() -> None:
    assert get_llm(make_settings(llm_max_concurrency=2)).limiter.max_concurrency == 2


# --- retries ---------------------------------------------------------------


class FlakyLLM:
    """Fails with the given errors, then succeeds."""

    name = "flaky"

    def __init__(self, errors: list[Exception]) -> None:
        self.errors = list(errors)
        self.calls = 0

    async def complete(self, request: LLMRequest) -> LLMResponse:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        return LLMResponse(text="ok", model="flaky")

    async def stream(self, request: LLMRequest) -> AsyncIterator[str]:
        self.calls += 1
        if self.errors:
            raise self.errors.pop(0)
        yield "ok"


async def test_429_then_success_is_retried() -> None:
    inner = FlakyLLM([ProviderHTTPError(429, "slow down")])
    response = await limited(inner).complete(REQUEST)
    assert response.text == "ok"
    assert inner.calls == 2


async def test_5xx_is_retried_on_stream() -> None:
    inner = FlakyLLM([ProviderHTTPError(503), ProviderHTTPError(500)])
    chunks = [c async for c in limited(inner).stream(REQUEST)]
    assert chunks == ["ok"]
    assert inner.calls == 3


async def test_retry_after_is_honoured(monkeypatch: pytest.MonkeyPatch) -> None:
    delays: list[float] = []
    real_sleep = asyncio.sleep

    async def fake_sleep(delay: float) -> None:
        delays.append(delay)
        await real_sleep(0)

    monkeypatch.setattr("app.providers.limits.asyncio.sleep", fake_sleep)
    inner = FlakyLLM([ProviderHTTPError(429, retry_after_s=7.0)])
    await limited(inner).complete(REQUEST)
    assert len(delays) == 1
    assert delays[0] >= 7.0


async def test_gives_up_after_max_retries() -> None:
    inner = FlakyLLM([ProviderHTTPError(429)] * 10)
    with pytest.raises(ProviderRetriesExhaustedError, match="gave up after 3 attempts") as info:
        await limited(inner, provider_max_retries=2).complete(REQUEST)
    assert inner.calls == 3
    assert info.value.last.status == 429


async def test_client_errors_are_not_retried() -> None:
    inner = FlakyLLM([ProviderHTTPError(400, "bad request")])
    with pytest.raises(ProviderHTTPError, match="400"):
        await limited(inner).complete(REQUEST)
    assert inner.calls == 1


async def test_timeout_is_retried_once_then_raises() -> None:
    class SlowLLM(FakeLLM):
        calls = 0

        async def complete(self, request: LLMRequest) -> LLMResponse:
            SlowLLM.calls += 1
            await asyncio.sleep(1)
            return await super().complete(request)

    with pytest.raises(ProviderTimeoutError):
        await limited(SlowLLM(), llm_first_chunk_timeout_s=0.01).complete(REQUEST)
    assert SlowLLM.calls == 2


async def test_anthropic_complete_passes_an_explicit_timeout() -> None:
    """S08l measure: the SDK refuses a non-streaming call with a large max_tokens
    unless a timeout is given; complete() must always pass one."""
    pytest.importorskip("anthropic")
    from types import SimpleNamespace

    from app.providers import anthropic_llm

    seen: dict = {}

    class FakeMessages:
        async def create(self, **kwargs):
            seen.update(kwargs)
            return SimpleNamespace(
                content=[SimpleNamespace(type="text", text="{}")],
                model="claude-haiku-5-5",
                usage=SimpleNamespace(
                    input_tokens=1,
                    output_tokens=1,
                    cache_read_input_tokens=0,
                    cache_creation_input_tokens=0,
                ),
                stop_reason="end_turn",
            )

    llm = anthropic_llm.AnthropicLLM("test-key")
    llm.client = SimpleNamespace(messages=FakeMessages())
    await llm.complete(REQUEST)
    assert seen["timeout"] == anthropic_llm.NONSTREAMING_TIMEOUT_S


def test_unknown_providers_reported_at_startup(caplog):
    """S11h: a misspelled provider is one clear log line at startup, not a 500 later."""
    from app.providers.check import report_unknown_providers, unknown_providers

    assert (
        unknown_providers(Settings(llm_provider="simule", tts_provider="fake", stt_provider="fake"))
        == []
    )
    assert (
        unknown_providers(
            Settings(llm_provider="fake", tts_provider="registre", stt_provider="fake")
        )
        == []
    )
    with caplog.at_level("ERROR", logger="griboard.providers"):
        problems = report_unknown_providers(Settings(tts_provider="register"))
    assert len(problems) == 1 and "TTS_PROVIDER='register'" in problems[0]
    assert "TTS_PROVIDER='register' is unknown" in caplog.text


def test_app_startup_checks_providers(monkeypatch, caplog):
    from fastapi.testclient import TestClient

    import app.main as main

    monkeypatch.setattr(main, "get_settings", lambda: Settings(llm_provider="nope"))
    with caplog.at_level("ERROR", logger="griboard.providers"), TestClient(main.app) as client:
        assert client.get("/health").status_code == 200
    assert "LLM_PROVIDER='nope' is unknown" in caplog.text
