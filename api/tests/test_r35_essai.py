"""R35 (essai réel du 13/12 vers 19 h, `docs/retours/essai-1312/RETOURS-19h.md`)."""

from __future__ import annotations

from tests.test_judge import client, start  # noqa: F401 - fixture


def test_mode_change_mid_lesson_never_fails(client) -> None:  # noqa: F811
    sid = start(client)
    out = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    assert out["type"] == "step", out
    for after in ("s2", "s3", "s4"):
        got = client.post(f"/generation/fil/{sid}/suite", json={"after": after, "mode": "expose"})
        print(after, got.status_code, got.text[:300])
        assert got.status_code == 200 and got.json()["type"] in ("step", "end"), got.text


# --- point 7: « recommence » then « va à l'étape 2 » --------------------------------------


def test_recommence_then_a_step_already_played_is_a_going_back(client) -> None:  # noqa: F811
    sid = start(client)
    for after in ("s1", "s2"):
        client.post(f"/generation/fil/{sid}/suite", json={"after": after})

    def order(texte: str, after: str, tour: int) -> dict:
        res = client.post(
            f"/generation/fil/{sid}/ordre", json={"texte": texte, "after": after, "tour": tour}
        )
        return res.json()

    assert order("recommence", "s1", 1)["revenir"] == "s1"
    # s2 was played (committed): never a jump forward that cuts s1 and writes the plan again
    assert order("va à l'étape 2", "s1", 2)["revenir"] == "s2"
    # s3 is only prepared: a jump forward, the tutor decides
    assert order("va à l'étape 3", "s1", 3) == {"type": "modele"}


# --- point 1: an explanation with its form ------------------------------------------------


def test_explanation_with_its_form_read_by_the_code() -> None:
    from app.generation import forme

    asked = "explique le RAG avec des schémas"
    assert forme.explanation_asked(asked) and forme.drawing_asked(asked)
    assert forme.without_form(asked) == "explique le RAG"
    assert "RAG" in forme.lesson_note(asked) and "exercices" in forme.lesson_note(asked)
    assert forme.lesson_note("explique le RAG") == ""
    assert not forme.explanation_asked("donne-moi des exercices sur le RAG")
    assert not forme.explanation_asked("je sais pas")
    # « X ou Y ? »: never on a form said, still on a word with two meanings
    assert forme.no_choice(asked, "Tu veux des schémas, ou des exercices ?")
    assert forme.no_choice("explique-moi le RAG", "Tu veux une explication, ou des exercices ?")
    assert not forme.no_choice("explique-moi la dérivée double", "La dérivée seconde, ou … ?")


def test_parole_drops_the_question_and_draws() -> None:
    from app.generation import actes
    from app.generation.parole import Context

    heard = "explique le RAG avec des schémas"
    out, said, done = actes.agree(
        actes.Actes(), ["Bien sûr.", "Tu veux des schémas, ou des exercices ?"], heard
    )
    assert said == ["Bien sûr."] and actes.REPAIR_EXPLAIN_ASK in done
    assert out.attendre_reponse is None
    assert not actes.choice_waits("Tu veux des schémas, ou des exercices ?", heard)
    ctx = Context(heard=heard, step_title="Le RAG")
    fixed, repairs = actes.repair(actes.Actes(), ctx, actes.hints_of(ctx))
    assert fixed.writes is not None and fixed.writes.type == "schema"
    assert actes.REPAIR_DRAW in repairs
    # « je sais pas »: never a drawing added
    ctx = Context(heard="je sais pas", dont_know=True)
    fixed, _ = actes.repair(actes.Actes(), ctx, actes.hints_of(ctx))
    assert fixed.writes is None


def test_a_mini_step_that_explains_draws_refused_once() -> None:
    from app.generation import forme
    from app.generation.fil import _with_drawing
    from app.providers.simulated import mini_step

    check = _with_drawing(lambda step: "")
    bare = mini_step("q1")
    assert check(bare).startswith("step `q1` explains")
    assert check(bare) == ""  # refused once only
    assert forme.drawn(mini_step("q2", drawing=True))
