"""R48: the trial of Redouane (15/12, 17 h 40, free fall, production build).

1. « À ton avis, on fait quoi ? » (the method question the code adds) is no line of the
   programme: neither written, nor said, nor in « Étape suivante : … », nor counted; its step
   opens the section of the step it is asked in. Every section title carries the number of the
   programme (decision of 15/12, defect (b) found by T1).
3. What closes a step (the take-up of a wrong answer, the result written by the code) at the
   head of the next step is marked (`Step.reprise`): the browser plays the passage through the
   plan after it (the chronology is tested in `web/src/lib/lesson/r48.test.ts`).
4. « donne-moi un exercice supplémentaire » at the end of the board: read by the code, a new
   statement alone (one step, on a free zone: the student searches); then the correction of
   one question (« corrige la question 1 ») or of the whole exercise (« corrige tout »), each
   one more step written under the statement (C of the 2nd trial).
Point 2 (the hint framed) is tested in the browser (e2e `reponses`). No real call.
"""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace as NS

import pytest

from app.generation import demandes, ecrit_oral, structure
from app.generation.fil import PRACTICE_LABEL, Event, practice_finals
from app.generation.fil_coupe import board_number, programme_sections
from app.generation.fil_entrainement import PRACTICE_ALONE_TITLE
from app.generation.judge import end_decision
from app.generation.presented import PresentationState
from app.generation.prompts import fil_next_message
from app.routes.generation import _announce
from app.scenario.models import Header, PlanItem, Step
from app.scenario.titres import METHOD_TITLE, off_programme, programme_lines, unprefixed
from app.voice.tutors import start_texts
from tests.recette import chute_libre
from tests.recette.base import play
from tests.test_judge import client, start  # noqa: F401 - fixture
from tests.test_x1_entrainement import _session, _to_the_end

# --- point 1: the method question is no line of the programme -----------------------------------

STATEMENT = "Une balle est lâchée de 45 m. 1) Calculer le temps de chute. 2) Calculer la vitesse."


def _plan(*rows: tuple[str, str, str]) -> list[PlanItem]:
    return [PlanItem(id=i, title=t, kind=k, dur=30) for i, t, k in rows]


def _header(plan: list[PlanItem]) -> Header:
    return Header(
        version=1, lang="fr", layout="cahier", title="Chute libre", mode="exercise", plan=plan
    )


def _trial_plan() -> list[PlanItem]:
    """The plan of the trial once the code added its method question before `s2`."""
    head = _header(
        _plan(
            ("s1", "La situation", "explain"),
            ("s2", "1) Temps de chute", "question"),
            ("s3", "2) Vitesse à l'arrivée", "question"),
            ("s4", "À retenir", "explain"),
        )
    )
    fitted, notes = structure.structured(head, STATEMENT, mode="interactif", mock=False)
    assert any("question de méthode ajoutée avant `s2`" in n for n in notes), notes
    return list(fitted.plan)


def test_the_added_method_question_is_no_line_of_the_programme() -> None:
    plan = _trial_plan()
    added = next(p for p in plan if METHOD_TITLE in p.title)
    assert plan[[p.id for p in plan].index(added.id) + 1].id == "s2"
    assert off_programme(plan) == {added.id: "s2"}
    lines = programme_lines(plan)
    assert [p.id for p in lines] == ["s1", "s2", "s3", "s4"]
    # the programme said: 4 things, never « à ton avis »
    said = " ".join(start_texts("Chute libre", [p.title for p in lines]))
    assert "quatre choses" in said and "avis" not in said.casefold()


def test_off_programme_rules() -> None:
    plan = _plan(
        ("s1", "Intro", "explain"),
        ("s2_m", "1) À ton avis, on fait quoi ?", "question"),
        ("q1", "Une question de l'élève", "explain"),
        ("s2", "1) Calcul", "question"),
        ("s3", "Distance : à ton avis, on fait quoi ?", "question"),  # a title of its own
        ("s4", "À ton avis, on fait quoi ?", "question"),  # the last step: nothing to open
    )
    assert off_programme(plan) == {"s2_m": "s2"}
    assert [p.id for p in programme_lines(plan)] == ["s1", "s2", "s3", "s4"]
    # dicts too (the header event of the start)
    assert off_programme([p.model_dump() for p in plan]) == {"s2_m": "s2"}


def test_the_passage_names_the_step_the_question_opens(monkeypatch) -> None:
    plan = _trial_plan()
    added = next(p.id for p in plan if METHOD_TITLE in p.title)
    session = NS(header=_header(plan))
    monkeypatch.setattr("app.routes.generation._FIL", {"x": (session, None)})
    assert _announce("x", {"id": added}) == "Étape suivante : temps de chute."
    assert _announce("x", {"id": "s2"}) == ""  # no passage between the two
    assert _announce("x", {"id": "s3"}) == "Étape suivante : vitesse à l'arrivée."
    assert _announce("x", {"id": "s1"}) == ""


def _step(sid: str, *titles: str, kind: str = "explain") -> Step:
    acts = [{"do": "section", "title": t} for t in titles]
    acts.append({"do": "draw", "el": {"type": "text", "id": f"t_{sid}", "text": "Un texte."}})
    return Step.model_validate(
        {"id": sid, "kind": kind, "beats": [{"say": "Une phrase.", "do": acts}]}
    )


def _titles(step: Step) -> list[str]:
    return [a.title for b in step.beats for a in b.do if getattr(a, "do", "") == "section"]


def test_its_step_opens_the_section_of_the_next_step_which_opens_none() -> None:
    plan = _trial_plan()
    added = next(p.id for p in plan if METHOD_TITLE in p.title)
    session = NS(header=_header(plan), numbering={})
    assert board_number(session, plan, "s1") == 1
    assert board_number(session, plan, added) == 2 == board_number(session, plan, "s2")
    assert board_number(session, plan, "s3") == 3  # the question is not counted
    # the model titled the section with the question
    step = ecrit_oral.numbered(_step(added, "2. À ton avis, on fait quoi ?"), 2)
    assert _titles(programme_sections(session, plan, added, step)) == ["2. Temps de chute"]
    # the model wrote no section: the code writes it (cahier)
    bare = _step(added)
    bare = bare.model_copy(
        update={"beats": [bare.beats[0].model_copy(update={"do": bare.beats[0].do[1:]})]}
    )
    out = programme_sections(session, plan, added, bare)
    assert _titles(out) == ["2. Temps de chute"] and out.beats[0].do[0].do == "section"
    # the step after it opens no section of its own; any other step is left as it is
    host = ecrit_oral.numbered(_step("s2", "Temps de chute"), 2)
    assert _titles(programme_sections(session, plan, "s2", host)) == []
    other = ecrit_oral.numbered(_step("s3", "Vitesse"), 3)
    assert programme_sections(session, plan, "s3", other) is other


@pytest.mark.parametrize(
    ("titles", "number", "want"),
    [
        (["La situation"], 1, ["1. La situation"]),  # (b) of T1: no number written
        (["5. Conclusion"], 7, ["7. Conclusion"]),
        (["1) Temps de chute"], 4, ["4. Temps de chute"]),
        (["Calcul du temps", "Vérification"], 3, ["3. Calcul du temps", "Vérification"]),
        (["2. Calcul", "3. Suite"], 5, ["5. Calcul", "Suite"]),
        (["x - 3 = 0"], 2, ["2. x - 3 = 0"]),
    ],
)
def test_every_section_title_carries_the_number_of_the_programme(titles, number, want) -> None:
    assert _titles(ecrit_oral.numbered(_step("s9", *titles), number)) == want


def test_the_trial_replayed_numbers_the_board_as_the_programme() -> None:
    """The free fall of the trial (T1's case): the board and the programme number alike, the
    method question is nowhere a title, and the passage waits for what closes a step."""
    played = play(chute_libre.CASE)
    plan = played.session.header.plan
    lines = programme_lines(plan)
    sections = [
        (s["id"], a["title"])
        for s in played.steps
        for b in s["beats"]
        for a in b.get("do") or []
        if a.get("do") == "section"
    ]
    assert [t for _, t in sections] == [
        f"{k + 1}. {unprefixed(p.title)}" for k, p in enumerate(lines)
    ]
    assert not any("avis" in t for _, t in sections)
    off = off_programme(plan)
    assert off and all(not [t for i, t in sections if i == host] for host in off.values())
    # point 3: the result written by the code and the take-up are marked at the head
    by_id = {s["id"]: s for s in played.steps}
    assert by_id["s4"]["reprise"] == 3  # « C'est bien ça. » + the take-up of the wrong answer
    for sid in ("s5", "s3", "s6"):
        step = by_id[sid]
        assert step["reprise"] == 1
        acts = [(k, a) for k, b in enumerate(step["beats"]) for a in b.get("do") or []]
        first = next(k for k, a in acts if a["do"] == "section")
        assert first >= step["reprise"]  # the section opens after what closes the step before


def test_reprise_is_the_codes_field() -> None:
    assert "reprise" not in Step.model_json_schema()["properties"]  # never asked of the model
    step = _step("s2", "Titre")
    assert "reprise" not in step.model_dump(exclude_unset=True)
    marked = Step.model_validate(step.model_dump(mode="json") | {"reprise": 2})
    assert marked.reprise == 2


# --- point 4: one more exercise asked at the end of the board -----------------------------------

_ASKED = json.loads(
    (Path(__file__).parent / "fixtures" / "exercice_demande.json").read_text(encoding="utf-8")
)["cas"]


@pytest.mark.parametrize(("words", "wish"), _ASKED)  # the same file as the site
def test_practice_request(words: str, wish: str | None) -> None:
    assert demandes.practice_request(words) == wish


def test_decided_by_the_code_at_the_end_only() -> None:
    for asked in (demandes.PRACTICE_QUESTION, demandes.END_QUESTION):
        found = end_decision("donne-moi un exercice supplémentaire", NS(question=asked))
        assert found is not None and found.practice == "enonce" and not found.end
    # during the last step of the board, no question open
    last = PresentationState(etape=5, etapes=5)
    found = end_decision("un autre exercice plus difficile", last)
    assert found is not None and found.practice == "enonce"
    assert found.practice_wish == "plus difficile"
    # never before the end, never at a question of the lesson
    middle = PresentationState(etape=3, etapes=5, restantes=["Suite", "À retenir"])
    assert end_decision("un autre exercice", middle) is None
    asked = PresentationState(etape=5, etapes=5, question="Combien vaut t ?")
    assert end_decision("un autre exercice", asked) is None
    # the other requests of the end as before
    assert end_decision("non", NS(question=demandes.END_QUESTION)).end
    assert end_decision("oui", NS(question=demandes.PRACTICE_QUESTION)).practice == "oui"
    assert end_decision("explique encore", NS(question=demandes.END_QUESTION)) is None


def test_route_the_statement_alone_then_the_corrections(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    last = _to_the_end(client, sid)
    before = [p.id for p in session.header.plan]
    etat = {"question": demandes.END_QUESTION}
    out = client.post(
        f"/generation/fil/{sid}/intervention",
        json={"after": last, "text": "donne-moi un exercice supplémentaire", "etat": etat},
    ).json()
    assert out["type"] == "intervention" and out["entrainement"] == "enonce"
    assert out["fin"] is False
    # nothing to correct before the exercise exists
    none = client.post(f"/generation/fil/{sid}/correction", json={"after": last})
    assert none.status_code == 422
    out = client.post(
        f"/generation/fil/{sid}/entrainement", json={"after": last, "seul": True}
    ).json()
    new = out["plan"][len(before) :]
    assert [p["kind"] for p in new] == ["explain"]  # one step: the statement, he searches
    assert new[0]["title"] == f"{PRACTICE_LABEL} : {PRACTICE_ALONE_TITLE}"
    first = new[0]["id"]
    assert out["entrainement"] == {"rang": 1, "etapes": [first]}
    # the prompt: the statement alone, numbered questions, nothing solved
    message = fil_next_message(session, last, first)
    assert "Exercice supplémentaire" in message and "l'énoncé seul" in message
    assert "ni la méthode ni un résultat" in message
    # one call: the statement on a blank zone of the board, no question card; then the end
    step = client.post(f"/generation/fil/{sid}/suite", json={"after": last}).json()
    assert step["type"] == "step" and step["step"]["id"] == first
    assert step["step"]["kind"] == "explain" and not step["step"].get("question")
    head = step["step"]["beats"][0]["do"][0]
    assert head["do"] == "section" and head.get("blank") is True
    end = client.post(f"/generation/fil/{sid}/suite", json={"after": first}).json()
    assert end["type"] == "end"  # the student searches: nothing more is written
    # « corrige la question 1 »: one more step, under the statement
    one = client.post(
        f"/generation/fil/{sid}/correction", json={"after": first, "question": 1}
    ).json()
    assert one["type"] == "plan" and one["revision"] == session.plan_rev == 2
    c1 = one["entrainement"]["etapes"][0]
    assert one["plan"][-1]["title"] == f"{PRACTICE_LABEL} : correction de la question 1"
    assert one["plan"][-1]["kind"] == "explain"
    message = fil_next_message(session, first, c1)
    assert "Correction demandée par l'élève" in message and "la question 1" in message
    assert "sous l'énoncé" in message and "pas de nouvelle section" in message
    step = client.post(f"/generation/fil/{sid}/suite", json={"after": first}).json()
    assert step["type"] == "step" and step["step"]["id"] == c1
    assert step["step"]["kind"] == "explain"
    assert not [a for b in step["step"]["beats"] for a in b["do"] if a.get("blank")]
    # « corrige tout »: the whole exercise, after the first correction
    whole = client.post(f"/generation/fil/{sid}/correction", json={"after": c1}).json()
    c2 = whole["entrainement"]["etapes"][0]
    assert whole["plan"][-1]["title"] == f"{PRACTICE_LABEL} : correction"
    assert "tout l'exercice" in fil_next_message(session, c1, c2)
    step = client.post(f"/generation/fil/{sid}/suite", json={"after": c1}).json()
    assert step["type"] == "step" and step["step"]["id"] == c2
    assert session.practice[0]["ids"] == [first, c1, c2]
    assert practice_finals(session) == {c1, c2}  # their results boxed
    end = client.post(f"/generation/fil/{sid}/suite", json={"after": c2}).json()
    assert end["type"] == "end"
    # another exercise may follow, the guided one offered (X1) too
    again = client.post(f"/generation/fil/{sid}/entrainement", json={"after": c2}).json()
    assert again["entrainement"]["rang"] == 2 and len(again["entrainement"]["etapes"]) == 4
    # the guided exercise has no correction to ask for
    refused = client.post(f"/generation/fil/{sid}/correction", json={"after": c2})
    assert refused.status_code == 422


def test_the_wish_goes_to_the_statement(client) -> None:  # noqa: F811
    sid = start(client)
    session, _ = _session(sid)
    last = _to_the_end(client, sid)
    asked = next(s for s in session.steps if s.question is not None)
    session.events = [Event(asked.id, "reponse", "12", correct=False)]
    out = client.post(
        f"/generation/fil/{sid}/entrainement",
        json={"after": last, "seul": True, "precision": "plus difficile"},
    ).json()
    message = fil_next_message(session, last, out["entrainement"]["etapes"][0])
    assert "<precision>\nplus difficile\n</precision>" in message and "raté" in message
