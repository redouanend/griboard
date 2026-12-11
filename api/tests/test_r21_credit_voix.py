"""R21: a voice provider out of credit (HTTP 402 `payment_required` of Speechify, 11/12) is seen
at once: `voix relances` stops at the first credit error (D4, exit code 4: checked here with the
adapter's credit error), a lesson logs one alert line and stops calling the provider (no new
attempt per sentence) while it goes on without that voice; 429/5xx keep their new attempts.
Simulated providers only: no real call."""

import argparse
import logging
from pathlib import Path

import httpx2 as httpx
import pytest

from app.providers._http import _raise_for, is_credit_error
from app.providers.errors import ProviderCreditError, ProviderHTTPError
from app.providers.tts import FakeTTS, TTSRequest, credit_exhausted, mark_credit_out, reset_credit
from app.voice.cli import OUT_OF_CREDIT, relances
from app.voice.lesson import LessonVoice, MemoryTtsJournal, VoiceCache, fingerprint
from tests.test_sv1b import ESTELLE, ROMAIN, Pocket, Speechify, limited

PAYMENT = ProviderCreditError(402, 'speechify: {"type":"payment_required","message":"No credits"}')


class Flaky(Speechify):
    """Fails with the errors given, one per call, then says the sentence."""

    def __init__(self, *errors: Exception) -> None:
        super().__init__()
        self.errors = list(errors)

    async def synthesize(self, request: TTSRequest):
        self.calls.append(request)
        if self.errors:
            raise self.errors.pop(0)
        return await FakeTTS.synthesize(self, request)


@pytest.mark.parametrize(
    ("status", "body", "credit"),
    [
        (402, "", True),
        (402, '{"type":"payment_required"}', True),
        (403, '{"error":"insufficient_credits"}', True),
        (400, "Billing disabled for this project: BILLING_DISABLED", True),
        (429, '{"type":"payment_required"}', False),  # a rate limit keeps its new attempts
        (403, "forbidden", False),
        (500, "payment_required", False),
        (503, "", False),
    ],
)
def test_what_a_credit_error_is(status: int, body: str, credit: bool) -> None:
    assert is_credit_error(status, body) is credit


async def test_a_402_becomes_a_credit_error_never_retried() -> None:
    response = httpx.Response(402, text='{"type":"payment_required"}')
    with pytest.raises(ProviderCreditError) as raised:
        await _raise_for(response, "speechify")
    assert raised.value.status == 402 and not raised.value.retryable
    assert "speechify" in str(raised.value) and not raised.value.skipped
    with pytest.raises(ProviderHTTPError) as other:
        await _raise_for(httpx.Response(429, text="slow down"), "speechify")
    assert not isinstance(other.value, ProviderCreditError) and other.value.retryable


async def test_relances_stop_at_the_first_credit_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    inner = Flaky(PAYMENT)
    args = argparse.Namespace(tuteur="lea", budget=1.0, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: limited(inner)) == OUT_OF_CREDIT == 4
    assert len(inner.calls) == 1  # never the next sentence, never a new attempt
    out = capsys.readouterr().out
    assert "Crédit épuisé chez" in out and "ERREUR" not in out
    # another error (a 503 after its new attempts) stays a sentence in error, the rest goes on
    reset_credit()
    other = Flaky(ProviderHTTPError(503, "down"), ProviderHTTPError(503, "down"))
    again = argparse.Namespace(tuteur="lea", budget=1.0, sortie=tmp_path / "b", simule=True)
    assert await relances(again, tts_for=lambda spec: limited(other)) == 1
    assert len(other.calls) > 2 and "ERREUR" in capsys.readouterr().out


async def test_a_lesson_sees_the_credit_error_once_and_goes_on_without_calling(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    main = Speechify(PAYMENT)
    v = LessonVoice(ROMAIN, limited(main), VoiceCache(tmp_path), MemoryTtsJournal(), "L1", "e7")
    with caplog.at_level(logging.WARNING):
        first = await v.say("On pose x égal à deux.", "s1-0")
        rest = [await v.say(f"Phrase numéro {i}.", f"s1-{i}") for i in range(1, 6)]
    assert first is None and rest == [None] * 5  # the lesson goes on, without this voice
    assert len(main.calls) == 1  # no call (and no new attempt) after the first credit error
    alerts = [r for r in caplog.records if "crédit épuisé chez speechify" in r.getMessage()]
    assert len(alerts) == 1 and alerts[0].levelno == logging.ERROR
    assert "ALERTE" in alerts[0].getMessage()
    assert all("Phrase numéro" not in r.getMessage() for r in caplog.records)  # never the text
    assert [r.outcome for r in v.journal.records] == ["erreur"]  # one line, not one per sentence
    assert credit_exhausted("speechify")
    # the pause over (credit topped up): the provider is called again
    reset_credit("speechify")
    main.error = None
    assert await v.say("Et maintenant ?", "s1-9") is not None and len(main.calls) == 2


async def test_out_of_credit_the_backup_voice_says_the_sentences(tmp_path: Path) -> None:
    main, pocket = Speechify(PAYMENT), Pocket()
    v = LessonVoice(ROMAIN, limited(main), VoiceCache(tmp_path), MemoryTtsJournal(), "L1", "e7")
    v.backup = (ESTELLE, limited(pocket))
    said = [await v.say(f"Phrase {i}.", f"s1-{i}") for i in range(3)]
    assert all(
        s is not None and s.hash == fingerprint(ESTELLE, f"Phrase {i}.") for i, s in enumerate(said)
    )
    assert len(main.calls) == 1 and len(pocket.calls) == 3


async def test_429_and_5xx_keep_their_new_attempts(tmp_path: Path) -> None:
    for error in (ProviderHTTPError(429, "slow down"), ProviderHTTPError(503, "down")):
        main = Flaky(error)
        v = LessonVoice(ROMAIN, limited(main), VoiceCache(tmp_path), MemoryTtsJournal(), "L1", "e7")
        assert await v.say(f"Après {error.status}.", "s1-0") is not None
        assert len(main.calls) == 2 and not credit_exhausted("speechify")


def test_the_pause_ends_by_itself() -> None:
    mark_credit_out("Speechify", PAYMENT, pause_s=60)
    assert credit_exhausted("speechify") and not credit_exhausted("gemini")
    assert not credit_exhausted("speechify", now=10**12)  # long after: called again
