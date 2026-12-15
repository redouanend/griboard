"""S08k2: `comparer --fil` with the simulated student (no API call)."""

import json
from pathlib import Path

import pytest

from app.generation.fil_compare import compare_fil
from app.providers.registry import ModelSpec, get_registry
from app.providers.simulated import SimulatedLLM
from tests.test_generation import limited


class _Spy:
    """The simulated model, keeping each request (forced format or not)."""

    def __init__(self) -> None:
        self.sim = SimulatedLLM()
        self.llm = limited(self.sim)
        self.schemas: list[bool] = []

    def __call__(self, spec: ModelSpec):
        spy = self

        class _Wrapped:
            async def complete(self, request):
                spy.schemas.append(request.schema is not None)
                return await spy.llm.complete(request)

            def stream(self, request):
                spy.schemas.append(request.schema is not None)
                return spy.llm.stream(request)

        return _Wrapped()


@pytest.mark.parametrize("forced", [True, False])
async def test_compare_fil_plays_the_simulated_student(tmp_path: Path, forced: bool) -> None:
    registry = get_registry()
    assert not registry.get("haiku").forced  # S08m: format_force = false in modeles.toml
    spy = _Spy()
    rows, complete = await compare_fil(
        registry,
        ["haiku"],
        [1],
        tmp_path,
        budget_usd=1.0,
        llm_for=spy,
        forced=forced,
        say=lambda _: None,
    )
    assert complete and len(rows) == 1
    slug, f = rows[0]
    assert slug == ("haiku-fil" if forced else "haiku-fil-sans-format")
    assert f.status == "valide" and f.forced is forced
    # right answer at the 1st question: kept; wrong + « Je ne sais pas » at the 2nd: thrown
    # away; S13: lesson 1 (odd): an intervention off the topic, refocused (no mini-step)
    # Q4: any wrong answer throws the prepared step away (the simulated judge says « faux »
    # to some right sentences): at least the one of the 2nd question
    # R45: « Je ne sais pas » after the wrong answer keeps it too (a take-up, Q5)
    assert f.minis == 0 and f.discarded == 0
    assert f.forme == "recentrer" and f.suite == "garder" and f.intervene_cost_usd > 0
    assert f.cost_usd > 0 and f.calls >= f.steps and len(f.delays_s) == len(f.waits_s) > 0
    assert f.minutes > 0
    # the start is never forced; the steps are, unless --sans-format-force
    assert spy.schemas[0] is False and any(spy.schemas[1:]) is forced
    lesson = json.loads((tmp_path / slug / f.file).read_text(encoding="utf-8"))
    assert "q1" not in [s["id"] for s in lesson["steps"]]
    # one row in the main table, the start table (S11g2), the judgements, the interventions
    synthesis = (tmp_path / "SYNTHESE-FIL.md").read_text(encoding="utf-8")
    assert synthesis.count(f"| {slug} |") == 4 and "## Démarrage (S11g2)" in synthesis
    assert "## Interventions (S13)" in synthesis and "hors sujet | recentrer" in synthesis
    # S12: the two answers judged (a sentence: the code cannot read it, the model judges)
    assert "## Jugements (S12)" in synthesis
    # R7: a question per step (introduction and « À retenir » apart): all judged
    assert f.judged >= 2 and f.judged_model >= 1 and f.judge_cost_usd > 0
    assert len(f.verdicts) == f.judged and f.verdicts[1].startswith("faux")
    assert 0 <= f.header_s <= f.step1_s and f.start_said_s > 0
    assert (tmp_path / "journal.jsonl").exists()
    assert f.voice_min > 0  # S08l: length estimated from the voice


async def test_compare_fil_intervention_with_a_calculation(tmp_path: Path) -> None:
    """S13: an even lesson: the student asks for a calculation: a mini-step on the board after
    step 3, the prepared step kept."""
    rows, complete = await compare_fil(
        get_registry(),
        ["haiku"],
        [2],
        tmp_path,
        budget_usd=1.0,
        llm_for=_Spy(),
        say=lambda _: None,
    )
    assert complete
    slug, f = rows[0]
    assert f.status == "valide" and f.forme == "tableau" and f.minis == 1 and f.suite == "garder"
    lesson = json.loads((tmp_path / slug / f.file).read_text(encoding="utf-8"))
    assert [s["id"] for s in lesson["steps"]][3] == "q1"  # the mini-step after step 3
    synthesis = (tmp_path / "SYNTHESE-FIL.md").read_text(encoding="utf-8")
    assert "| calcul | tableau |" in synthesis


async def test_compare_fil_alternates_the_forced_format(tmp_path: Path) -> None:
    rows, complete = await compare_fil(
        get_registry(),
        ["haiku"],
        [1, 2, 3],
        tmp_path,
        budget_usd=1.0,
        llm_for=_Spy(),
        alternate=True,
        say=lambda _: None,
    )
    assert complete
    assert [(slug, f.num, f.forced) for slug, f in rows] == [
        ("haiku-fil", 1, True),
        ("haiku-fil-sans-format", 2, False),
        ("haiku-fil", 3, True),
    ]
    synthesis = (tmp_path / "SYNTHESE-FIL.md").read_text(encoding="utf-8")
    assert "| format forcé |" in synthesis and "| non |" in synthesis
