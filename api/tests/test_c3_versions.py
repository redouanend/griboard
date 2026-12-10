"""C3: versions. The plan revision (`lessonRevision`, allocated here at each change of plan or
jump) goes with every step, plan and answer; a step prepared for an older revision is written
again, never sent; a step prepared that relies on elements the student erased is written again
without them (and reused while nothing changes: never paid twice); an answer to an older turn of
the student (`tour`) changes nothing; « annule » after a jump forward gives the plan back.
Scenarios T01, T10, T11, T12, T13 of section 12 (conversational-control document), API side.
Simulated models only."""

from __future__ import annotations

import pytest

from app.generation.prompts import fil_next_message
from tests.test_judge import client, start  # noqa: F401 - fixture


def _session(sid: str):
    from app.routes.generation import _fil

    return _fil(sid)


def _suite(client, sid: str, after: str, **extra) -> dict:  # noqa: F811
    out = client.post(f"/generation/fil/{sid}/suite", json={"after": after, **extra}).json()
    assert out["type"] in ("step", "end"), out
    return out


def test_every_step_carries_the_plan_revision(client) -> None:  # noqa: F811
    sid = start(client)
    out = _suite(client, sid, "s1")
    assert out["revision"] == 0
    state = client.get(f"/generation/fil/{sid}").json()
    assert state["revision"] == 0


def test_a_step_prepared_for_an_older_plan_is_written_again(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    first = _suite(client, sid, "s1")
    assert first["rewritten"] is False
    session.plan_rev += 1  # a change of plan meanwhile (the prepared step is of revision 0)
    again = _suite(client, sid, "s1")
    assert again["rewritten"] is True and again["revision"] == 1
    # the same call again: the step of revision 1 is reused (never paid twice)
    assert _suite(client, sid, "s1")["rewritten"] is False


def test_a_step_relying_on_erased_elements_is_written_again_without_them(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    _suite(client, sid, "s1")
    out = _suite(client, sid, "s1", absents=["s1_eq", "s1_fig"])
    assert out["rewritten"] is True
    assert session.absent == ["s1_eq", "s1_fig"]
    nxt = session.plan_after("s1")
    message = fil_next_message(session, "s1", nxt.id)
    assert "L'élève a effacé du tableau" in message and "`s1_eq`" in message
    # nothing changed since: the step written without them is kept (no second payment)
    assert _suite(client, sid, "s1", absents=["s1_fig", "s1_eq"])["rewritten"] is False


def _hand(client, sid: str, after: str, text: str, **extra) -> dict:  # noqa: F811
    body = {"after": after, "text": text, "beat": 0} | extra
    return client.post(f"/generation/fil/{sid}/intervention", json=body).json()


def test_an_answer_to_an_older_turn_changes_nothing(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    _suite(client, sid, "s1")
    assert _hand(client, sid, "s1", "Pourquoi ?", tour=2)["type"] == "intervention"
    tried = len(session.interventions)
    late = _hand(client, sid, "s1", "explique plutôt le boosting", tour=1)
    assert late == {"type": "stale", "tour": 1, "revision": 0}
    assert len(session.interventions) == tried and session.plan_rev == 0  # no model, no plan
    # an answer prepared from provisional words never takes the turn
    assert _hand(client, sid, "s1", "Hein ?", tour=9, early=True)["type"] == "intervention"
    assert session.turn == 2


def test_t13_the_student_speaks_again_while_the_answer_is_written(client, monkeypatch) -> None:  # noqa: F811
    """T13: « non attends, c'est le signe moins » while the first answer is decided: the first
    one is dropped (no plan rewritten, nothing counted), only the new one is answered."""
    import app.routes.generation as routes

    sid = start(client)
    session, _ = _session(sid)
    _suite(client, sid, "s1")
    real = routes.decide

    async def overtaken(text, **kw):
        found = await real(text, **kw)
        session.turn = 2  # the student's new turn came while this one was decided
        return found

    monkeypatch.setattr(routes, "decide", overtaken)
    out = _hand(client, sid, "s1", "explique plutôt le boosting", tour=1)
    assert out["type"] == "stale" and session.plan_rev == 0 and not session.interventions
    monkeypatch.setattr(routes, "decide", real)
    out = _hand(client, sid, "s1", "non attends, c'est le signe moins", tour=2)
    assert out["type"] == "intervention" and out["tour"] == 2


def test_the_stream_drops_an_older_turn_before_any_model(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    _suite(client, sid, "s1")
    session.turn = 4
    body = {"after": "s1", "text": "Pourquoi ?", "beat": 0, "tour": 3}
    with client.stream("POST", f"/generation/fil/{sid}/intervention/flux", json=body) as res:
        lines = [line for line in res.iter_lines() if line]
    assert len(lines) == 1 and '"stale"' in lines[0] and not session.interventions


def test_t01_back_to_step_1_keeps_the_plan_and_the_prepared_step(client) -> None:  # noqa: F811
    """T01: step 3, « recommence à l'étape 1 »: the browser goes back (its queue and question
    dropped); the plan revision does not change, the steps written are reused (not paid again)."""
    sid = start(client)
    session, _ = _session(sid)
    for after in ("s1", "s2"):
        _suite(client, sid, after)
    plan = [p.id for p in session.header.plan]
    if len(plan) < 3:
        pytest.skip("plan too short")
    written = dict(session.written)
    out = _hand(
        client,
        sid,
        plan[2] if plan[2] in session.ids() else plan[1],
        "recommence à l'étape 1",
        tour=1,
    )
    assert out["revenir"] == plan[0] and out["plan"] is None and out["revision"] == 0
    assert all(session.written.get(k) is w for k, w in written.items())


def test_t10_back_to_step_2_and_slower(client) -> None:  # noqa: F811
    """T10: « reviens à la deux et parle moins vite »: back to step 2, same plan revision (the
    browser drops its old queue by its own turn), the speed is the browser's."""
    sid = start(client)
    session, _ = _session(sid)
    for after in ("s1", "s2"):
        _suite(client, sid, after)
    plan = [p.id for p in session.header.plan]
    out = _hand(client, sid, session.ids()[-1], "reviens à l'étape 2 et parle moins vite", tour=1)
    assert out["revenir"] == plan[1] and out["revision"] == 0 and out["tour"] == 1


def test_undo_after_a_jump_forward_gives_the_plan_back(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    _suite(client, sid, "s1")
    plan = list(session.header.plan)
    if len(plan) < 4:
        pytest.skip("plan too short")
    out = _hand(client, sid, "s1", "va à l'étape 3", tour=1)
    jump = out["plan"]["saut"]
    assert jump["de"] == "s1" and jump["avant"] == [p.title for p in plan[1:]]
    assert out["plan"]["revision"] == 1 and out["revision"] == 1
    back = client.post(
        f"/generation/fil/{sid}/plan/retour", json={"after": jump["de"], "titres": jump["avant"]}
    ).json()
    assert back["type"] == "plan" and back["revision"] == 2
    titles = [p["title"] for p in back["plan"]]
    assert titles[: len(plan)] == [p.title for p in plan[:1]] + jump["avant"][: len(plan) - 1]
    nxt = _suite(client, sid, "s1")
    assert nxt["revision"] == 2 and nxt["step"]["id"] == back["plan"][1]["id"]


def test_undo_of_a_jump_forgets_the_steps_played_since(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    _suite(client, sid, "s1")
    if len(session.header.plan) < 4:
        pytest.skip("plan too short")
    out = _hand(client, sid, "s1", "va à l'étape 3", tour=1)
    new_next = _suite(client, sid, "s1")["step"]["id"]
    _suite(client, sid, new_next)  # the step jumped to is played
    assert session.ids()[-1] == new_next
    jump = out["plan"]["saut"]
    client.post(f"/generation/fil/{sid}/plan/retour", json={"after": "s1", "titres": jump["avant"]})
    assert session.ids()[-1] == "s1" and session.plan_rev == 2


def test_t11_moving_on_while_a_question_awaits_counts_no_answer(client) -> None:  # noqa: F811
    """T11: QCM awaited, « passe à la suite »: the question is left with no answer recorded
    (no fictitious success): nothing is judged, the exchanges are not those of an answer."""
    sid = start(client)
    session, _ = _session(sid)
    for after in ("s1", "s2"):
        _suite(client, sid, after)
    etat = {"question": "Quelle est la bonne réponse ?"}
    out = _hand(client, sid, session.ids()[-1], "passe à la suite", tour=1, etat=etat)
    assert out["type"] == "intervention"
    assert not any(e.kind == "reponse" for e in session.events)
