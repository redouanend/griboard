"""E2: the page « Mon examen » after the test of 10/12 (feedback 61 to 64). The real notions of
the course in French (one short call on the titles, the code's titles when it fails), the
course's name as subtitle, the text of each notion prepared when the page opens (a board
starts without a reading), and a mock exam of 3 to 5 questions, nothing else. All simulated.
"""

from __future__ import annotations

import asyncio
import json
import time

import pytest

from app.entree import store
from app.entree.exam import (
    EXAM_SYSTEM,
    MOCK_KEY,
    SIMULATED_COURSE,
    SIMULATED_TITLE,
    course_notions,
    course_title,
    exam_title,
    notion_key,
    part_text,
    prepare,
)
from app.entree.files import Document, Page, pdf_title
from app.entree.reading import Reader
from app.entree.scan import notion_pages
from app.generation.fil import FilSession
from app.generation.plan_fit import MOCK_MAX, MOCK_MIN, fit_mock
from app.generation.prompts import (
    EXAM_REMINDERS,
    MODE_REMINDERS,
    LessonRequest,
    fil_start_message,
    lesson_message,
)
from app.generation.questions import (
    FIL_MOCK_PLAN,
    FIL_QUESTIONS_PLAN,
    question_error,
    with_questions,
)
from app.providers.registry import get_registry
from app.providers.simulated import ScriptedLLM
from app.scenario.models import PlanItem, Step
from tests.test_e1_mon_examen import FILLER, NOTIONS, big, course_40  # noqa: F401 - fixture
from tests.test_s09 import _start, _upload, client, pdf_with_text  # noqa: F401 - fixture
from tests.test_s09b import scripted


def _doc(texts: list[str], title: str = "") -> Document:
    doc = Document("pdf", [Page(i + 1, text=t) for i, t in enumerate(texts)], len(texts))
    doc.title = title
    return doc


def _reader(*replies: str):
    llm = ScriptedLLM(replies=list(replies))
    return Reader(get_registry().get("haiku"), None, lambda spec: llm), llm


CM3 = [
    "Decision trees\nCourse 3 of machine learning",
    *[f"Decision trees\nDeciding to split a node\n{FILLER}"] * 2,
    f"Instability\nSmall changes, other tree.\n{FILLER}",
    *[f"Bagging\nBootstrap samples, averaged.\n{FILLER}"] * 2,
    *[f"Random forests\nFeatures drawn at random.\n{FILLER}"] * 2,
    *[f"Boosting\nSequential weak learners.\n{FILLER}"] * 2,
]
REPLY = {
    "titre": "Arbres de décision et méthodes d'ensemble",
    "notions": [
        "Arbres de décision (decision trees)",
        "Bagging",
        "Forêts aléatoires (random forests)",
        "Boosting",
        "Réseaux de neurones (neural networks)",  # not in the course: left out
    ],
}


# --- 1. the real notions, in French, and the course's name (61, 62) ------------------------------


async def test_the_notions_are_named_in_french_by_one_short_call_on_the_titles() -> None:
    reader, llm = _reader(json.dumps(REPLY, ensure_ascii=False))
    found = await course_notions(_doc(CM3), reader, lesson="lecture-x")
    assert found.path == "modèle"
    assert found.notions == [
        "Arbres de décision (decision trees)",
        "Bagging",
        "Forêts aléatoires (random forests)",
        "Boosting",
    ]
    assert found.title == "Arbres de décision et méthodes d'ensemble"
    assert len(llm.requests) == 1 and len(found.records) == 1
    request = llm.requests[0]
    assert request.system == EXAM_SYSTEM and request.max_tokens <= 700
    sent = request.messages[0].content
    assert "<cours>" in sent and "Instability" in sent  # the titles, given as data
    assert FILLER.split("\n")[0] not in sent  # never the pages
    assert "en français" in EXAM_SYSTEM and "Instability" in EXAM_SYSTEM


async def test_the_code_titles_stay_when_the_call_fails_or_is_too_slow(monkeypatch) -> None:
    reader, _ = _reader("pas du json")
    found = await course_notions(_doc(course_40()), reader)
    assert found.path == "code" and found.notions == NOTIONS and found.title == ""

    import app.entree.exam as exam

    class Slow:
        async def complete(self, request):
            await asyncio.sleep(5)

    monkeypatch.setattr(exam, "EXAM_CALL_S", 0.05)
    slow = Reader(get_registry().get("haiku"), None, lambda spec: Slow())
    t0 = time.monotonic()
    found = await course_notions(_doc(course_40()), slow)
    assert time.monotonic() - t0 < 1 and found.path == "code" and found.notions == NOTIONS


async def test_a_detail_alone_is_never_kept() -> None:
    reply = {"titre": "", "notions": ["Notion inventée", "Autre invention"]}
    reader, _ = _reader(json.dumps(reply, ensure_ascii=False))
    found = await course_notions(_doc(course_40()), reader)
    assert found.path == "code" and found.records[0].outcome == "invalide"


def test_the_course_s_name_is_the_subtitle() -> None:
    doc = _doc(["Ce cours présente les arbres\nDecision trees and ensembles\nSome text."])
    assert course_title(doc, "Méthodes d'ensemble") == "Méthodes d'ensemble"  # the model's
    assert course_title(doc) == "Decision trees and ensembles"  # never « Ce cours »
    assert course_title(_doc(["x"], title="Arbres de décision")) == "Arbres de décision"
    assert exam_title("mon examen de ML", doc, "Méthodes d'ensemble") == "Méthodes d'ensemble"
    assert exam_title("mon examen de maths sur les dérivées") == "Maths sur les dérivées"


class _Pdf:
    def __init__(self, title: str) -> None:
        self.title = title

    def get_metadata_dict(self):
        return {"Title": self.title}


@pytest.mark.parametrize(
    ("raw", "kept"),
    [
        ("Arbres de décision et méthodes d'ensemble", "Arbres de décision et méthodes d'ensemble"),
        ("Microsoft PowerPoint - CM3.pptx", ""),
        ("untitled", ""),
        ("cm3.pdf", ""),
        ("Presentation1", ""),
        ("", ""),
    ],
)
def test_the_title_of_the_pdf(raw: str, kept: str) -> None:
    assert pdf_title(_Pdf(raw)) == kept


# --- 2. the text of each notion, prepared without a model (63) -----------------------------------


def test_each_notion_s_text_is_prepared_by_the_code() -> None:
    doc = _doc(course_40())
    notions = ["Bagging", "Forêts aléatoires (random forests)"]
    ready = prepare(doc, notions)
    key = notion_key("Forêts aléatoires (random forests)")
    assert ready.pages[key] == notion_pages(doc, "Random forests")
    assert "[page 12]" in ready.texts[key] and "Detail 0 of random forests" in ready.texts[key]
    assert "[page 30]" not in ready.texts[key]
    assert set(ready.pages[MOCK_KEY]) == set(ready.pages[notion_key("Bagging")]) | set(
        ready.pages[key]
    )
    assert ready.seconds < 0.5
    assert part_text(doc, [1]).startswith("[page 1]\nMachine learning")


def _open_page(client, monkeypatch, slow_reading: float = 0.0):  # noqa: F811
    """A 40-page course sent in « Un examen », its page opened (simulated model); the reading
    model, if ever called, takes `slow_reading` seconds."""
    import app.routes.entree as route

    reader, haiku, _ = scripted([])
    if slow_reading:
        real = reader.read

        async def read(doc, lesson=""):
            await asyncio.sleep(slow_reading)
            return await real(doc, lesson)

        reader.read = read
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    key = _upload(client, pdf_with_text(course_40()), "cm3.pdf", attendre="false", examen="true")
    key = key.json()["id"]
    page = client.post("/examen", json={"lecture": key})
    assert page.status_code == 200, page.text
    return key, page.json(), haiku


def test_the_page_names_the_course_and_prepares_its_notions(big, monkeypatch):  # noqa: F811
    with big:
        key, page, _ = _open_page(big, monkeypatch)
        assert page["notions"] == SIMULATED_COURSE and page["chemin"] == "modèle"
        assert page["titre"] == SIMULATED_TITLE and page["appels"] == 1
        up = store.get(key)
        assert up is not None and up.prepare_task is not None
        for _ in range(50):
            if up.prepared is not None:
                break
            time.sleep(0.02)
        assert up.prepared is not None
        assert {notion_key(n) for n in SIMULATED_COURSE} | {MOCK_KEY} == set(up.prepared.texts)
        assert up.task is None and up.result is None  # nothing read


def test_a_notion_board_starts_without_waiting_for_a_reading(big, monkeypatch):  # noqa: F811
    """Feedback 63, measured: the reading model slowed to 1.5 s is never called; the first
    step comes well before it would have ended (E1: the notion's pages read at the click)."""
    import app.routes.generation as gen

    with big:
        key, page, haiku = _open_page(big, monkeypatch, slow_reading=1.5)
        _start(big, lecture=key, demande=page["notions"][0], mode="notion", examen="notion")
        notion = page["notions"][1]  # « Forêts aléatoires (random forests) »
        t0 = time.monotonic()
        events = _start(big, lecture=key, demande=notion, mode="notion", examen="notion")
        took = time.monotonic() - t0
    types = [e["type"] for e in events]
    assert types[:2] == ["session", "lecture"] and "step" in types, events
    assert haiku.requests == []  # no reading at all
    session = gen._FIL[events[0]["id"]][0]
    assert "[page 12]" in session.request.source and "[page 30]" not in session.request.source
    assert f"« {notion} »" in session.request.statement
    assert events[1]["title"] == notion
    times = session.start_times
    assert times["first_step_s"] < 1.5 and took < 1.5, times
    print(f"\nE2 notion board: first step {times['first_step_s']} s from the click")


def test_a_page_reopened_prepares_again_and_says_when_the_course_is_gone(big, monkeypatch):  # noqa: F811
    with big:
        key, page, _ = _open_page(big, monkeypatch)
        up = store.get(key)
        assert up is not None
        up.prepared = None
        res = big.post("/examen/preparer", json={"lecture": key, "notions": page["notions"]})
        assert res.status_code == 200 and res.json()["prepare"] is True
        for _ in range(50):
            if up.prepared is not None:
                break
            time.sleep(0.02)
        assert up.prepared is not None and MOCK_KEY in up.prepared.texts
        assert big.post("/examen/preparer", json={"lecture": "nope"}).status_code == 404


# --- 3. the mock exam: 3 to 5 questions, nothing else (64) ---------------------------------------


def _item(i: int, title: str, kind: str = "explain") -> PlanItem:
    return PlanItem(id=f"s{i}", title=title, kind=kind, dur=60)


class _Header:
    def __init__(self, plan):
        self.plan = plan
        self.length = "long"

    def model_copy(self, update):
        out = _Header(update.get("plan", self.plan))
        out.length = update.get("length", self.length)
        return out


def test_the_plan_of_a_mock_exam_keeps_only_questions() -> None:
    titles = [
        "Présentation",
        "Arbres de décision : définition",
        "Calcul de l'entropie",
        "Bagging",
        "Rappel de cours : le boosting",
        "Forêts aléatoires",
        "Boosting",
        "Gradient boosting",
        "À retenir",
    ]
    fitted, note = fit_mock(_Header([_item(i + 1, t) for i, t in enumerate(titles)]))
    assert fitted is not None and fitted.length == "court" and note
    assert [p.title for p in fitted.plan] == [
        "Question 1",  # the first step stays (written with the plan), as a question
        "Question 2 : Arbres de décision : définition",
        "Question 3 : Calcul de l'entropie",
        "Question 4 : Bagging",
        "Question 5 : Forêts aléatoires",
    ]
    assert len(fitted.plan) == MOCK_MAX and {p.kind for p in fitted.plan} == {"question"}
    assert fitted.plan[0].id == "s1"
    short, why = fit_mock(_Header([_item(1, "Présentation"), _item(2, "À retenir")]))
    assert short is None and str(MOCK_MIN) in why


def test_every_step_of_a_mock_exam_asks() -> None:
    plan = [_item(i + 1, f"Question {i + 1}") for i in range(4)]
    assert {p.kind for p in with_questions(plan, set(), every=True)} == {"question"}
    assert with_questions(plan, set())[0].kind == "explain"  # a lesson: the intro explains
    step = Step.model_validate({"id": "s1", "kind": "explain", "beats": [{"say": "Bonjour."}]})
    assert question_error(plan, [], step) == ""
    assert question_error(plan, [], step, every=True).startswith("question_missing")
    session = FilSession(LessonRequest("Examen blanc", "notion", exam="blanc"), "expose")
    assert session.mock
    session.set_mode("expose")
    assert session.mode == "interactif"  # the mock exam always asks


def test_the_mock_exam_prompt_is_no_lesson() -> None:
    req = LessonRequest("Examen blanc sur le cours déposé.", "notion", exam="blanc")
    message = lesson_message(req)
    assert EXAM_REMINDERS["blanc"] in message and MODE_REMINDERS["notion"] not in message
    assert "Aucune présentation" in EXAM_REMINDERS["blanc"]
    assert "courte phrase d'accueil" in EXAM_REMINDERS["blanc"]
    start = fil_start_message(req, "interactif")
    assert FIL_MOCK_PLAN in start and FIL_QUESTIONS_PLAN not in start
    lesson = LessonRequest("Révise la notion « Bagging »", "notion", exam="notion")
    assert MODE_REMINDERS["notion"] in lesson_message(lesson)


def test_the_mock_exam_is_questions_and_starts_as_fast_as_a_notion(big, monkeypatch):  # noqa: F811
    import app.routes.generation as gen

    with big:
        key, page, haiku = _open_page(big, monkeypatch, slow_reading=1.5)
        _start(big, lecture=key, demande=page["notions"][0], mode="notion", examen="notion")
        events = _start(
            big,
            lecture=key,
            demande="Examen blanc",
            mode="notion",
            examen="blanc",
            notions=page["notions"],
            fil_mode="expose",  # « J'écoute » chosen: the mock exam asks all the same
        )
    types = [e["type"] for e in events]
    assert "step" in types, events
    assert haiku.requests == []
    session = gen._FIL[events[0]["id"]][0]
    assert session.mode == "interactif" and session.request.exam == "blanc"
    plan = session.header.plan
    assert MOCK_MIN <= len(plan) <= MOCK_MAX
    assert all(p.kind == "question" and p.title.startswith("Question") for p in plan)
    assert session.steps[0].question is not None  # the first step asks at once
    assert events[1]["title"] == "Examen blanc"
    times = session.start_times
    assert times["first_step_s"] < 1.5, times
    print(f"\nE2 mock exam: first step {times['first_step_s']} s from the click")
