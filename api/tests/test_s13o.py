"""S13o: a step sent to the browser can always be prepared (cause of a stop of 04/12/2026)."""

import pytest

from app.generation import fil as fil_module
from app.generation.fil import FilGenerator, FilSession
from app.providers.simulated import ScriptedLLM
from app.scenario.prepare import preparation_problems
from app.scenario.report import Problem
from tests.test_fil import RAW
from tests.test_generation import HAIKU, REQUEST, dumps, limited


async def test_a_step_the_preparation_would_refuse_is_repaired_before_it_is_sent(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    header, step1, step2 = RAW["header"], RAW["steps"][0], RAW["steps"][1]
    calls: list[list[str]] = []

    def refuse_once(h: dict, steps: list[dict]) -> list[Problem]:
        calls.append([s["id"] for s in steps])
        if len(calls) == 2:  # step 2, first answer: refused by the preparation
            return [Problem("schema", "s2", "beats[3]", (), "at most 12 actions per beat")]
        return preparation_problems(h, steps)

    monkeypatch.setattr(fil_module, "preparation_problems", refuse_once)
    llm = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [step1]})] + [dumps({"step": step2})] * 2
    )
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(llm), system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    out = await g.next_step(session, "s1", [])
    assert out["step"]["id"] == "s2"
    assert calls == [["s1"], ["s1", "s2"], ["s1", "s2"]]  # every step, with those before it
    assert [r.outcome for r in g.records[1:]] == ["invalide", "valide"]
    assert "at most 12 actions per beat" in llm.requests[2].messages[-1].content


def test_the_steps_of_the_simulated_lesson_can_be_prepared_as_sent() -> None:
    from app.scenario.validate import validate_scenario

    report = validate_scenario(RAW)
    assert report.ok
    dump = lambda m: m.model_dump(mode="json", exclude_unset=True, by_alias=True)  # noqa: E731
    assert (
        preparation_problems(dump(report.scenario.header), [dump(s) for s in report.scenario.steps])
        == []
    )


def test_an_annex_answer_that_writes_nothing_is_repaired() -> None:
    """S13o: the voice explained over an empty annex page: such a mini-step is refused."""
    from app.generation.fil import board_error
    from app.scenario.validate import validate_scenario

    step = validate_scenario(RAW).scenario.steps[0]
    assert board_error(step) == ""
    silent = step.model_copy(
        update={"beats": [b.model_copy(update={"do": []}) for b in step.beats]}
    )
    assert "write on it while you speak" in board_error(silent)
