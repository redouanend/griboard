"""D3 (DECISIONS 11/12 02 h 15): the CGU version 3 everywhere.

A lesson (POST /generation/fil) and the page « Mon examen » (POST /examen, /examen/preparer)
are refused (409, code `cgu`) to a signed-in account that has not accepted this version; once
« J'accepte » (POST /compte/cgu), they go through. No minute is taken by a refused start. The
CGV are never asked again.
"""

from __future__ import annotations

from app.legal import TERMS_VERSION, terms_accepted
from tests.test_b0b_temps import csrf, edit_student, me
from tests.test_b0e_legal import client, env, google  # noqa: F401 - fixtures

OLD = "2026-12-10"  # accepted before D2


def test_only_this_version_counts() -> None:
    assert terms_accepted(TERMS_VERSION)
    assert not terms_accepted(OLD) and not terms_accepted(None) and not terms_accepted("")


def test_a_lesson_waits_for_the_new_cgu(client) -> None:  # noqa: F811
    google(client)
    edit_student(client, terms_version=OLD)
    used = me(client).week_used
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 409 and r.json()["code"] == "cgu"
    assert "CGU" in r.json()["detail"]
    assert me(client).week_used == used  # refused before any minute taken
    ok = client.post("/compte/cgu", json={"version": TERMS_VERSION}, headers=csrf(client))
    assert ok.status_code == 200
    assert client.post("/generation/fil", json={"statement": "Calcule 2 + 2."}).status_code == 200


def test_the_exam_page_waits_for_the_new_cgu(client) -> None:  # noqa: F811
    google(client)
    edit_student(client, terms_version=OLD)
    r = client.post("/examen", json={"demande": "mon examen de maths sur les dérivées"})
    assert r.status_code == 409 and r.json()["code"] == "cgu"
    prep = client.post("/examen/preparer", json={"lecture": "x" * 12, "notions": ["Dérivée"]})
    assert prep.status_code == 409 and prep.json()["code"] == "cgu"
    client.post("/compte/cgu", json={"version": TERMS_VERSION}, headers=csrf(client))
    r = client.post("/examen", json={"demande": "mon examen de maths sur les dérivées"})
    assert r.status_code != 409  # past the CGU (the simulated model finds no notion here)
    assert (
        client.post(
            "/examen/preparer", json={"lecture": "x" * 12, "notions": ["Dérivée"]}
        ).status_code
        != 409
    )


def test_without_an_account_the_refusal_stays_the_account_one(client) -> None:  # noqa: F811
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 401 and r.json()["code"] == "compte"
    assert client.post("/examen", json={"demande": "examen"}).status_code == 401


def test_the_cgv_are_never_asked_again(client) -> None:  # noqa: F811
    google(client)
    edit_student(client, sales_terms_version=OLD)  # an old purchase: the lesson starts anyway
    assert client.post("/generation/fil", json={"statement": "Calcule 2 + 2."}).status_code == 200
    assert "cgv_a_accepter" not in client.get("/auth/moi").json()["eleve"]
