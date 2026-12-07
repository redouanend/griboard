"""S13v: oral first, showing the board (the browser sends what is drawn: id, type, short text;
the answer gives the ids to show). Simulated model only, no paid call."""

import json

from app.generation.judge import intervene_message, simulated_decision
from tests.test_judge import client  # noqa: F401 - fixture

BOARD = [
    {"id": "t1", "type": "texte", "texte": "Volume d'un cône"},
    {"id": "f1", "type": "formule", "texte": "V = \\frac{1}{3} \\pi r^2 h"},
]


def _decided(text: str, board: list[tuple[str, ...]] | None) -> dict:
    msg = intervene_message(text, statement="s", plan=[], step_title="t", sentence="", board=board)
    return json.loads(simulated_decision(msg))


def test_the_type_of_each_element_is_in_the_message() -> None:
    msg = intervene_message(
        "x",
        statement="s",
        plan=[],
        step_title="t",
        sentence="",
        board=[("f1", "V = B h", "formule")],
    )
    assert "- f1 (formule) : V = B h" in msg


def test_a_question_on_a_formula_on_the_board_is_oral_and_shows_it() -> None:
    board = [(b["id"], b["texte"], b["type"]) for b in BOARD]
    out = _decided("c'est quoi ce h ?", board)
    assert out["forme"] == "orale" and out["montrer"] == ["f1"]
    out = _decided("Pourquoi cette formule ?", board)
    assert out["forme"] == "orale" and out["montrer"] == ["f1"]  # the last formula
    # a calculation asked: on the board, nothing shown
    out = _decided("Tu peux me montrer le calcul ?", board)
    assert out["forme"] == "tableau" and "montrer" not in out
    # nothing on the board: as before
    assert _decided("Pourquoi cette formule ?", None)["forme"] == "tableau"


def test_route_answers_orally_with_the_ids_to_show(client) -> None:  # noqa: F811
    from tests.test_judge import start

    sid = start(client)
    url = f"/generation/fil/{sid}/intervention/flux"
    body = {"after": "s1", "text": "C'est quoi ce h ?", "tableau": BOARD}
    with client.stream("POST", url, json=body) as res:
        lines = [json.loads(x) for x in "".join(res.iter_text()).splitlines() if x.strip()]
    last = lines[-1]
    assert last["type"] == "intervention" and last["forme"] == "orale"
    assert last["montrer"] == ["f1"]
    assert not any(x.get("forme") == "tableau" for x in lines)  # no annex page
