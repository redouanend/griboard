"""R6: the step cut in the same notion (DECISIONS 10/12 9 h 31), the start of a long course
measured (point 47), right diagrams (point 49). Everything simulated (no paid API)."""

from __future__ import annotations

import json

import pytest

from app.generation.judge import INTERVENE_SYSTEM, _Decided, skips
from tests.test_judge import client, start  # noqa: F401 - fixture

# --- 1. the step cut in the same notion ----------------------------------------------------------


def _decided(**more) -> _Decided:
    base = {
        "intentions": ["demande_action"],
        "reponse": "repondre",
        "reprise": "auto",
        "forme": "orale",
        "dit": "D'accord, on passe à la suite.",
        "inutile": True,
    }
    return _Decided.model_validate(base | more)


def test_the_decision_carries_the_sign_of_a_useless_step() -> None:
    assert "`inutile`" in INTERVENE_SYSTEM and '"inutile": false' in INTERVENE_SYSTEM
    assert skips(_decided())
    assert skips(_decided(reprise="replanifier", plan=["Bilan", "Exercice"]))
    assert skips(_decided(reponse="taire", dit=""))  # « on avance » said alone


@pytest.mark.parametrize(
    "more",
    [
        {"inutile": False},
        {"actions": ["repeter"]},  # « refais »
        {"actions": ["ralentir"]},  # « plus lentement »
        {"forme": "tableau", "geste": "ecrire", "ecrire": "Un exemple chiffré."},  # « un exemple »
        {"forme": "autrement"},
        {"reprise": "attendre"},
        {"reprise": "hold", "actions": ["pause"]},
    ],
)
def test_going_back_over_the_step_never_cuts_it(more: dict) -> None:
    assert not skips(_decided(**more))


def _playing_step_of_several_beats(client, sid: str, skip: int = 0) -> str:  # noqa: F811
    after = "s1"
    for _ in range(6):
        out = client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
        assert out["type"] == "step"
        after = out["step"]["id"]
        # R7: middle steps ask a question in « Je participe »: a cut drops it (cut_step)
        last = out["plan"][-1]["id"] if out.get("plan") else None
        if len(out["step"]["beats"]) > 2 and after != last:
            if skip == 0:
                return after
            skip -= 1
    pytest.skip("no explain step of several beats in the simulated lesson")


def test_i_understood_skip_cuts_the_step_at_the_end_of_the_sentence(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    after = _playing_step_of_several_beats(client, sid)
    beats = len(session.find_step(after).beats) if session.find_step(after) else 0
    plan_before = [p.id for p in session.header.plan]
    body = {"after": after, "text": "C'est bon j'ai compris, passe", "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["decision"]["reprise"] == "auto"
    cut = out["plan"]["coupe"]
    assert cut["beat"] == 0 and cut["step"]["id"] == after and len(cut["step"]["beats"]) == 1
    assert len(session.steps[-1].beats) == 1 < beats  # the API's board is the cut one
    # same notion: same plan, same title, nothing struck
    assert [p["id"] for p in out["plan"]["plan"]] == plan_before
    assert "titre" not in out["plan"] and out["plan"]["struck"] == []
    # the step after it is written again, told the step was cut
    from app.generation.prompts import fil_next_message

    nxt = session.plan_after(after)
    assert nxt is not None
    message = fil_next_message(session, after, nxt.id)
    assert "s'est arrêtée à la fin de la phrase" in message
    # the elements of the beats cut away are named: the next step never shows them
    assert "Pas au tableau" in message and "`t_guess`" in message


def test_the_lesson_goes_on_after_a_step_cut(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    after = _playing_step_of_several_beats(client, sid, skip=1)
    nxt = session.plan_after(after)
    assert nxt is not None
    body = {"after": after, "text": "on avance", "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["plan"]["coupe"]["beat"] == 0
    got = client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
    assert got["type"] == "step", got
    assert got["step"]["id"] == nxt.id  # the plan goes on where it was


@pytest.mark.parametrize("text", ["Tu peux aller plus lentement", "Refais ça autrement"])
def test_slower_or_again_never_cuts_the_step(client, text: str) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    after = _playing_step_of_several_beats(client, sid)
    beats = len(session.find_step(after).beats)
    body = {"after": after, "text": text, "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["type"] == "intervention"
    assert not (out.get("plan") or {}).get("coupe")
    assert out["decision"]["reprise"] != "replanifier"
    assert session.skipped is None
    if "lentement" in text:  # « refais » is a mini-step: the rest of the step comes after it
        step = session.find_step(after)
        assert step is not None and len(step.beats) == beats  # the sentence ends, nothing cut


def test_a_skip_inside_a_replan_of_the_same_notion_cuts_too(client) -> None:  # noqa: F811
    import asyncio

    from app.routes.generation import _fil

    sid = start(client)
    session, generator = _fil(sid)
    after = _playing_step_of_several_beats(client, sid)
    assert generator.playing(session, after)
    titles = ["La suite directe", "Bilan"]
    out = asyncio.run(generator.replan(session, after, titles, cut=1, skip=True))
    assert out is not None and "titre" not in out
    assert out["coupe"]["beat"] == 1 and len(session.steps[-1].beats) == 2
    json.dumps(out)  # sent as is to the browser


# --- 2. the start of a notion of a long course, measured (47) ------------------------------------


def _stages(caplog) -> dict[str, float]:
    import re

    out: dict[str, float] = {}
    for r in caplog.records:
        m = re.match(r"start \w+: (.+?) at ([\d.]+) s", r.getMessage())
        if m:
            out.setdefault(m[1], float(m[2]))
    return out


READ_S = 1.5  # the reading of the pages of the notion, slowed down (simulated model)


def test_the_start_of_a_notion_of_a_long_course_waits_only_for_the_reading(
    client,  # noqa: F811
    monkeypatch,
    caplog,
) -> None:
    import asyncio
    import logging
    import time

    import app.routes.entree as route
    from app.config import get_settings
    from tests.test_d1_documents import COURSE
    from tests.test_s09 import _start, _upload, pdf_with_text
    from tests.test_s09b import scripted

    monkeypatch.setenv("LECTURE_TEXTE_BRUT", "false")  # R11: the reading by the model measured
    get_settings.cache_clear()
    from tests.test_s09c import blocks_answer

    blocks = [{"kind": "cours", "title": "Bagging", "start": "Ensemble learning Bagging"}]
    reader, _, _ = scripted([blocks_answer(blocks)])
    real = reader.read

    async def slow(*a, **k):
        await asyncio.sleep(READ_S)
        return await real(*a, **k)

    monkeypatch.setattr(reader, "read", slow)
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    demande = "c'est quoi le bagging ?"
    with client, caplog.at_level(logging.INFO, logger="app"):
        from app.warm import warm_sync

        warm_sync()  # what the lifespan does at startup (in a thread)
        body = _upload(client, pdf_with_text(COURSE), "cm3.pdf", attendre="false", demande=demande)
        lecture = body.json()["id"]
        # the page asks whether a choice comes first: a notion named is never a choice, it is
        # told at once (before R6: the whole reading was waited for here, then the lesson asked)
        t0 = time.monotonic()
        state = client.get(f"/entree/{lecture}?attendre=1").json()
        assert time.monotonic() - t0 < 0.5 and state["notion"] == "bagging"
        events = _start(client, lecture=lecture, demande=demande)
        assert events[-1]["status"] == "valide", events[-1]
        stages = _stages(caplog)
    # timed from the click (the file received)
    # D4: 1.5 s of slack (was 0.6 s): on a loaded machine (sessions in parallel, CI) the event
    # loop lags by a second; a real regression (the reading waited in series) is beyond 10 s
    slack = 1.5
    assert stages["demande"] < 0.5, stages
    assert READ_S <= stages["lecture"] < READ_S + slack, stages
    # the hello is said while the pages are read, never after
    assert stages["1re voix"] < stages["lecture"], stages
    # after the reading, nothing waits in series: the check runs beside the plan
    assert stages["1re étape"] - stages["lecture"] < slack, stages
    assert stages["vérification"] <= stages["1re étape"] + 0.1, stages


def test_the_fonts_are_loaded_at_startup_never_by_the_first_lesson() -> None:
    from app.scenario import handmath, metrics
    from app.warm import warm_sync

    warm_sync()
    assert metrics._fonts.cache_info().currsize >= 2
    assert handmath.hand_glyphs.cache_info().currsize == 1
    import time

    t0 = time.monotonic()
    metrics._fonts(True, None)
    handmath.hand_glyphs()
    assert time.monotonic() - t0 < 0.05


# --- 4. right diagrams (49) ----------------------------------------------------------------------


def test_diagrams_show_the_real_order_outside_the_base_prompt() -> None:
    from app.generation import prompts
    from app.generation.prompts import FIL_DIAGRAM, LessonRequest, fil_start_message, system_prompt

    assert "chaîne" in FIL_DIAGRAM and "parallèles" in FIL_DIAGRAM and "boosting" in FIL_DIAGRAM
    assert FIL_DIAGRAM not in system_prompt()  # the base prompt is unchanged
    req = LessonRequest("C'est quoi le boosting ?", "notion")
    assert FIL_DIAGRAM in fil_start_message(req, "interactif")
    assert len(FIL_DIAGRAM) < 500  # a short rule (≈ 90 tokens)
    assert callable(prompts.fil_next_message)
