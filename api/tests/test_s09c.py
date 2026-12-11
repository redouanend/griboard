"""S09c: the reading classes each block of the document (exercice / cours / correction / autre).

1. Three TD extracts (course slides after the statement, no correction) give 1, 1 and 2
   exercises, as the real readings of 02/12/2026 did. R24: the extracts are made by us
   (`fixtures/documents/fabriquer.py`, original content) and the readings given to the
   simulated model are in `tests/fixtures/s09c-lectures.json` (written by the same script).
2. A `correction` block joins its exercise; an `autre` block is only counted in the coverage.
3. The course of the document is the source of the lesson « Mon exercice » (in the tutor's
   call), never sent to the student's page.
No paid call: scripted / simulated models.
"""

import json
from pathlib import Path

import pytest

from app.entree.reading import COVERAGE_MIN, reading_prompt
from app.generation.prompts import SOURCE_EXERCISE, LessonRequest, lesson_message
from tests.test_s09 import (  # noqa: F401 - `client` is a fixture
    LONG,
    _load,
    _start,
    _upload,
    client,
    pdf_with_text,
)
from tests.test_s09b import DOCUMENTS, scripted

FIXTURE = json.loads(
    (Path(__file__).parent / "fixtures" / "s09c-lectures.json").read_text(encoding="utf-8")
)
REAL = ["td-un-exercice-4-pages", "td-un-exercice-3-pages", "td-deux-exercices-7-pages"]
COURSE_TITLE = "Rappel de cours : classifieur logistique"  # on every course slide


def blocks_answer(blocks: list[dict], pages: list[dict] | None = None) -> str:
    return json.dumps(
        {
            "pages": pages or [],
            "blocks": [{"title": "Bloc", "data": [], "figures": [], **b} for b in blocks],
            "doubt": {"flag": False, "reason": ""},
        }
    )


# --- 1. the TD extracts ----- ---------------------------------------------------------------------


@pytest.mark.parametrize("name", REAL)
async def test_course_slides_are_not_exercises(name):
    real = FIXTURE[name]
    doc = _load((DOCUMENTS / f"{name}.pdf").read_bytes())
    reply = json.dumps({k: real[k] for k in ("pages", "blocks", "doubt")}, ensure_ascii=False)
    reader, h, s = scripted([reply])
    result = await reader.read(doc)
    reading = result.reading
    assert len(reading.exercises) == real["expected"]  # 1, 1 and 2
    assert not result.retried and not result.escalated and len(h.requests) == 1
    assert not reading.fallback and reading.coverage >= COVERAGE_MIN
    assert COURSE_TITLE in reading.course
    for ex in reading.exercises:
        assert COURSE_TITLE not in ex.statement
        assert "(notes)" not in ex.title and ex.correction == ""


async def test_the_old_answer_without_kinds_still_reads():
    """An answer in the S09b format (`exercises`, no `kind`): every block is an exercise."""
    real = FIXTURE["td-deux-exercices-7-pages"]
    old = [{k: v for k, v in b.items() if k != "kind"} for b in real["blocks"]]
    reply = json.dumps({"pages": real["pages"], "exercises": old, "doubt": real["doubt"]})
    doc = _load((DOCUMENTS / "td-deux-exercices-7-pages.pdf").read_bytes())
    reader, _, _ = scripted([reply])
    reading = (await reader.read(doc)).reading
    assert len(reading.exercises) == 5 and reading.course == ""


# --- 2. correction and other blocks --------------------------------------------------------------

COURSE = " ".join(["La distance est le produit de la vitesse par la durée."] * 5)
PAGES = [
    "Exercice 1\n" + LONG + "\nCalcule la distance parcourue en 2 heures.",
    "Rappel de cours\n" + COURSE + "\nOn écrit d = v t.\nPhoto sous licence CC BY, séance 3",
    "Exercice 2\n" + LONG + "\nCalcule le temps pour parcourir 300 km.",
    "Corrigé de l'exercice 1\n" + LONG + "\nEn 2 heures, la voiture parcourt 180 km.",
]
BLOCKS = [
    {"kind": "exercice", "title": "Distance", "start": "Exercice 1 Une voiture roule"},
    {"kind": "cours", "start": "Rappel de cours La distance", "end": "On écrit d = v t."},
    {"kind": "autre", "start": "Photo sous licence CC BY"},
    {"kind": "exercice", "title": "Durée", "start": "Exercice 2 Une voiture roule"},
    {"kind": "correction", "exercise": 1, "start": "Corrigé de l'exercice 1"},
]


async def _read(blocks=BLOCKS, pages=PAGES):
    reader, _, _ = scripted([blocks_answer(blocks)])
    return (await reader.read(_load(pdf_with_text(pages)))).reading


async def test_a_correction_block_joins_its_exercise():
    reading = await _read()
    first, second = reading.exercises
    assert [first.title, second.title] == ["Distance", "Durée"]
    assert "180 km" in first.correction and second.correction == ""
    assert "180 km" not in first.statement + second.statement
    assert "Rappel de cours" not in first.statement + second.statement
    assert "d = v t" in reading.course and "180 km" not in reading.course
    assert "licence" not in reading.course + first.statement + second.statement
    assert reading.coverage >= COVERAGE_MIN  # every block counts, `autre` too


async def test_a_correction_without_number_joins_the_exercise_before():
    blocks = [dict(b) for b in BLOCKS]
    del blocks[4]["exercise"]
    first, second = (await _read(blocks)).exercises
    assert "180 km" in second.correction and first.correction == ""


async def test_a_course_without_exercise_gives_no_exercise():
    blocks = [
        {"kind": "cours", "title": "Vitesse", "start": "Exercice 1 Une voiture"},
        {"kind": "cours", "start": "Rappel de cours La distance"},
    ]
    reading = await _read(blocks, PAGES[:2])
    # S10c: no exercise (was: the whole text as one); the lesson explains the notion
    assert reading.exercises == [] and reading.title == "Vitesse"
    assert "d = v t" in reading.course and not reading.fallback


def test_the_prompt_asks_for_kinds_with_a_short_example():
    prompt = reading_prompt()
    for kind in ("`exercice`", "`cours`", "`correction`", "`autre`"):
        assert kind in prompt
    assert "Une diapositive qui explique n'est jamais un exercice" in prompt
    assert '"blocks"' in prompt and '"exercises"' not in prompt


# --- 3. the course: in the tutor's call, never on the page ---------------------------------------


def test_the_course_goes_to_the_tutor_not_to_the_page(client, monkeypatch):  # noqa: F811
    import app.routes.entree as route

    reply = blocks_answer(BLOCKS)
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: scripted([reply])[0], raising=False)
    res = _upload(client, pdf_with_text(PAGES), "td.pdf")
    body = res.json()
    assert body["status"] == "lu" and len(body["exercises"]) == 2
    assert "d = v t" not in res.text and "180 km" not in res.text  # course, correction
    assert "d = v t" not in client.get(f"/entree/{body['id']}").text

    events = _start(client, lecture=body["id"], exercice=0)
    assert "d = v t" not in json.dumps(events, ensure_ascii=False)
    from app.routes.generation import _FIL

    request = _FIL[events[0]["id"]][0].request
    assert "d = v t" in request.source and "180 km" in request.correction
    assert "d = v t" not in request.statement
    message = lesson_message(request)
    assert "<source>" in message and SOURCE_EXERCISE in message
    assert message.index("</enonce>") < message.index("<source>")


def test_notion_mode_keeps_the_whole_document_as_source():
    request = LessonRequest("Explique", mode="notion", source="Cours entier")
    assert SOURCE_EXERCISE not in lesson_message(request)
