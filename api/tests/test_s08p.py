"""S08p: small fixes after the control measure (comparaison-v5-fil3), each one tested from the
real message of the journal. No paid call."""

import asyncio
import copy
import json
from collections.abc import AsyncIterator

from app.config import Settings
from app.generation.extract import extract_json_fixed
from app.generation.fil import FilGenerator, FilSession
from app.generation.journal import CallRecord
from app.providers.limits import CallLimiter
from app.providers.llm import LimitedLLM, LLMRequest, LLMResponse
from app.providers.simulated import ScriptedLLM, _long_enough
from app.scenario.slips import fix_slips, normal_id
from app.scenario.validate import validate_scenario, validate_step
from tests.test_cahier import figure, lesson, text
from tests.test_generation import HAIKU, REQUEST, dumps, limited
from tests.test_generation import RAW as _RAW

RAW = _long_enough(copy.deepcopy(_RAW))


# --- 1. JSON followed by extra data ----------------------------------------------------------

# Real message (journal.jsonl, 3 times): "schema: unreadable: invalid JSON: Extra data at char 1040"


def test_extra_data_after_the_object_keeps_the_first_object() -> None:
    step = {"step": {"id": "s2", "kind": "explain"}}
    for tail in ["\n}", '\n{"step": {"id": "s3"}}', "\n} Voilà l'étape."]:
        value, repaired = extract_json_fixed(dumps(step) + tail)
        assert value == step
        assert repaired == ["extra data after the JSON object left out"]
    assert extract_json_fixed(dumps(step) + "\nVoilà l'étape.") == (step, [])  # as before


async def test_extra_data_is_a_fix_not_a_repair_au_fil() -> None:
    header, steps = RAW["header"], RAW["steps"]
    script = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [steps[0]]}),
            dumps({"step": steps[1]}) + "\n}",  # a stray bracket after the answer
        ]
    )
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.next_step(session, header["plan"][0]["id"], [])
    assert len(script.requests) == 2  # no repair call
    assert g.records[-1].outcome == "valide" and g.records[-1].fixes >= 1


# --- 2. `overlaps` in a beat or on an element -------------------------------------------------

# Real messages: "schema: steps[0].beats[2].overlaps: Extra inputs are not permitted" (4 times)
# and "schema: steps[0].beats[0].do[2].el{scene}.overlaps: Extra inputs are not permitted"

OVERLAP = {"ids": ["fig", "lbl"], "why": "l'étiquette est sur la figure"}


def _two_texts() -> dict:
    return lesson([text("a"), text("b", "Une autre ligne.")])


def test_overlaps_in_a_beat_go_up_to_the_step() -> None:
    raw = _two_texts()
    raw["steps"][0]["beats"][0]["overlaps"] = [OVERLAP]
    fixes = fix_slips(raw["steps"][0])
    step = raw["steps"][0]
    assert step["overlaps"] == [OVERLAP] and "overlaps" not in step["beats"][0]
    assert fixes == [("s1", "", "`overlaps` moved from a beat to the step")]


def test_overlaps_on_an_element_go_up_to_the_step() -> None:
    raw = lesson([figure("scene", [], overlaps=[["fig", "lbl"]])])
    fixes = fix_slips(raw["steps"][0])
    assert raw["steps"][0]["overlaps"] == [{"ids": ["fig", "lbl"], "why": "superposition voulue"}]
    assert "overlaps" not in raw["steps"][0]["beats"][0]["do"][0]["el"]
    assert fixes[0][1] == "scene"


def test_a_step_with_overlaps_in_a_beat_is_valid() -> None:
    raw = _two_texts()
    raw["steps"][0]["beats"][0]["overlaps"] = [{"ids": ["a", "b"], "why": "voulu"}]
    report = validate_scenario(raw)
    assert report.ok, report.errors
    assert report.scenario.steps[0].overlaps[0].ids == ("a", "b")
    assert any("`overlaps` moved" in f.msg for f in report.fixes)


# --- 3. ids with capitals or `__` -------------------------------------------------------------

# Real messages: "schema: steps[0].beats[0].do[4].el{appuiA}.items[0]{appuiA__1}.id: String
# should match pattern '^[a-z][a-z0-9_]{0,31}$'" (3 times), "el{f_mA}.id", "el{f_E}.id"


def test_normal_id() -> None:
    assert normal_id("appuiA") == "appuia"
    assert normal_id("f_E") == "f_e"
    assert normal_id("Appui__A") == "appui_a"
    assert normal_id("appui_a") is None  # already valid
    assert normal_id("1abc") is None and normal_id("é") is None


def test_a_use_with_capitals_is_renamed_with_its_references() -> None:
    use = {"type": "use", "id": "appuiA", "symbol": "lib:appui_simple", "x": 200, "y": 150}
    raw = lesson(
        [figure("scene", [use]), text("f_mA", "La réaction en A.")],
        [{"do": "circle", "id": "appuiA"}, {"do": "underline", "id": "f_mA"}],
    )
    report = validate_scenario(raw)
    assert report.ok, report.errors
    _, appui, formula = (a.el for a in report.scenario.steps[0].beats[0].do)
    assert [appui.id, formula.id] == ["appuia", "f_ma"]
    assert all(i.id.startswith("appuia__") for i in appui.items)
    marks = report.scenario.steps[0].beats[1].do
    assert [m.id for m in marks] == ["appuia", "f_ma"]
    assert any(f.msg == "id 'appuiA' written 'appuia'" for f in report.fixes)


def test_a_later_step_may_still_write_the_old_id() -> None:
    raw = lesson([text("f_E", "La tension E.")])
    first = validate_scenario(raw)
    assert first.ok, first.errors
    later = {
        "id": "s2",
        "kind": "explain",
        "beats": [{"say": "On la souligne.", "do": [{"do": "underline", "id": "f_E"}]}],
    }
    header = first.scenario.header.model_copy(
        update={"plan": [*first.scenario.header.plan, first.scenario.header.plan[0]]}
    )
    header.plan[1] = header.plan[1].model_copy(update={"id": "s2"})
    report = validate_step(later, header, first.scenario.steps)
    assert report.ok, report.errors
    assert report.step.beats[0].do[0].id == "f_e"


def test_texts_are_never_renamed() -> None:
    raw = lesson([text("t_a", "Le point A et f_E.")])
    fix_slips(raw["steps"][0])
    # R4: never renamed; the indexed quantity is written as a formula (notation.py)
    assert raw["steps"][0]["beats"][0]["do"][0]["el"]["text"] == "Le point A et $f_E$."


# --- 4. a piece of text found by a loose comparison -------------------------------------------

# Real messages: "'plus τ est grand, plus le condensateur met de temps à se charger' is not in
# the text (bold marks ** left out, spaces as written) ('t_concl')", "'R_A = 20 kN et R_B = 10
# kN' is not in the text"


def _marked(words: str, piece: str, kind: str = "underline") -> object:
    raw = lesson([text("t_concl", words)], [{"do": kind, "id": "t_concl", "text": piece}])
    return validate_scenario(raw)


def test_typographic_quotes_and_bold_marks_are_ignored() -> None:
    report = _marked(
        "Donc **plus τ est grand**, plus le condensateur met de temps à se charger.",
        "**plus τ est grand, plus le condensateur met de temps à se charger",
    )
    assert report.ok, report.errors
    piece = report.scenario.steps[0].beats[1].do[0].text
    assert piece == "plus τ est grand, plus le condensateur met de temps à se charger"
    report = _marked("C’est l’instant où « tout bascule ».", "C'est l'instant où \"tout bascule\"")
    assert report.ok, report.errors
    assert report.scenario.steps[0].beats[1].do[0].text == "C’est l’instant où « tout bascule »"


def test_spaces_are_ignored() -> None:
    report = _marked("On trouve R_A =  20 kN et R_B=10 kN.", "R_A = 20 kN et R_B = 10 kN")
    assert report.ok, report.errors
    # R4: the indexed names written as formulas, in the text and in the piece alike
    assert report.scenario.steps[0].beats[1].do[0].text == "$R_A$ = 20 kN et $R_B$=10 kN"
    assert any("read" in f.msg for f in report.fixes)


def test_a_piece_really_absent_is_still_refused() -> None:
    # SN2: a late underline that is wrong is left out; a fluo mark is still refused
    report = _marked("Le condensateur se charge.", "se décharge", "mark")
    assert not report.ok
    assert any("is not in the text" in e.msg for e in report.errors)


# --- 5. every failed call keeps its message ---------------------------------------------------

# Real record of 08 (journal.jsonl): outcome "invalide", error_messages [], escalation_reason
# "haiku: erreur du fournisseur (llm:anthropic: wait for next chunk exceeded 60.0s)", 161 s


class StallingLLM:
    """Streams the start of an answer, then stalls (lesson 08 of the control measure)."""

    name = "stalling"

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return LLMResponse("", model="stalling")  # S11c: the new attempt is empty too

    async def stream(self, request: LLMRequest) -> AsyncIterator[str | LLMResponse]:
        yield '{"header": {"version": 1,'
        await asyncio.sleep(5)
        yield "}"


async def test_a_stalled_start_is_logged_with_its_message() -> None:
    s = Settings(_env_file=None, provider_timeout_s=0.05, llm_first_chunk_timeout_s=0.05)
    llm = LimitedLLM(StallingLLM(), CallLimiter.from_settings("llm", s))
    g = FilGenerator(HAIKU, llm_for=lambda spec: llm, system="SYSTEM")
    events = [e async for e in g.start(FilSession(REQUEST))]
    assert events[-1]["status"] == "echec"
    record, again = g.records  # S11c: the stalled start, then one new attempt
    assert again.attempt == "debut:nouvelle_tentative" and again.outcome == "invalide"
    assert record.outcome == "erreur" and record.errors == 1
    (msg,) = record.error_messages
    assert "wait for next chunk exceeded" in msg and "25 characters received" in msg


async def test_an_empty_start_is_logged() -> None:
    llm = limited(ScriptedLLM(replies=["", ""]))  # S11c: the new attempt is empty too
    g = FilGenerator(HAIKU, llm_for=lambda spec: llm, system="SYSTEM")
    events = [e async for e in g.start(FilSession(REQUEST))]
    assert events[-1]["status"] == "echec"
    assert g.records[0].outcome == "erreur"
    assert g.records[0].error_messages == ["provider: empty answer"]


def test_every_failed_call_has_a_message() -> None:
    record = CallRecord(
        "l", "scenario", "haiku", "id", "s2", outcome="erreur", escalation_reason="x"
    )
    assert record.error_messages == ["provider: x"]
    assert CallRecord("l", "scenario", "haiku", "id", "s2", outcome="valide").error_messages == []
    back = CallRecord(**json.loads(json.dumps(record.__dict__)))
    assert back.error_messages == ["provider: x"]
