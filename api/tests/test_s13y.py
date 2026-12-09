"""S13y: the interventions cancelled (the student went on speaking: the answer prepared from
provisional words is thrown away) do not count in the student's exchanges; guards of their own;
the mini-step of a thrown answer is cancelled. Simulated model only, no paid call."""

import json

from app.generation import judge
from app.routes import generation
from tests.test_judge import client, start  # noqa: F401 - fixture


def _ask(client, sid: str, text: str, early: bool = False) -> dict:  # noqa: F811
    url = f"/generation/fil/{sid}/intervention/flux"
    body = {"after": "s1", "text": text, "early": early}
    with client.stream("POST", url, json=body) as res:
        lines = [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]
    return lines[-1]


def test_a_thrown_answer_is_not_an_exchange_and_is_in_the_cost_journal(client) -> None:  # noqa: F811
    sid = start(client)
    session, generator = generation._fil(sid)
    assert _ask(client, sid, "C'est quoi ce h ?", early=True)["type"] == "intervention"
    assert (session.exchanges, session.intervention_calls) == (1, 1)
    out = client.post(f"/generation/fil/{sid}/intervention/jetee").json()
    assert out["exchanges"] == 0 and session.exchanges == 0
    assert (session.cancelled, session.intervention_calls) == (1, 1)
    assert any(r.outcome == "annule" and "jetée" in r.attempt for r in generator.records)
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["interventions_cancelled"] == 1 and cost["intervention_calls"] == 1
    # the answer asked for good counts, once
    assert _ask(client, sid, "C'est quoi ce h dans la formule ?")["exchanges"] == 1


def test_a_thrown_answer_cancels_the_mini_step_it_started(client) -> None:  # noqa: F811
    sid = start(client)
    last = _ask(client, sid, "Tu peux me montrer le calcul ?", early=True)
    assert last["forme"] == "tableau"
    out = client.post(f"/generation/fil/{sid}/intervention/jetee").json()
    assert "cancelled" in out and out["exchanges"] == 0
    assert sid not in generation._MINIS  # nothing goes on being written (nor paid)


def test_no_more_is_prepared_after_three_thrown_in_a_row(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = generation._fil(sid)
    for _ in range(generation.CANCELLED_PER_QUESTION):
        assert _ask(client, sid, "Pourquoi le", early=True)["type"] == "intervention"
        client.post(f"/generation/fil/{sid}/intervention/jetee")
    assert session.exchanges == 0
    calls = session.intervention_calls
    assert _ask(client, sid, "Pourquoi le cône", early=True) == {"type": "refus"}
    assert session.intervention_calls == calls  # nothing started
    # the final words are always answered, and the guard starts again
    assert _ask(client, sid, "Pourquoi le cône ?")["type"] == "intervention"
    assert session.cancelled_run == 0 and session.exchanges == 1


def test_sixty_intervention_calls_a_lesson_at_most(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = generation._fil(sid)
    session.intervention_calls = generation.INTERVENTION_CALLS_MAX
    assert _ask(client, sid, "Pourquoi le cône ?")["type"] == "plafond"
    assert session.exchanges == 0


def test_the_answer_starts_with_information_without_a_list_of_words() -> None:
    # I2: no cached reaction any more: the principle, never a list of forbidden openings (S12)
    assert "Commence par une information utile" in judge.INTERVENE_SYSTEM
    assert "Bonne question" not in judge.INTERVENE_SYSTEM
