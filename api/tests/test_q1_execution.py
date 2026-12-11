"""Q1 (« exécuter »): the edge cases of the direct orders carried out with the API."""

from tests.test_judge import client, start  # noqa: F401 - fixture


def _order(client, sid, texte, after, tour):  # noqa: F811
    body = {"texte": texte, "after": after, "tour": tour}
    return client.post(f"/generation/fil/{sid}/ordre", json=body).json()


def test_back_from_step_1_and_two_orders_in_a_row(client) -> None:  # noqa: F811
    sid = start(client)
    client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"})
    # back from the first step: said impossible, nothing moved
    out = _order(client, sid, "reviens à l'étape précédente", "s1", 1)
    assert out["impossible"] == "On est déjà à la première étape." and "revenir" not in out
    # « recommence l'étape » at step 1: the same step, from its start
    assert _order(client, sid, "recommence l'étape", "s1", 2)["revenir"] == "s1"
    # two orders in a row: both carried out in turn; an older turn arriving late changes nothing
    assert _order(client, sid, "efface le tableau", "s1", 4)["ordre"] == "effacer_tableau"
    assert _order(client, sid, "remets", "s1", 5)["ordre"] == "remettre"
    assert _order(client, sid, "efface le tableau", "s1", 3)["type"] == "stale"
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert [o["ordre"] for o in cost["ordres"]] == [
        "precedente",
        "etape",
        "effacer_tableau",
        "remettre",
    ]
    assert cost["ordres"][0]["impossible"] is True and cost["ordres"][1]["revenir"] == "s1"
