"""R4: feedback of the night test of 10/12 (points 38 to 45, lesson `525f684620e9`: CM3 « c'est
quoi le bagging ? », then « explique plutôt le boosting » during step 2; TD exercise 6).
Simulated models and readings only: no paid call."""

import asyncio
import logging
import re
import time
from types import SimpleNamespace

import pytest

from app.generation.fil import (
    FIRST_CHOICE_SAY,
    FilSession,
    _with_result,
    cut_step,
    renumbered,
    result_element,
)
from app.scenario.answers import check_answer, indexed
from app.scenario.check import validate_step
from app.scenario.models import Question, Step
from app.scenario.notation import board_text, spoken
from tests.test_d1_documents import COURSE, TD
from tests.test_judge import client, start  # noqa: F401 - fixture
from tests.test_s09 import _start, _upload, pdf_with_text
from tests.test_s09b import scripted
from tests.test_s09c import blocks_answer

BOOSTING = "C'est bon j'ai compris, explique plutôt le boosting"


def _step(n_beats: int, question: bool = False) -> Step:
    beats = [
        {
            "say": f"Phrase {k}.",
            "do": [{"do": "draw", "el": {"type": "text", "id": f"t{k}", "text": f"Ligne {k}"}}],
        }
        for k in range(n_beats)
    ]
    raw = {"id": "s2", "kind": "question" if question else "explain", "beats": beats}
    if question:
        raw["question"] = {
            "ask": "Combien ?",
            "answer": {"type": "number", "value": 2},
            "hints": ["Compte."],
            "solution": [{"say": "Deux.", "do": []}],
        }
    if n_beats > 1:
        raw["overlaps"] = [{"ids": ["t0", f"t{n_beats - 1}"], "why": "voulu"}]
    return Step.model_validate(raw)


# --- 1. another notion: the step stops, the new programme numbered from 1 (38, 39) -------------


def test_the_step_being_played_stops_after_the_sentence_said() -> None:
    head = cut_step(_step(5), 1)
    assert head is not None and [b.say for b in head.beats] == ["Phrase 0.", "Phrase 1."]
    assert head.overlaps == []  # it named an element of a beat cut away
    asked = cut_step(_step(3, question=True), 2)
    assert asked is not None and asked.question is None and asked.kind == "explain"
    assert cut_step(_step(3), 2) is None  # the step ends there anyway
    assert cut_step(_step(3), None) is None


def test_sections_of_the_new_programme_are_numbered_from_one() -> None:
    raw = {
        "id": "s8",
        "kind": "explain",
        "beats": [{"say": "On y va.", "do": [{"do": "section", "title": "3. L'idée du boosting"}]}],
    }
    step = renumbered(Step.model_validate(raw), 1)
    assert step.beats[0].do[0].title == "1. L'idée du boosting"
    raw["beats"][0]["do"][0]["title"] = "À retenir"
    assert renumbered(Step.model_validate(raw), 4).beats[0].do[0].title == "4. À retenir"


def test_another_notion_cuts_the_step_and_numbers_its_programme(client) -> None:  # noqa: F811
    from app.routes.generation import _fil

    sid = start(client)
    session, _ = _fil(sid)
    after = "s1"
    for _ in range(6):  # a step of several beats, being played
        out = client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
        assert out["type"] == "step"
        after = out["step"]["id"]
        if len(out["step"]["beats"]) > 1:
            break
    else:
        pytest.skip("no step of several beats in the simulated lesson")
    body = {"after": after, "text": BOOSTING, "beat": 0}
    out = client.post(f"/generation/fil/{sid}/intervention", json=body).json()
    assert out["plan"]["titre"] == "Le boosting"
    cut = out["plan"]["coupe"]
    assert cut["beat"] == 0 and cut["step"]["id"] == after and len(cut["step"]["beats"]) == 1
    assert "question" not in cut["step"] or cut["step"]["question"] is None
    assert len(session.steps[-1].beats) == 1  # the API's board is the cut one too
    new = [p["id"] for p in out["plan"]["plan"]]
    new = new[new.index(after) + 1 :]
    got = []
    for _ in range(len(new) + 1):
        nxt = client.post(f"/generation/fil/{sid}/suite", json={"after": after}).json()
        if nxt["type"] == "end":
            break
        after = nxt["step"]["id"]
        got.append(nxt["step"])
    assert [s["id"] for s in got] == new
    first = got[0]["beats"][0]
    heading = [a["el"]["id"] for a in first.get("do") or [] if a["do"] == "draw"]
    assert heading[0].endswith("_n")  # the web counts the steps from there (sync.ts)
    for rank, step in enumerate(got, 1):
        for beat in step["beats"]:
            for act in beat.get("do") or []:
                if act["do"] == "section" and re.match(r"\d+\.", act["title"]):
                    assert act["title"].startswith(f"{rank}. "), act["title"]


# --- 2. a right choice: the result written (40) --------------------------------------------------


def _qcm(solution: str, choices: list[str], index: int = 0, math: bool = False) -> Question:
    el = (
        {"type": "math", "id": "m_sol", "tex": solution}
        if math
        else {"type": "text", "id": "t_sol", "text": solution}
    )
    return Question.model_validate(
        {
            "ask": "Que vaut ŷ ?",
            "answer": {"type": "choice", "index": index},
            "choices": choices,
            "hints": ["Remplace x."],
            "solution": [{"say": "On remplace.", "do": [{"do": "draw", "el": el}]}],
        }
    )


def test_the_result_of_a_choice_reuses_the_solution_line() -> None:
    q = _qcm("$\\hat y = 7 + 0{,}5 \\times 3 = 8{,}5$", ["A. 8,5", "B. 10"])
    assert result_element(q, "res_s5")["text"] == "$\\hat y = 7 + 0{,}5 \\times 3 = 8{,}5$"
    q = _qcm("\\hat y = 7 + 0{,}5 \\times 3 = 8{,}5", ["8,5", "10"], math=True)
    assert result_element(q, "res_s5") == {
        "type": "math",
        "id": "res_s5",
        "tex": "\\hat y = 7 + 0{,}5 \\times 3 = 8{,}5",
    }
    q = _qcm("Les arbres sont instables.", ["Les arbres", "Les k plus proches voisins"])
    assert result_element(q, "res_s5")["text"] == "**Réponse :** Les arbres"


def test_a_right_choice_is_written_before_the_next_step() -> None:
    q = _qcm("$\\hat y = 8{,}5$", ["A. 8,5", "B. 10"])
    asked = Step.model_validate(
        {
            "id": "s5",
            "kind": "question",
            "beats": [{"say": "À toi.", "do": []}],
            "question": q.model_dump(mode="json"),
        }
    )
    nxt = Step.model_validate({"id": "s6", "kind": "explain", "beats": [{"say": "Suite."}]})
    session = SimpleNamespace(
        find_step=lambda sid: asked if sid == "s5" else None,
        events=[SimpleNamespace(step="s5", kind="reponse", correct=True)],
        written={},
    )
    out = _with_result(session, "s5", nxt)
    # Q5 (point 5): right first time, a short validation and the answer written
    assert out.beats[0].say == FIRST_CHOICE_SAY and out.beats[0].do[0].el.id == "res_s5"
    # R9 (feedback 59): a wrong choice is corrected instead (its right answer written)
    session.events = [SimpleNamespace(step="s5", kind="reponse", correct=False, verdict=None)]
    out = _with_result(session, "s5", nxt)
    assert out.beats[0].say.startswith("La bonne réponse, c'était la A.")


# --- 3. notation and markdown (44, 45) -----------------------------------------------------------


@pytest.mark.parametrize(
    ("text", "board"),
    [
        ("le poids θ_j du modèle", "le poids $\\theta_j$ du modèle"),
        ("l'erreur ε^(i)", "l'erreur $\\varepsilon^{(i)}$"),
        ("x_{j}^{(i)} et x^(i)_j", "$x_j^{(i)}$ et $x_j^{(i)}$"),
        ("le *bootstrap aggregating*", "le bootstrap aggregating"),
        ("**gras** gardé", "**gras** gardé"),
        ("$x_j$ déjà écrit, {{a_b}}", "$x_j$ déjà écrit, {{a_b}}"),
        ("2 * 3 * 4 et snake_case", "2 * 3 * 4 et snake_case"),
    ],
)
def test_board_texts_are_written_as_a_teacher_writes(text: str, board: str) -> None:
    assert board_text(text) == board


def test_spoken_sentences_lose_every_mark_and_the_step_is_mended() -> None:
    assert spoken("Le *bootstrap aggregating*, en **gras**.") == (
        "Le bootstrap aggregating, en gras."
    )
    from tests.test_s08p import lesson, text

    raw = lesson([text("t_a", "Le gradient selon θ_j, *pas à pas*.")])
    raw["steps"][0]["beats"][0]["say"] = "On dérive selon *θ_j*."
    fixes: list = []
    from app.scenario.check import validate_header

    header = validate_header(raw["header"])
    step = validate_step(raw["steps"][0], header, [], fixes)
    assert step.beats[0].say == "On dérive selon θ_j."
    assert step.beats[0].do[0].el.text == "Le gradient selon $\\theta_j$, pas à pas."
    assert any("notation" in f[2] or "markdown" in f[2] for f in fixes)


# --- 4. an indexed answer judged right (43) ------------------------------------------------------


@pytest.mark.parametrize("given", ["x_j^(i)", "x_{j}^{(i)}", "x(i)j", "x^(i)_j", "x_j_i"])
@pytest.mark.parametrize("expected", ["x_j^(i)", "x_j_i", "x_ji"])
def test_an_indexed_answer_is_right_however_written(expected: str, given: str) -> None:
    verdict = check_answer(SimpleNamespace(type="expr", value=expected), given)
    assert verdict.correct, (expected, given)


def test_an_indexed_answer_with_other_indices_stays_wrong() -> None:
    want = SimpleNamespace(type="expr", value="(theta_0 + theta_1*x_1_i - y_i)*x_j_i")
    assert check_answer(want, "(θ_0 + θ_1 x_1^(i) - y^(i)) x_j^(i)").correct
    assert not check_answer(want, "(θ_0 + θ_1 x_1^(i) - y^(i)) x_i^(j)").correct
    assert indexed("x^2 + x^(2)") == "x^2 + x^(2)"  # a power stays a power


# --- 5. the start of a long TD, measured (42) ----------------------------------------------------


def _slow_drawing(monkeypatch, seconds: float) -> None:
    import app.routes.entree as route

    real = route.render_pages

    def slow(doc, numbers, *a, **k):
        time.sleep(seconds)
        return real(doc, numbers, *a, **k)

    monkeypatch.setattr(route, "render_pages", slow)


def test_the_td_start_never_waits_for_the_pages_of_the_pin(client, monkeypatch, caplog):  # noqa: F811
    import app.routes.entree as route

    blocks = [{"kind": "exercice", "title": "Exercise 6", "start": "Exercise 6"}]
    reader, _, _ = scripted([blocks_answer(blocks)])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    # D4: a drawing of 8 s (was 1.5 s) and 5 s of slack (was 1 s): on a loaded machine (xdist,
    # CI) or a cold process (the test alone) the first step comes ~3 s after the reading;
    # waiting for the pages of the pin still costs 8 s, beyond the slack
    _slow_drawing(monkeypatch, 8.0)
    slack = 5.0
    assert len(TD) > 6 or len(pdf_with_text(TD)) > 0
    t0 = time.monotonic()
    body = _upload(client, pdf_with_text(TD), "td.pdf", attendre="false").json()
    card = time.monotonic() - t0
    assert body["status"] == "apercu" and len(body["choix"]) == 4
    assert card < slack, f"choice card after {card:.1f} s"
    with client, caplog.at_level(logging.INFO, logger="app"):
        events = _start(client, lecture=body["id"], exercice=1)
        stages = {}
        for r in caplog.records:
            m = re.match(r"start \w+: (.+?) at ([\d.]+) s", r.getMessage())
            if m:
                stages[m[1]] = float(m[2])
        # before R4 the reading waited for the pages of the pin (here 8 s)
        assert stages["lecture"] < slack, stages
        assert stages["1re étape"] < stages["lecture"] + slack, stages
        source = next(e for e in events if e["type"] == "lecture")  # G2: after `progression`
        assert source["pages"] and source["thumbnail"].endswith("/page/4")
        image = client.get(source["thumbnail"].removeprefix("/api"))  # waits for the drawing
        assert image.status_code == 200 and image.headers["content-type"] == "image/jpeg"


def test_a_notion_lesson_never_waits_for_the_notions_of_the_end_card(client, monkeypatch):  # noqa: F811
    import app.routes.entree as route
    import app.routes.generation as gen

    blocks = [{"kind": "cours", "title": "Bagging", "start": "Ensemble learning Bagging"}]
    reader, _, _ = scripted([blocks_answer(blocks)])
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)

    async def slow_names(*args, **kwargs):
        await asyncio.sleep(2.0)
        return ["Boosting (boosting)", "Forêts aléatoires (random forests)"], []

    monkeypatch.setattr(route, "name_notions", slow_names)
    demande = "c'est quoi le bagging ?"
    with client:
        body = _upload(client, pdf_with_text(COURSE), "cm3.pdf", attendre="false", demande=demande)
        t0 = time.monotonic()
        events = _start(client, lecture=body.json()["id"], demande=demande)
        took = time.monotonic() - t0
        source = next(e for e in events if e["type"] == "lecture")
        assert "Boosting (boosting)" not in source["notions"]  # the code's titles at once
        sid = events[0]["id"]
        for _ in range(40):  # then sent once named (event `notions`, kept for a reload)
            state = gen._FIL[sid][0]
            if "Boosting (boosting)" in (state.source or {}).get("notions", []):
                break
            time.sleep(0.1)
        assert "Boosting (boosting)" in gen._FIL[sid][0].source["notions"]
        feed = gen._FEEDS[sid]
        assert any(e.get("type") == "notions" for e in feed.events) or took < 1.9
    assert isinstance(gen._FIL[sid][0], FilSession)
