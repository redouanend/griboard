"""D4 (DECISIONS 11/12 03 h 35): small settings.

- A lesson started on a slow database is checked just after its start (B0e): the CGU of this
  version not accepted stop it with the code `cgu` (the site then opens « Les CGU ont changé »
  and starts the lesson again after « J'accepte »).
- The escalation alert of /admin (P1) is a setting, ALERTE_ESCALADE_POURCENT (12 by default).
"""

from __future__ import annotations

import time

import app.routes.temps as temps_routes
from app.config import Settings, get_settings
from app.routes.admin import escalation_alert
from tests.test_b0b_temps import edit_student
from tests.test_b0e_legal import client, env, google  # noqa: F401 - fixtures
from tests.test_d3_cgu import OLD


def test_a_late_check_stops_a_lesson_for_the_cgu(client, monkeypatch) -> None:  # noqa: F811
    google(client)
    edit_student(client, terms_version=OLD)
    monkeypatch.setattr(temps_routes, "START_DB_WAIT_S", 0.0)  # every read is « too slow »
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 200 and '"controle": "differe"' in r.text
    lesson = r.text.split('"id": "', 1)[1].split('"', 1)[0]
    for _ in range(50):
        state = client.get(f"/temps/lecon/{lesson}/controle").json()
        if state["pret"]:
            break
        time.sleep(0.05)
    assert state["arret"]["code"] == "cgu" and "CGU" in state["arret"]["detail"]


def test_the_escalation_alert_is_a_setting(monkeypatch) -> None:
    assert Settings().alerte_escalade_pourcent == 12
    assert escalation_alert(Settings()) == 0.12
    monkeypatch.setenv("ALERTE_ESCALADE_POURCENT", "20")
    get_settings.cache_clear()
    try:
        assert escalation_alert() == 0.2
    finally:
        monkeypatch.delenv("ALERTE_ESCALADE_POURCENT")
        get_settings.cache_clear()


def test_the_env_example_names_the_setting() -> None:
    from pathlib import Path

    example = Path(__file__).resolve().parents[2] / ".env.example"
    assert "ALERTE_ESCALADE_POURCENT=12" in example.read_text(encoding="utf-8").splitlines()


# --- `voix relances`: the provider's credit spent (HTTP 402) ----------------------------------


class _NoCreditTTS:
    """A simulated provider whose credit is spent after `ok` phrases (or another failure)."""

    def __init__(self, error: Exception, ok: int = 0) -> None:
        from tests.test_s11d import CountingTTS

        self.inner, self.error, self.ok = CountingTTS(), error, ok
        self.calls = 0

    def wrapped(self):
        from tests.test_s11d import limited

        outer = self

        class Failing(type(self.inner)):
            async def synthesize(self, request):
                outer.calls += 1
                if outer.calls > outer.ok:
                    raise outer.error
                return await super().synthesize(request)

        return limited(Failing())


async def test_relances_stop_at_once_when_the_credit_is_spent(tmp_path, capsys) -> None:
    import argparse

    from app.providers.errors import ProviderHTTPError
    from app.voice.cli import OUT_OF_CREDIT, relances

    error = ProviderHTTPError(402, 'speechify: {"type":"payment_required"}')
    tts = _NoCreditTTS(error, ok=2)
    one = tts.wrapped()  # one provider for every voice
    args = argparse.Namespace(tuteur="", budget=10.0, sortie=tmp_path, simule=True)
    assert await relances(args, tts_for=lambda spec: one) == OUT_OF_CREDIT == 4
    assert tts.calls == 3  # two phrases said, the third refused: never the remaining ones
    out = capsys.readouterr().out
    assert "Crédit épuisé chez" in out and ": arrêt" in out


async def test_relances_see_payment_required_without_402(tmp_path) -> None:
    import argparse

    from app.providers.errors import ProviderHTTPError
    from app.voice.cli import OUT_OF_CREDIT, out_of_credit, relances

    assert out_of_credit(ProviderHTTPError(400, "speechify: payment_required"))
    assert not out_of_credit(ProviderHTTPError(500, "speechify: oops"))
    assert not out_of_credit(None)
    tts = _NoCreditTTS(ProviderHTTPError(403, 'speechify: {"type":"payment_required"}'))
    args = argparse.Namespace(tuteur="lea", budget=10.0, sortie=tmp_path, simule=True)
    one = tts.wrapped()
    assert await relances(args, tts_for=lambda spec: one) == OUT_OF_CREDIT
    assert tts.calls == 1


async def test_relances_go_on_after_another_error(tmp_path) -> None:
    import argparse

    from app.providers.errors import ProviderHTTPError
    from app.voice.cli import relances
    from app.voice.tutors import get_tutors

    tts = _NoCreditTTS(ProviderHTTPError(400, "speechify: bad request"))
    args = argparse.Namespace(tuteur="lea", budget=10.0, sortie=tmp_path, simule=True)
    one = tts.wrapped()
    assert await relances(args, tts_for=lambda spec: one) == 1  # as before
    assert (
        tts.calls == len(get_tutors().tutors["lea"].keys()) + 2
    )  # every phrase tried (SV3: + greeting)
