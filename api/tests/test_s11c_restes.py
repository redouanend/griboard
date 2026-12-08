"""S11c: the leftovers of S08p (start cut before its header, case of the first letter)."""

import copy

from app.generation.fil import FilGenerator, FilSession
from app.providers.simulated import ScriptedLLM, _long_enough
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_generation import RAW as _RAW
from tests.test_s08p import StallingLLM, _marked

RAW = _long_enough(copy.deepcopy(_RAW))
START = dumps({"header": RAW["header"], "steps": [RAW["steps"][0]]})


class CutThenScripted(StallingLLM):
    """The stream stops before the header (lesson 08), then whole answers from a script."""

    def __init__(self, replies: list[str]) -> None:
        self.script = ScriptedLLM(replies=replies)

    async def complete(self, request):
        return await self.script.complete(request)


def _cut_generator(main_replies: list[str], backup_replies: list[str]):
    from app.config import Settings
    from app.providers.limits import CallLimiter
    from app.providers.llm import LimitedLLM

    s = Settings(_env_file=None, provider_timeout_s=0.05, llm_first_chunk_timeout_s=0.05)
    main = LimitedLLM(CutThenScripted(main_replies), CallLimiter.from_settings("llm", s))
    backup = limited(ScriptedLLM(replies=backup_replies))
    g = FilGenerator(
        HAIKU, SONNET, llm_for=lambda spec: main if spec is HAIKU else backup, system="S"
    )
    return g, backup


async def test_a_start_cut_before_its_header_is_tried_again() -> None:
    g, backup = _cut_generator([START], [])
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    assert [e["type"] for e in events] == ["header", "step", "end"]
    assert events[-1]["status"] == "valide"
    assert [r.attempt for r in g.records] == ["debut", "debut:nouvelle_tentative"]
    assert g.records[-1].outcome == "valide" and g.records[-1].role == "scenario"
    assert not backup.inner.requests


async def test_then_the_fallback_model() -> None:
    g, backup = _cut_generator(["pas de JSON"], [START])
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    assert events[-1]["status"] == "valide"
    assert [r.attempt for r in g.records] == [
        "debut",
        "debut:nouvelle_tentative",
        "debut:escalade",
    ]
    assert g.records[-1].role == "escalade" and g.records[-1].model == SONNET.name
    assert session.steps[0].id == RAW["header"]["plan"][0]["id"]


async def test_both_fail_the_lesson_fails() -> None:
    g, _ = _cut_generator([""], [""])
    events = [e async for e in g.start(FilSession(REQUEST))]
    assert events[-1]["status"] == "echec"
    assert len(g.records) == 3


# --- the first letter of a piece of text -----------------------------------------------------

# Real message: "'Équilibrer les charges' is not in the text" (the text says « équilibrer »)


def test_the_case_of_the_first_letter_is_ignored() -> None:
    report = _marked("Il faut équilibrer les charges avant tout.", "Équilibrer les charges")
    assert report.ok, report.errors
    assert report.scenario.steps[0].beats[1].do[0].text == "équilibrer les charges"
    report = _marked("Équilibrer les charges, voilà le but.", "équilibrer les charges")
    assert report.ok, report.errors


def test_another_case_inside_is_still_refused() -> None:
    report = _marked("Il faut équilibrer les charges.", "équilibrer Les charges", "mark")
    assert not report.ok


# --- the saved lesson 15 of the control measure ------------------------------------------------

# Accepted step by step au fil, refused by the recipe once saved: "steps[0].beats[0].do: at most
# 12 actions per beat" (its figure's items are saved flattened, one draw each).


def test_a_saved_lesson_with_flattened_figures_stays_valid() -> None:
    import json
    from pathlib import Path

    from app.scenario.validate import validate_scenario

    path = Path(__file__).parent / "fixtures" / "s11c-15-premiere-guerre.json"
    raw = json.loads(path.read_text(encoding="utf-8"))
    assert len(raw["steps"][0]["beats"][0]["do"]) > 12
    report = validate_scenario(raw)
    assert report.ok, report.errors
