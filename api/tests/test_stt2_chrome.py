"""STT2: the final text taken early in Chrome (the browser's part), measured by `/cout`.

`/cout` → `texte_final`: fin de parole → texte final of the oral interventions (p50 against the
target of 0.8 s) and how the browser decided the text (`fin_texte`: Chrome's final result, the
provisional words taken on our silence, or the final result that came in the grace). And the
default model of Voxtral Realtime (DECISIONS 12/12 7 h 20)."""

from __future__ import annotations

from app.config import Settings
from app.generation import traces
from app.providers.stt_flux import MistralFluxSTT
from tests.test_f1_fluidite import _start
from tests.test_judge import client  # noqa: F401 - fixture


def test_final_text_summary_p50_and_how() -> None:
    interventions = [
        {"temps": {"texte_final": 650, "fin_texte": "anticipe"}},
        {"temps": {"texte_final": 700, "fin_texte": "remplace"}},
        {"temps": {"texte_final": 2400, "fin_texte": "definitif"}},
        {"temps": {"texte_final": 600, "fin_texte": "anticipe"}},
        {"tour": 3},  # typed: no times
    ]
    out = traces.final_text(interventions)
    assert out["n"] == 4 and out["p50_ms"] == 675 and out["p95_ms"] == 2400
    assert out["cible_p50_ms"] == 800 and out["tenu"] is True
    assert out["fin_texte"] == {"anticipe": 2, "remplace": 1, "definitif": 1}
    assert traces.final_text([]) == {
        "n": 0,
        "p50_ms": None,
        "p95_ms": None,
        "cible_p50_ms": 800,
        "tenu": None,
        "fin_texte": {},
    }
    slow = traces.final_text([{"temps": {"texte_final": 1900}}])
    assert slow["tenu"] is False


def test_ms_of_gives_how_the_text_was_decided() -> None:
    ms = traces.ms_of({"temps": {"texte_final": 610, "decision": 1800, "fin_texte": "anticipe"}})
    assert ms["texte_final"] == 610 and ms["fin_texte"] == "anticipe"
    assert "fin_texte" not in traces.ms_of({"temps": {"texte_final": 610}})


def test_the_route_takes_fin_texte_and_cout_gives_the_summary(client) -> None:  # noqa: F811
    with client:
        sid = _start(client)
        url = f"/generation/fil/{sid}/intervention/temps"
        ok = {"texte_final": 640, "fin_texte": "anticipe"}
        assert client.post(url, json=ok).status_code == 204
        bad = {"texte_final": 640, "fin_texte": "devine"}
        assert client.post(url, json=bad).status_code == 422
        cout = client.get(f"/generation/fil/{sid}/cout").json()
    assert cout["texte_final"]["cible_p50_ms"] == 800
    assert set(cout["texte_final"]) >= {"n", "p50_ms", "p95_ms", "tenu", "fin_texte"}


def test_voxtral_realtime_default_model() -> None:
    assert Settings.model_fields["mistral_flux_model"].default == (
        "voxtral-mini-transcribe-realtime-3"
    )
    assert MistralFluxSTT("k").model == "voxtral-mini-transcribe-realtime-3"
