"""R11: corrections of Redouane's test of 10/12, 18 h 28 (feedback 70 to 77). No paid call:
scripted or simulated models only.

1. Board: the first beat sent alone is never written again when step 1 comes (70); a removal
   that guts a figure (more than 3 of its elements) or leaves an arrow toward nothing takes the
   whole figure out (71, the journal's step 1: 12 elements `fl_*` left out).
2. Questions: a question while a step plays (or while its question awaits the answer) is cut
   there, the page plays at once (72); `/suite` about a step a mini-step was inserted after
   meanwhile answers after the mini-step (the 422 « not the step being played »); « Non » never
   opens the answer to a question (73).
3. Start: a notion of a course with a text layer starts on the text of its first pages, the
   model reads the whole part beside it (75); the warm-up gives way to a starting lesson (77).
"""

from __future__ import annotations

import asyncio
import copy

from app.generation import coherence
from app.generation.fil import (
    BACK_TO_QUESTION,
    FIL_FIRST_KEPT,
    FilGenerator,
    FilSession,
    _split,
    chained,
)
from app.generation.judge import _Decided
from app.providers.simulated import ScriptedLLM
from app.scenario.drop import (
    WITHOUT_FIGURE,
    broken_figures,
    definitions,
    keep_without,
    with_first_beat,
)
from app.scenario.models import Step
from app.scenario.validate import validate_step
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_judge import client  # noqa: F401 - fixture
from tests.test_r5_mise_en_page import RAW, context, with_schema

# --- 1. the board -----------------------------------------------------------------------------


def _box(i: int, x: float, y: float, bad: bool = False) -> dict:
    box = {"type": "rect", "id": f"fl_a{i}", "x": x, "y": y, "w": 90, "h": 50, "fill": "#D6E4F0"}
    if bad:
        box["rx"] = 500  # refused (schema): the box goes
    return box


def _label(i: int) -> dict:
    el = {"type": "text", "id": f"fl_t{i}", "text": f"Modèle {i}", "size": "s"}
    el["at"] = {"near": f"fl_a{i}", "side": "below", "gap": 4}
    return {"do": "draw", "el": el}


def _arrow(name: str, y: float) -> dict:
    return {"type": "arrow", "id": f"fl_tr_{name}", "x1": 110, "y1": y, "x2": 400, "y2": 145}


def journal_step() -> dict:
    """Like step 1 of the journal (feedback 71): a flow of boxes, labels and arrows `fl_*`, six
    boxes refused: 12 elements left out (boxes and their labels), the arrows left behind."""
    items = [_box(i, 20 + 140 * (i // 3), 20 + 100 * (i % 3), bad=True) for i in range(6)]
    items += [_box(6, 420, 120)]
    items += [_arrow(c, y) for c, y in zip("abc", (45, 145, 245), strict=True)]
    return with_schema(*[_label(i) for i in range(6)], items=items)


def test_the_journal_s_step_1_loses_its_whole_figure_never_12_of_its_elements() -> None:
    header, previous = context()
    step = journal_step()
    report = validate_step(step, header, previous)
    assert not report.ok and {e.type for e in report.errors} == {"schema"}
    kept = keep_without(step, header, previous, report)
    assert kept is not None and kept.report.ok
    assert kept.figures == ["f_schema"]
    ids = {i for i in definitions(kept.report.step.model_dump(mode="json", by_alias=True))}
    assert not any(i.startswith("fl_") for i in ids)  # no arrow toward nothing, no box half there
    # the beat that only showed the schema tells it simply (its voice kept)
    assert kept.report.step.beats[-1].say == WITHOUT_FIGURE
    # before the last attempt: never a whole figure, the step is asked again (a repair)
    assert keep_without(step, header, previous, report, figures=False, max_elements=3) is None


def test_an_arrow_left_toward_a_box_left_out_takes_its_figure_out() -> None:
    header, previous = context()
    items = [_box(1, 20, 20, bad=True), _box(2, 20, 120), _box(3, 420, 120)]
    items += [_arrow("a", 45), _arrow("b", 145)]
    step = with_schema(items=items)
    report = validate_step(step, header, previous)
    kept = keep_without(step, header, previous, report)
    assert kept is not None and kept.figures == ["f_schema"]
    assert "fl_tr_a" in kept.dropped


def test_a_box_without_arrow_goes_alone() -> None:
    header, previous = context()
    items = [_box(1, 20, 20), _box(2, 20, 120, bad=True), _box(3, 420, 120), _arrow("a", 45)]
    step = with_schema(items=items)
    report = validate_step(step, header, previous)
    kept = keep_without(step, header, previous, report, figures=False, max_elements=3)
    assert kept is not None and kept.dropped == ["fl_a2"] and not kept.figures


def test_broken_figures_counts_the_elements_of_each_figure() -> None:
    step = journal_step()
    before = definitions(step)
    three = ["fl_a0", "fl_t0", "fl_a1"]
    after = copy.deepcopy(step)
    fig = after["beats"][-1]["do"][0]["el"]
    fig["items"] = [i for i in fig["items"] if i["id"] not in three]
    after["beats"][-1]["do"] = [a for a in after["beats"][-1]["do"] if a["el"]["id"] not in three]
    # 3 left out but arrows from fl_a0 and fl_a1 still there: the figure goes
    assert broken_figures(before, three, after) == ["f_schema"]


LIST = {"type": "list", "id": "l_idees", "items": ["Un", "Deux", "Trois"]}
TITLE = {"type": "text", "id": "t0", "text": "Titre"}
FIRST = {"say": "Voici les trois idées.", "do": [{"do": "draw", "el": LIST}]}


def test_the_first_beat_sent_is_put_back_and_never_written_again() -> None:
    raw = {
        "id": "s1",
        "kind": "explain",
        "beats": [
            {
                "say": "Commençons.",
                "do": [{"do": "draw", "el": {"type": "text", "id": "t0", "text": "Titre"}}],
            },
            {
                "say": "Les voici.",
                "do": [
                    {
                        "do": "draw",
                        "el": {"type": "list", "id": "l_new", "items": ["Un", "Deux", "Trois"]},
                    },
                    {"do": "highlight", "id": "l_new"},
                ],
            },
        ],
    }
    step, lines = with_first_beat(raw, FIRST)
    assert step["beats"][0] == FIRST
    later = step["beats"][1]["do"]
    # its own first beat's text goes on, the list written again goes, its gesture to the first
    assert [a.get("el", {}).get("id") for a in later if a["do"] == "draw"] == ["t0"]
    assert {"do": "highlight", "id": "l_idees"} in later
    assert any("written again" in line for line in lines)
    same, none = with_first_beat(step, FIRST)
    assert same == step and none == []


async def test_a_repaired_step_1_starts_with_the_beat_already_sent() -> None:
    header, steps = RAW["header"], RAW["steps"]
    sent = steps[0]["beats"][0]
    wrong = copy.deepcopy(steps[0])
    wrong["id"] = "s9"  # refused whole: the repair writes step 1 again
    again = copy.deepcopy(steps[0])
    # the model writes it again otherwise: another first beat, the figure moved to beat 1
    again["beats"] = [
        {"say": "Commençons par le réservoir.", "do": []},
        {"say": sent["say"], "do": copy.deepcopy(sent["do"][1:])},
        *again["beats"][1:],
    ]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [wrong]}), dumps({"step": again})]
    )
    llms = {HAIKU.name: limited(main), SONNET.name: limited(ScriptedLLM(replies=[]))}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST, mode="expose")
    events = [e async for e in g.start(session)]
    temps = next(e for e in events if e["type"] == "temps")["step"]["beats"][0]
    step = next(e for e in events if e["type"] == "step")["step"]
    assert step["beats"][0] == temps  # the beat played, word for word
    drawn = [a["el"]["id"] for b in step["beats"] for a in b["do"] if a["do"] == "draw"]
    assert len(drawn) == len(set(drawn))  # nothing written twice
    assert FIL_FIRST_KEPT in main.requests[1].messages[-1].content


# --- 2. questions ---------------------------------------------------------------------------


def _question_step() -> Step:
    header, previous = context()
    s2 = validate_step(RAW["steps"][1], header, previous)
    report = validate_step(RAW["steps"][2], header, [*previous, s2.step])
    assert report.ok and report.step.question is not None, [str(e) for e in report.errors]
    return report.step


def test_a_question_step_is_cut_where_the_student_asks() -> None:
    one = _question_step()
    beat = one.beats[0].model_copy(update={"do": []})
    step = one.model_copy(update={"beats": [*one.beats, beat, beat]})
    head, tail = _split(step, "q1", 1)
    assert head.kind == "explain" and head.question is None and len(head.beats) == 2
    assert tail.id == "q1t" and tail.question == step.question and len(tail.beats) == 1
    # cut on its last beat: the rest is « Revenons à la question. » and the question
    head, tail = _split(one, "q1", 0)
    assert [b.say for b in tail.beats] == [BACK_TO_QUESTION] and tail.kind == "question"
    # asked while its question awaits the answer: the question comes back after the page
    head, tail = _split(step, "q1", None, waiting=True)
    assert len(head.beats) == len(step.beats)
    assert [b.say for b in tail.beats] == [BACK_TO_QUESTION] and tail.question is not None
    assert _split(step, "q1", None) is None  # elsewhere (its solution): after the step


def test_suite_about_a_step_a_mini_step_followed_goes_after_the_mini_step() -> None:
    session = FilSession(REQUEST, mode="expose")
    header, previous = context()
    session.steps = [previous[0]]
    first = previous[0]
    q1 = first.model_copy(update={"id": "q1"})
    q1t = first.model_copy(update={"id": "q1t"})
    assert chained(session, "s1") == "s1"
    session.steps = [first, q1, q1t]
    assert chained(session, "s1") == "q1t"
    s2 = first.model_copy(update={"id": "s2"})
    session.steps = [first, s2]
    assert chained(session, "s1") == "s1"  # a step of the plan after it: refused as before


def _decided(dit: str, intentions: list[str], verdict: str = "") -> _Decided:
    return _Decided.model_construct(dit=dit, intentions=intentions, verdict=verdict)


def test_a_question_is_never_answered_non() -> None:
    out = _decided("Non, on tire avec remise pour varier les échantillons.", ["question_cours"])
    fixed = coherence.without_no(out, "pourquoi avec remise ?")
    assert fixed == "On tire avec remise pour varier les échantillons."
    # « non » stays for a wrong answer or a false statement
    wrong = _decided("Non, c'est 4.", ["reponse_eleve"], "faux")
    assert coherence.without_no(wrong, "c'est 5 ?") is None
    claim = _decided("Non, le bagging tire avec remise.", ["objection"])
    assert coherence.without_no(claim, "le bagging tire sans remise") is None
    assert (
        coherence.without_no(_decided("Non seulement…", ["question_cours"]), "pourquoi ?") is None
    )
    assert not coherence.early_ok("Non, on tire avec remise.", None, "pourquoi avec remise ?")
    assert coherence.early_ok("On tire avec remise.", None, "pourquoi avec remise ?")


# --- 3. the start -----------------------------------------------------------------------------


def test_the_warm_up_gives_way_to_a_starting_lesson(monkeypatch) -> None:
    from app import warm

    done: list[str] = []
    monkeypatch.setattr(warm, "pieces", lambda: [(n, lambda n=n: done.append(n)) for n in "abc"])
    monkeypatch.setattr(warm, "_POLL_S", 0.01)
    monkeypatch.setattr(warm, "QUIET_S", 0.05)  # R14: and a short quiet time after it
    monkeypatch.setattr(warm, "_last_active", float("-inf"))

    async def run() -> None:
        with warm.starting():
            task = asyncio.create_task(warm.warm())
            await asyncio.sleep(0.1)
            assert done == []  # nothing while the lesson starts
        await asyncio.wait_for(task, 2)

    asyncio.run(run())
    assert done == ["a", "b", "c"]


def up_of(gen, events: list[dict]):
    session, _ = gen._FIL[events[0]["id"]]
    from app.entree import store

    return next(u for u in store._UPLOADS.values() if u.raw_start)


def test_a_notion_with_text_starts_on_its_raw_text(client, monkeypatch) -> None:  # noqa: F811
    import time

    import app.routes.entree as route
    import app.routes.generation as gen
    from tests.test_c4_depart import DEMANDE, LONG, PagedReader, _lesson
    from tests.test_s09 import _upload, pdf_with_text

    reader = PagedReader(per_page=0.05)
    monkeypatch.setattr(route, "reader_for", lambda *a, **k: reader, raising=False)
    with client:
        up = _upload(client, pdf_with_text(LONG), "cm3.pdf", attendre="false", demande=DEMANDE)
        events = _lesson(client, lecture=up.json()["id"], demande=DEMANDE)
        assert events[-1]["status"] == "valide", events[-1]
        # nothing to wait for: no « Je lis ton cours » (G2), the pages of the start told anyway
        assert "progression" not in [e["type"] for e in events]
        assert gen.reading_progress(up_of(gen, events))["pages"] == [5, 6]
        # the model read the whole part once, beside the start: never the first pages first
        assert reader.reads == [[4, 5, 6, 7, 8, 9, 10, 11, 12]]
        sid = events[0]["id"]
        session, _ = gen._FIL[sid]
        assert "part 0" in session.request.source and "part 5" not in session.request.source
        for _ in range(50):
            if session.rest_text:
                break
            time.sleep(0.05)
        assert "part 5" in session.rest_text


# the simulated bench (C4's), with the start on the raw text
def test_the_simulated_start_on_the_raw_text(client, monkeypatch, tmp_path) -> None:  # noqa: F811
    from tests.test_c4_depart import _bench

    before = _bench(client, monkeypatch, tmp_path, document=True, after=True)
    after = _bench(client, monkeypatch, tmp_path, document=True, after=True, raw=True)
    print("\nR11 notion d'un cours long : C4, puis départ sur le texte brut")
    for key in before:
        print(f"  {key:22} C4 {before[key]!s:>6}   R11 {after[key]!s:>6}")
    assert after["pages lues"] < 1.0, after
    assert after["plan"] < before["plan"] - 3, (before, after)
    assert after["1er mot joué"] <= before["1er mot joué"], (before, after)
