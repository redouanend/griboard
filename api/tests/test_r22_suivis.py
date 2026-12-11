"""R22: follow-ups of T4, R21 and B3 (DECISIONS 11/12, 12 h 45).
T4: a `duplicate` or `axes` refusal that comes back after the new request to the model is
left out by the code (the second occurrence, the bare graph), logged. Scripted models only."""

import copy

import pytest

from app.generation.fil import FilGenerator, FilSession
from app.providers.simulated import ScriptedLLM
from app.scenario.check import validate_header
from app.scenario.drop import keep_without, targets
from app.scenario.report import Problem
from app.scenario.validate import validate_step
from tests.test_b0b_temps import env  # noqa: F401 (the fixture)
from tests.test_b0c_paiement import client as paying  # noqa: F401 (the fixture)
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_r5_mise_en_page import RAW
from tests.test_t4_zones import _axes, lesson, text

WORDS = "La dérivée mesure la pente de la tangente."


def _context(raw: dict):
    header = validate_header(raw["header"])
    return header, raw["steps"][0]


def test_t4_targets_only_as_a_last_resort():
    step = lesson([[text("a", WORDS), text("b", WORDS, aside=True)]])["steps"][0]
    dup = Problem("duplicate", "s1", "beats[0]", ("b", "a"), "twice")
    assert targets(step, [dup]) is None  # first: asked to the model
    why: dict[str, str] = {}
    assert targets(step, [dup], t4=True, why=why) == ["b"]  # the second occurrence
    assert why == {"b": "duplicate"}


def test_the_second_occurrence_is_left_out_and_told():
    raw = lesson([[text("a", WORDS), text("b", WORDS, aside=True)]])
    header, step = _context(raw)
    report = validate_step(step, header, [])
    assert [e.type for e in report.errors] == ["duplicate"]
    assert keep_without(step, header, [], report) is None  # not before the new request
    kept = keep_without(step, header, [], report, t4=True)
    assert kept is not None and kept.report.ok
    assert kept.dropped == ["b"]
    assert kept.lines() == ["'b' left out (duplicate)"]
    ids = [a.el.id for b in kept.report.step.beats for a in b.do if getattr(a, "el", None)]
    assert ids == ["a"]


def test_a_bare_graph_is_left_out_with_what_hangs_on_it():
    fig = _axes(ticks=False)
    fig["items"].append({"type": "point", "id": "p", "on": "ax", "x": 1, "y": 1})
    fig["items"].append({"type": "circle", "id": "c", "cx": 380, "cy": 30, "r": 10})
    raw = lesson([[text("a"), {"do": "draw", "el": fig}]])
    header, step = _context(raw)
    report = validate_step(step, header, [])
    assert [e.type for e in report.errors] == ["axes"]
    kept = keep_without(copy.deepcopy(step), header, [], report, t4=True)
    assert kept is not None and kept.report.ok
    assert kept.dropped[:2] == ["ax", "p"]
    assert "'ax' left out (axes)" in kept.lines()


# --- in the lesson: one new request, then left out ------------------------------------------


def _with_duplicate() -> dict:
    step = copy.deepcopy(RAW["steps"][1])
    again = {"type": "text", "id": "t_again", "text": WORDS, "aside": True}
    step["beats"][0]["do"].append(
        {"do": "draw", "el": {"type": "text", "id": "t_w", "text": WORDS}}
    )
    step["beats"][1]["do"].append({"do": "draw", "el": again})
    return step


@pytest.mark.parametrize("times", [2, 3])
async def test_a_duplicate_asked_again_then_left_out(times):
    header, steps = RAW["header"], RAW["steps"]
    wrong = _with_duplicate()
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]})] + [dumps({"step": wrong})] * times
    )
    backup = ScriptedLLM(replies=[dumps({"step": steps[1]})] * 2)
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST, mode="expose")
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2"
    s2 = [r for r in g.records if r.step == "s2"]
    # the first answer refused (asked again), the second kept without the second occurrence
    assert [r.outcome for r in s2] == ["invalide", "valide"]
    assert s2[0].error_types == "duplicate"
    assert s2[-1].dropped == ["'t_again' left out (duplicate)"]
    assert not backup.requests
    assert "s2: 't_again' left out (duplicate)" in g.summary(session)["dropped_items"]


# --- R21 follow-up: the `/admin` tile « Crédit épuisé » ---------------------------------------


def test_credit_alerts_while_the_pause_runs():
    import time

    from app.providers.errors import ProviderCreditError
    from app.providers.tts import credit_alerts, mark_credit_out, reset_credit

    reset_credit()
    try:
        assert credit_alerts() == []  # all is well: nothing
        mark_credit_out("Gemini", ProviderCreditError(402, "no credit"), pause_s=600)
        alerts = credit_alerts()
        assert [a["fournisseur"] for a in alerts] == ["gemini"]
        assert alerts[0]["refus"].endswith("+00:00")  # the time of the refusal, UTC
        assert credit_alerts(now=time.monotonic() + 601) == []  # the pause is over
    finally:
        reset_credit()


def test_admin_board_shows_the_credit_out(env, paying):  # noqa: F811
    from app.config import get_settings
    from app.providers.errors import ProviderCreditError
    from app.providers.tts import mark_credit_out, reset_credit
    from tests.test_b0b_temps import google

    env.setenv("ADMIN_EMAILS", "eleve@exemple.fr")
    get_settings.cache_clear()
    google(paying)
    reset_credit()
    try:
        assert paying.get("/admin/tableau").json()["credit_epuise"] == []
        mark_credit_out("speechify", ProviderCreditError(402, "no credit"))
        tile = paying.get("/admin/tableau").json()["credit_epuise"]
        assert [t["fournisseur"] for t in tile] == ["speechify"] and tile[0]["refus"]
    finally:
        reset_credit()
