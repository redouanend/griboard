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
    assert registry.get("haiku").forced  # format_force = true in config/modeles.toml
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
    # right answer at the 1st question: kept; wrong + « Je ne sais pas » at the 2nd and the
    # question at the 3rd step: two prepared steps thrown away, one mini-step
    assert f.minis == 1 and f.discarded == 2
    assert f.cost_usd > 0 and f.calls >= f.steps and len(f.delays_s) == len(f.waits_s) > 0
    assert f.minutes > 0
    # the start is never forced; the steps are, unless --sans-format-force
    assert spy.schemas[0] is False and any(spy.schemas[1:]) is forced
    lesson = json.loads((tmp_path / slug / f.file).read_text(encoding="utf-8"))
    assert [s["id"] for s in lesson["steps"]][3] == "q1"  # the mini-step after step 3
    assert (tmp_path / "SYNTHESE-FIL.md").read_text(encoding="utf-8").count(slug) == 1
    assert (tmp_path / "journal.jsonl").exists()
