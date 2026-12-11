"""R19: the direct orders (the table of cases shared with Vitest) and POST …/ordre."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.generation import orders

CASES = json.loads((Path(__file__).parent / "fixtures" / "ordres.json").read_text("utf-8"))["cas"]


def test_table_is_big_enough():
    assert len(CASES) >= 60
    assert sum(1 for c in CASES if c["ordre"] is None) >= 15
    assert {c["ordre"] for c in CASES if c["ordre"]} == set(orders.NAMES)


@pytest.mark.parametrize("case", CASES, ids=[c["texte"] for c in CASES])
def test_case(case):
    got = orders.match(case["texte"])
    if case["ordre"] is None:
        assert got is None
        return
    want = {"ordre": case["ordre"]}
    if "etape" in case:
        want["etape"] = case["etape"]
    if "valeur" in case:
        want["valeur"] = case["valeur"]
    if "cible" in case:  # R25
        want["cible"] = case["cible"]
    assert got == want


def test_clean():
    assert orders.clean("Euh… Efface-moi le TABLEAU, s'il te plaît !") == "efface moi le tableau"
    assert orders.clean("Vas-y, stp") == ""


def test_summary():
    got = orders.summary(
        [
            {"ordre": "effacer_tableau", "delai_ms": 120},
            {"ordre": "remettre", "delai_ms": 300, "remis_apres_ordre": True},
            {"ordre": "pause"},
        ],
        4,
    )
    assert got["ordres_directs"] == 3
    assert got["interventions_modele"] == 4
    assert got["ordre_delai_ms"] == 210
    assert got["remis_apres_ordre"] == 1
    assert got["ordres_par_nom"]["pause"] == 1


# --- POST /generation/fil/{id}/ordre (simulated models only) ---------------------------------

from tests.test_judge import client, start  # noqa: E402, F401 - fixture


def _order(client, sid: str, texte: str, after: str, **extra) -> dict:  # noqa: F811
    res = client.post(
        f"/generation/fil/{sid}/ordre", json={"texte": texte, "after": after, **extra}
    )
    assert res.status_code == 200, res.text
    return res.json()


def _plan(sid: str) -> list[str]:
    from app.routes.generation import _fil

    return [p.id for p in _fil(sid)[0].header.plan]


def test_route_orders_without_the_model(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})
    plan = _plan(sid)
    erased = _order(client, sid, "Efface le tableau", "s2", tour=1, delai_ms=120)
    assert erased == {"type": "ordre", "ordre": "effacer_tableau"}
    assert _order(client, sid, "recommence l'étape 1", "s2", tour=2)["revenir"] == plan[0]
    assert _order(client, sid, "recommence", "s2", tour=3)["revenir"] == "s2"
    assert _order(client, sid, "étape précédente", "s2", tour=4)["revenir"] == plan[0]
    first = _order(client, sid, "étape précédente", plan[0], tour=5)
    assert first["impossible"] == "On est déjà à la première étape."
    assert _order(client, sid, "recommence l'étape 9", "s2", tour=6)["impossible"].startswith(
        "Il n'y a pas d'étape 9"
    )
    # a step not begun yet: a jump forward, the tutor decides
    assert _order(client, sid, "reprends à l'étape 3", "s2", tour=7) == {"type": "modele"}
    undo = _order(client, sid, "remets", "s2", tour=8, delai_ms=300, remis_apres_ordre=True)
    assert undo["ordre"] == "remettre"
    # an older turn changes nothing
    assert _order(client, sid, "pause", "s2", tour=2)["type"] == "stale"
    # the sentence is read again here: never an order the browser names
    no = client.post(
        f"/generation/fil/{sid}/ordre",
        json={"texte": "Pourquoi tu as effacé l'étape 2 ?", "after": "s2"},
    )
    assert no.status_code == 422
    cost = client.get(f"/generation/fil/{sid}/cout").json()
    assert cost["ordres_directs"] == 7
    assert cost["interventions_modele"] == 0
    assert cost["remis_apres_ordre"] == 1
    assert cost["ordre_delai_ms"] == 210
    assert cost["exchanges"] == 0  # never one of the paid exchanges


def test_route_next_step_cuts_the_step_played(client) -> None:  # noqa: F811
    sid = start(client)
    out = _order(client, sid, "étape suivante", "s1", beat=0, tour=1)
    assert out["ordre"] == "suivante"
    assert out["plan"]["coupe"]["beat"] == 0
    assert len(out["plan"]["coupe"]["step"]["beats"]) == 1
