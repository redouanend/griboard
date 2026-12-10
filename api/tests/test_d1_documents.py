"""D1: course and TD documents (test of 10/12, points 11 to 17). Cases written by hand after
the feedback (a TD whose exercise 6 relies on the page before; a 40-page course with live
polls, asked « c'est quoi le bagging ? »). No real call: the reading is scripted."""

import pytest

from app.entree import scan
from app.entree.files import Document, Page
from app.entree.reading import Answer, Marks, cut, lesson_statement
from app.generation.prompts import RAPPEL_NOTE, LessonRequest, lesson_message
from tests.test_s09 import (  # noqa: F401 - `client` is a fixture
    _start,
    _upload,
    client,
    pdf_with_text,
)
from tests.test_s09b import scripted
from tests.test_s09c import blocks_answer

FILLER = "\n".join(
    ["Some explanation of the method with enough words to look like a real page."] * 3
)

# --- 1. what the code finds by itself ----------------------------------------------------------


@pytest.mark.parametrize(
    ("request_", "notion"),
    [
        ("c'est quoi le bagging ?", "bagging"),
        ("C'est quoi le bagging", "bagging"),
        ("Explique-moi la descente de gradient", "descente de gradient"),
        ("explique moi les forêts aléatoires stp", "forêts aléatoires"),
        ("Qu'est-ce que le gradient boosting dans ce cours ?", "gradient boosting"),
        ("what is bagging?", "bagging"),
        ("fais l'exercice 6", ""),
        ("Explique-moi l'exercice 3", ""),
        ("", ""),
        ("Calculer la dérivée de f(x) = x^2", ""),
    ],
)
def test_a_request_names_a_notion(request_: str, notion: str) -> None:
    assert scan.notion_of(request_) == notion


@pytest.mark.parametrize(
    "text",
    [
        "Go to wooclap.com and use the code DRUMOND",
        "Let's vote! 0% of participants have already answered",
        "Rendez-vous sur menti.com, code de vote 1234",
        "Sondage en direct : quel critère de découpe ?",
    ],
)
def test_live_polls_are_told_apart(text: str) -> None:
    assert scan.is_poll(text)
    assert scan.strip_polls(f"Bagging\n{text}\nBootstrap aggregating") == (
        "Bagging\nBootstrap aggregating"
    )


def test_exercise_numbers_come_from_the_document() -> None:
    assert scan.number_of("Exercise 6", "") == "6"
    assert scan.number_of("Exercice n°12 : gradient", "") == "12"
    assert scan.number_of("Descente de gradient", "Exercice 4\nOn pose…") == "4"
    assert scan.number_of("Calcul", "Soit f…") == ""
    assert scan.said_name("Exercise 6", "6", 0) == "l'exercice 6"
    assert scan.said_name("Loi d'Ohm", "", 2) == "l'exercice « Loi d'Ohm »"
    assert scan.said_name("Exercice", "", 2) == "l'exercice 3"


def _doc(texts: list[str]) -> Document:
    return Document("pdf", [Page(i + 1, text=t) for i, t in enumerate(texts)], len(texts))


TD = [
    f"ML and Deep Learning - TD 2\nGradient descent\n{FILLER}",
    f"Exercise 5\nCompute the gradient of the logistic loss.\n{FILLER}",
    f"GD update with MSE cost function\nJ(theta) = 1/2 sum eps_i^2\n"
    f"eps_i := h_theta(x_i) - y_i = theta^T x_i - y_i\n{FILLER}",
    f"Exercise 6\nWrite the update of theta for one step with learning rate alpha.\n{FILLER}",
    f"Exercise 7\nShow that the MSE cost is convex.\n{FILLER}",
    f"Exercise 8\nImplement the loop in Python.\n{FILLER}",
    f"Hints\n{FILLER}",
    f"Credits\n{FILLER}",
]


def test_the_exercises_of_a_td_are_found_with_their_pages() -> None:
    found = scan.find_exercises(_doc(TD))
    assert [f.number for f in found] == ["5", "6", "7", "8"]
    six = found[1]
    assert six.page == 4 and six.pages == [4] and six.title == "Exercise 6"
    assert scan.exercise_pages(six, _doc(TD)) == [3, 4]  # the page before: its notations
    assert found[-1].pages == [6, 7, 8]
    assert scan.find_exercises(_doc(TD[:2])) == []  # one exercise: nothing to choose


COURSE = [
    f"Machine learning\nCourse 3\n{FILLER}",
    f"Decision trees\nFormal definition\n{FILLER}",
    f"Decision trees\nGini index\n{FILLER}",
    "",  # a slide that is only an image (a Wooclap screenshot)
    f"Ensemble learning\nCombination methods\n{FILLER}",
    f"Ensemble learning\nBagging\nBootstrap aggregating: fit M models on subsamples.\n{FILLER}",
    f"Ensemble learning\nBagging\nLimitations: works with unstable estimators.\n{FILLER}",
    f"Ensemble learning\nBoosting\nSequentially fit models.\n{FILLER}",
    f"Ensemble learning\nBoosting\nAdaBoost weights.\n{FILLER}",
]


def test_the_pages_of_a_notion_and_the_other_notions() -> None:
    doc = _doc(COURSE)
    pages = scan.notion_pages(doc, "bagging")
    assert pages == [5, 6, 7]  # the run and the page before (what it depends on)
    others = scan.outline(doc, "bagging", pages)
    assert "Boosting" in others and "Bagging" not in others
    assert scan.notion_pages(doc, "réseaux de neurones") == []
    part = scan.subset(doc, pages)
    assert [p.number for p in part.pages] == pages and len(doc.pages) == 9
    part.pages[0].text = ""
    assert doc.pages[4].text  # a copy: the whole document is kept


# --- 2. the reading: polls, numbers, the notations given before the exercise ---------------------


def test_polls_are_never_exercises_and_the_recall_comes_with_the_exercise() -> None:
    doc = _doc(
        [
            TD[2],
            "Quiz\nGo to wooclap.com and use the code ABCD\nLet's vote! "
            "0% of participants have already answered",
            TD[3],
        ]
    )
    answer = Answer(
        blocks=[
            Marks(kind="cours", title="GD update", start="GD update with MSE cost function"),
            Marks(kind="exercice", title="Quiz", start="Go to wooclap.com"),
            Marks(kind="exercice", title="Exercise 6", start="Exercise 6"),
        ]
    )
    reading = cut(doc, answer)
    assert [ex.title for ex in reading.exercises] == ["Exercise 6"]
    six = reading.exercises[0]
    assert six.number == "6" and six.pages == [3]
    assert "J(theta)" not in six.rappel  # two pages before: too far
    assert "wooclap" not in reading.text.lower() and "wooclap" not in reading.course.lower()
    doc2 = _doc([TD[2], TD[3]])
    two = cut(
        doc2,
        Answer(
            blocks=[
                Marks(kind="cours", title="GD", start="GD update with MSE cost function"),
                Marks(kind="exercice", title="Exercise 6", start="Exercise 6"),
            ]
        ),
    )
    six = two.exercises[0]
    assert "J(theta) = 1/2 sum eps_i^2" in six.rappel and "theta^T x_i" in six.rappel
    statement = lesson_statement(six)
    assert statement.startswith("Rappel (notations et formules")
    assert statement.index("J(theta)") < statement.index("Write the update")


def test_the_recall_is_posed_at_the_start_of_the_lesson() -> None:
    six = cut(
        _doc([TD[2], TD[3]]),
        Answer(
            blocks=[
                Marks(kind="cours", title="GD", start="GD update with MSE cost function"),
                Marks(kind="exercice", title="Exercise 6", start="Exercise 6"),
            ]
        ),
    ).exercises[0]
    req = LessonRequest(lesson_statement(six), "exercise", "", "guide", "fr")
    assert RAPPEL_NOTE in lesson_message(req)
    plain = LessonRequest("Calcule 2 + 2.", "exercise", "", "guide", "fr")
    assert RAPPEL_NOTE not in lesson_message(plain)


# --- 3. the routes: the choice before any lesson, only the chosen pages read ----------------------


def _pages_read(llm) -> list[str]:
    text = llm.requests[-1].messages[0].content
    return [line for line in text.split("\n") if line.startswith("[page ")]


def test_the_td_choice_comes_before_any_lesson_and_exercise_6_is_said(client, monkeypatch):  # noqa: F811
    import app.routes.entree as route

    blocks = [
        {"kind": "cours", "title": "GD update", "start": "GD update with MSE cost function"},
        {"kind": "exercice", "title": "Exercise 6", "start": "Exercise 6"},
    ]
    reader, haiku, _ = scripted([blocks_answer(blocks)])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    body = _upload(client, pdf_with_text(TD), "td.pdf", attendre="false").json()
    assert body["status"] == "apercu" and haiku.requests == []  # nothing read yet
    assert [c["number"] for c in body["choix"]] == ["5", "6", "7", "8"]
    assert client.get(f"/entree/{body['id']}?attendre=1").json()["status"] == "apercu"
    events = _start(client, lecture=body["id"], exercice=1)
    assert events[0]["hello"] == "Parfait, on attaque l'exercice 6 !"
    # G2: the pages being read come first (the start screen), then the reading
    assert events[1] == {"type": "progression", "etape": "lecture", "pages": [3, 4]}
    source = events[2]
    assert source["type"] == "lecture" and source["numero"] == "6"
    assert source["title"] == "Exercise 6" and source["exercices"] == 4
    assert source["suivant"] == {"index": 2, "title": "Exercise 7", "numero": "7"}
    assert [p.split(" :")[0] for p in _pages_read(haiku)] == ["[page 3", "[page 4"]
    assert source["thumbnail"].endswith("/page/4") and source["pages"]
    image = client.get(source["thumbnail"].removeprefix("/api"))
    assert image.status_code == 200 and image.headers["content-type"] == "image/jpeg"
    assert "header" in [e["type"] for e in events]


def test_an_old_page_still_gets_the_choice_without_reading(client, monkeypatch):  # noqa: F811
    import app.routes.entree as route

    reader, haiku, _ = scripted([])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    body = _upload(client, pdf_with_text(TD), "td.pdf", attendre="false").json()
    events = _start(client, lecture=body["id"])
    assert events[1]["type"] == "choix" and len(events[1]["exercises"]) == 4
    assert haiku.requests == []


def test_a_notion_of_a_course_is_explained_alone(client, monkeypatch):  # noqa: F811
    import app.routes.entree as route
    import app.routes.generation as gen

    blocks = [
        {"kind": "cours", "title": "Ensemble", "start": "Ensemble learning Combination"},
        {"kind": "cours", "title": "Bagging", "start": "Ensemble learning Bagging Bootstrap"},
    ]
    reader, haiku, _ = scripted([blocks_answer(blocks)])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    course = [t or "Go to wooclap.com and use the code ABCD" for t in COURSE]
    demande = "c'est quoi le bagging ?"
    with client:  # one event loop: the reading started by the upload goes on
        body = _upload(client, pdf_with_text(course), "cm3.pdf", attendre="false", demande=demande)
        body = body.json()
        assert body["notion"] == "bagging"
        events = _start(client, lecture=body["id"], demande=demande, mode="exercise")
    types = [e["type"] for e in events]
    assert len(types) > 1 and "choix" not in types and types[1] == "lecture", events
    source = events[1]
    assert source["notion"] is True and source["title"] == "Bagging"
    assert "Boosting" in source["notions"]
    assert [p.split(" :")[0] for p in _pages_read(haiku)] == ["[page 5", "[page 6", "[page 7"]
    session = gen._FIL[events[0]["id"]][0]
    assert session.request.mode == "notion" and "« bagging »" in session.request.statement
    assert "wooclap" not in session.request.source.lower()


def test_the_start_is_logged_stage_by_stage(client, monkeypatch, caplog):  # noqa: F811
    import logging

    import app.routes.entree as route

    blocks = [{"kind": "exercice", "title": "Exercise 6", "start": "Exercise 6"}]
    reader, _, _ = scripted([blocks_answer(blocks)])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    body = _upload(client, pdf_with_text(TD), "td.pdf", attendre="false").json()
    with caplog.at_level(logging.INFO, logger="app"):
        _start(client, lecture=body["id"], exercice=1)
    stages = [r.getMessage() for r in caplog.records if r.getMessage().startswith("start ")]
    for stage in ("lecture", "plan", "1re étape"):
        assert any(f": {stage} at " in s for s in stages), stages


def test_log_lines_carry_tenths_of_seconds() -> None:
    import logging

    from app.logs import Timed, stamp

    assert len(stamp(0.25).split(".")[-1]) == 1
    record = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, "GET / 200", (), None)
    line = Timed().format(record)
    assert line.split(" ")[0].count(":") == 2 and "." in line.split(" ")[0]


@pytest.mark.parametrize("pages", [COURSE, COURSE[4:7]])  # a long course, a short one
def test_the_typed_request_decides_the_subject_in_notion_mode(client, monkeypatch, pages):  # noqa: F811
    """Feedback 29: CM3 dropped, « C'est quoi le bagging ? » typed in the same field, mode
    « Une notion »: the lesson was « Le jeu de données Iris » (the start of the course)."""
    import app.routes.entree as route
    import app.routes.generation as gen

    blocks = [{"kind": "cours", "title": "Iris dataset", "start": pages[0].split("\n")[0]}]
    reader, _, _ = scripted([blocks_answer(blocks)])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    demande = "C'est quoi le bagging ?"
    course = [t or "Go to wooclap.com and use the code ABCD" for t in pages]
    with client:
        body = _upload(client, pdf_with_text(course), "cm3.pdf", attendre="false", demande=demande)
        events = _start(client, lecture=body.json()["id"], demande=demande, mode="notion")
    session = gen._FIL[events[0]["id"]][0]
    assert "« bagging »" in session.request.statement
    assert "Iris" not in session.request.statement
    assert events[1]["title"] == "Bagging"
