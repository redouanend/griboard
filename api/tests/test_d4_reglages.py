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
