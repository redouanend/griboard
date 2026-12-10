"""S13zb: the plan follows what the student wants. An intervention showing that the student
wanted something else rewrites the rest of the plan: the useless lines of the « Au programme »
are struck, the new ones written under them, at the start of the next step. Simulated models
only: no paid call."""

import json

from app.generation.judge import intervene_message, read_decided, simulated_decision
from app.scenario.models import Strike
from tests.test_judge import STATEMENT, client, start  # noqa: F401 - fixture


def test_the_simulated_model_rewrites_the_plan_on_a_wish() -> None:
    message = intervene_message(
        "Non, je veux à partir de Up",
        statement=STATEMENT,
        plan=["La somme"],
        step_title="La somme",
        sentence="On part de U0.",
    )
    out = read_decided(simulated_decision(message))
    assert out is not None and out.reprise == "replanifier" and out.forme == "orale"
    assert out.plan and "UP" in out.plan[0]
    assert "je change la suite du programme" in out.dit


def test_strike_takes_list_items() -> None:
    act = Strike.model_validate({"do": "strike", "ids": ["g_prog"], "items": [1, 2]})
    assert act.items == [1, 2]


def test_route_strikes_the_useless_lines_and_writes_the_new_ones(client) -> None:  # noqa: F811
    sid = start(client)
    first = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    old = [p["id"] for p in first["plan"]]
    out = client.post(
        f"/generation/fil/{sid}/intervention",
        json={"after": "s1", "text": "Non, je veux à partir de Up"},
    ).json()
    assert out["suite"] == "reecrire" and out["plan"] is not None
    plan = [p["id"] for p in out["plan"]["plan"]]
    assert plan[0] == "s1" and len(plan) == 4  # s1, then the 3 new steps
    assert not set(plan[1:]) & set(old)  # R2: new ids, never those of the old plan
    struck = out["plan"]["struck"]
    assert struck == [{"id": "g_prog", "items": list(range(1, len(old)))}]
    assert client.get(f"/generation/fil/{sid}/cout").json()["discarded"] == 1
    # the next step is the first new one; it starts with the beat that changes the plan
    nxt = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    assert nxt["type"] == "step" and nxt["step"]["id"] == plan[1], nxt.get("reason")
    first_beat = nxt["step"]["beats"][0]
    acts = {a["do"]: a for a in first_beat["do"]}
    assert acts["strike"]["ids"] == ["g_prog"] and acts["strike"]["items"] == struck[0]["items"]
    assert acts["draw"]["el"]["id"] == "g_prog2" and acts["draw"]["el"]["aside"] is True
    assert acts["draw"]["el"]["items"][0].startswith("La somme à partir de")
    # the lesson goes on: the step after it is written too (the strike of the player's list,
    # unknown to the API, never refuses the later steps)
    after = client.post(f"/generation/fil/{sid}/suite", json={"after": plan[1]}).json()
    assert after["type"] == "step" and after["step"]["id"] == plan[2], json.dumps(after)[:300]


def test_another_notion_rewrites_the_plan_and_the_title_of_the_board(client) -> None:  # noqa: F811
    """B0g (DECISIONS 10/12 00 h 55): « explique plutôt le boosting » in the middle of a lesson
    on bagging: same board, the rest rewritten, the title of the board updated (the lesson and
    « Mes tableaux » read it from `plan.titre` and from the header)."""
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    out = client.post(
        f"/generation/fil/{sid}/intervention",
        json={"after": "s1", "text": "C'est bon j'ai compris, explique plutôt le boosting"},
    ).json()
    assert out["suite"] == "reecrire" and out["plan"]["titre"] == "Le boosting"
    assert out["decision"]["reprise"] == "replanifier"
    state = client.get(f"/generation/fil/{sid}").json()
    assert state["header"]["title"] == "Le boosting"
    # a wish without another notion keeps the title
    again = client.post(
        f"/generation/fil/{sid}/intervention",
        json={"after": "s1", "text": "Non, je veux à partir de Up"},
    ).json()
    assert "titre" not in again["plan"]
    assert client.get(f"/generation/fil/{sid}").json()["header"]["title"] == "Le boosting"
