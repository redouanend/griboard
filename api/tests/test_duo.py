"""Duo mode (S08c): streamed plan split, architect + executor (`etapes` and `bloc`), repairs by
the executor with the plan of the step, escalation to the architect, costs and delays split by
role, `comparer --modeles duo --simule`.

No real call: scripted and simulated models only.
"""

import copy
import json
from pathlib import Path
from typing import Any

import pytest

from app.config import Settings
from app.generation import compare as cmp
from app.generation.duo import ARCHITECT, ESCALATION, EXECUTOR, DuoGenerator, DuoResult
from app.generation.journal import JsonlJournal
from app.generation.plan import FINAL, HEADER, STEP, PlanSplitter, plan_of, split_plan
from app.generation.prompts import (
    EXECUTOR_FILE,
    PLAN_FILE,
    LessonRequest,
    architect_prompt,
    executor_prompt,
    system_prompt,
)
from app.providers.limits import CallLimiter
from app.providers.llm import LimitedLLM
from app.providers.registry import load, parse
from app.providers.simulated import ARCHITECT_MARK, EXECUTOR_MARK, ScriptedLLM, SimulatedLLM
from app.scenario.prompt import REPO, estimate_tokens

RAW: dict[str, Any] = json.loads(
    (REPO / "docs" / "recette" / "scenarios" / "01-equation.json").read_text(encoding="utf-8")
)
REQUEST = LessonRequest("Résoudre 3x + 5 = 20.", "exercise", "collège", "explique")
REGISTRY = load()
HAIKU, SONNET = REGISTRY.get("haiku"), REGISTRY.get("sonnet")
PLAN = plan_of(RAW)


def dumps(obj: Any) -> str:
    return json.dumps(obj, ensure_ascii=False)


def limited(inner: Any) -> LimitedLLM:
    s = Settings(_env_file=None, provider_backoff_base_s=0.001, provider_backoff_max_s=0.001)
    return LimitedLLM(inner, CallLimiter.from_settings("llm", s))


def broken_step(step_id: str) -> dict:
    step = copy.deepcopy(next(s for s in RAW["steps"] if s["id"] == step_id))
    step["beats"][0]["do"].append({"do": "highlight", "id": "zz_absent"})
    return step


def step(step_id: str) -> dict:
    return copy.deepcopy(next(s for s in RAW["steps"] if s["id"] == step_id))


def executor_replies(overrides: dict[str, list[dict]] | None = None) -> list[str]:
    """Header + s1, then one reply per step; `overrides[sid]`: the replies for that step
    (first draft, then repairs) instead of the right one."""
    overrides = overrides or {}
    out = []
    for n, s in enumerate(RAW["steps"]):
        sid = s["id"]
        drafts = overrides.get(sid, [s])
        for i, d in enumerate(drafts):
            body = {"steps": [d]}
            if n == 0 and i == 0:
                body = {"header": RAW["header"], "steps": [d]}
            out.append(dumps(body))
    return out


def duo(
    architect: list[str], executor: list[str], **kw: Any
) -> tuple[DuoGenerator, ScriptedLLM, ScriptedLLM]:
    a, e = ScriptedLLM(replies=architect), ScriptedLLM(replies=executor)
    llms = {SONNET.name: limited(a), HAIKU.name: limited(e)}
    g = DuoGenerator(
        SONNET,
        HAIKU,
        llm_for=lambda spec: llms[spec.name],
        architect_system="ARCHI",
        executor_system="EXEC",
        **kw,
    )
    return g, a, e


# --- plan split -------------------------------------------------------------------------

PLAN_TEXT = """```
# EN-TÊTE
titre: Équation
# ÉTAPE 1 — Une balance (kind: explain ; tableau: b1 ; dur ≈ 35 s)
idée: équilibre
## détail (pas une section)
# ÉTAPE 2 — Le geste (kind: question ; tableau: b1 ; dur ≈ 30 s)
question: « Que fais-tu ? »
# Etape 3 : Sans accent (kind: explain)
# ÉTAT FINAL
b1 : la balance
```
"""


@pytest.mark.parametrize("size", [1, 7, 64, 10_000])
def test_plan_splitter_returns_complete_sections_in_order(size: int) -> None:
    splitter = PlanSplitter()
    got = []
    for i in range(0, len(PLAN_TEXT), size):
        got += splitter.feed(PLAN_TEXT[i : i + size])
    got += splitter.close()
    assert [s.kind for s in got] == [HEADER, STEP, STEP, STEP, FINAL]
    s1, s2, s3 = got[1:4]
    assert (s1.num, s1.title, s1.step_kind, s1.dur) == (1, "Une balance", "explain", 35)
    assert "## détail" in s1.text and "idée: équilibre" in s1.text
    assert (s2.step_id, s2.step_kind, s2.dur) == ("s2", "question", 30)
    assert (s3.title, s3.dur) == ("Sans accent", 40)  # default duration
    assert "```" not in "".join(s.text for s in got)


def test_plan_section_is_returned_only_when_the_next_heading_starts() -> None:
    splitter = PlanSplitter()
    assert [s.kind for s in splitter.feed("# EN-TÊTE\ntitre: x\n# ÉTAPE 1 — A (kind: ")] == []
    # the heading line of step 1 is not complete: the header section is not closed either
    assert [s.kind for s in splitter.feed("explain)\nidée: a\n")] == [HEADER]
    assert splitter.feed("dit: « … »\n# ÉTA") == []
    done = splitter.feed("PE 2 — B (kind: question)\n")
    assert [(s.kind, s.num) for s in done] == [(STEP, 1)]
    assert [(s.kind, s.num) for s in splitter.close()] == [(STEP, 2)]


def test_plan_steps_are_numbered_in_order_of_appearance() -> None:
    sections = split_plan("# EN-TÊTE\n# ÉTAPE 3 — C\n# ÉTAPE 2 — B\n# ÉTAPE 2 — B bis\n")
    steps = [s for s in sections if s.kind == STEP]
    assert [(s.num, s.written_num, s.title) for s in steps] == [
        (1, 3, "C"),
        (2, 2, "B"),
        (3, 2, "B bis"),
    ]


def test_plan_of_a_scenario_has_one_section_per_step() -> None:
    sections = split_plan(PLAN)
    assert [s.kind for s in sections] == [HEADER] + [STEP] * len(RAW["steps"]) + [FINAL]
    assert [s.plan_item()["kind"] for s in sections if s.kind == STEP] == [
        s["kind"] for s in RAW["steps"]
    ]


# --- prompts and registry -----------------------------------------------------------------


def test_duo_prompts_are_the_scenario_prompt_plus_their_addition() -> None:
    base = system_prompt()
    for prompt, path, mark in (
        (architect_prompt(), PLAN_FILE, ARCHITECT_MARK),
        (executor_prompt(), EXECUTOR_FILE, EXECUTOR_MARK),
    ):
        assert prompt.startswith(base) and mark in prompt
        assert "_Version 1" not in prompt  # the file's preamble is not sent
        addition = prompt[len(base) :]
        assert path.read_text(encoding="utf-8").split("\n---\n", 1)[1].strip() in addition


def test_duo_prompt_sizes() -> None:
    base = estimate_tokens(system_prompt())
    # the additions stay small next to the scenario prompt (sizes at S08c: ~1 170 and ~400)
    assert estimate_tokens(architect_prompt()) - base < 1500
    assert estimate_tokens(executor_prompt()) - base < 600


def test_registry_duos() -> None:
    d = REGISTRY.duos["duo"]
    assert (d.architect, d.executor, d.strategy) == ("sonnet", "haiku", "etapes")
    assert REGISTRY.duos["duo-opus"].architect == "opus-bas"
    assert REGISTRY.chain("duo") == ("sonnet", "haiku")
    raw = {"models": {"m": {"provider": "fake", "id": "m", "prices": {"input": 1, "output": 1}}}}
    with pytest.raises(ValueError, match="unknown model"):
        parse({**raw, "duos": {"d": {"architecte": "m", "executant": "x"}}})
    with pytest.raises(ValueError, match="strategy"):
        parse({**raw, "duos": {"d": {"architecte": "m", "executant": "m", "strategie": "z"}}})


# --- duo generation -----------------------------------------------------------------------


async def test_duo_complete_and_valid() -> None:
    g, a, e = duo([PLAN], executor_replies())
    result = await g.run(REQUEST, lesson="D")
    assert isinstance(result, DuoResult)
    assert result.ok and result.status == "valide" and result.valid_first_draft
    assert [s["id"] for s in result.scenario["steps"]] == [s["id"] for s in RAW["steps"]]
    assert [p["id"] for p in result.scenario["header"]["plan"]] == [s["id"] for s in RAW["steps"]]
    assert result.plan == PLAN
    roles = [r.role for r in result.records]
    assert roles.count(ARCHITECT) == 1 and roles.count(EXECUTOR) == len(RAW["steps"])
    # costs split by role, and the total is their sum
    assert result.architect_cost_usd > 0 and result.executor_cost_usd > 0
    assert result.cost_usd == pytest.approx(result.architect_cost_usd + result.executor_cost_usd)
    assert result.minutes > 0 and result.cost_per_minute > 0
    # the executor gets the plan step by step, in one conversation
    first, second = e.requests[0], e.requests[1]
    assert first.system == "EXEC" and "# EN-TÊTE" in first.messages[0].content
    assert "# ÉTAPE 1" in first.messages[0].content
    assert "# ÉTAPE 2" not in first.messages[0].content
    assert len(second.messages) == 3 and "# ÉTAPE 2" in second.messages[-1].content
    assert "Écris l'étape 2 (id `s2`)" in second.messages[-1].content
    last = e.requests[-1].messages[-1].content
    assert "# ÉTAT FINAL" in last  # the last step gets the final state
    assert a.requests[0].system == "ARCHI"


async def test_duo_progressive_events_and_plan_growth() -> None:
    g, _, _ = duo([PLAN], executor_replies())
    events = [ev async for ev in g.events(REQUEST, lesson="P")]
    kinds = [ev["type"] for ev in events]
    assert kinds[0] == "header" and kinds[-1] == "end"
    assert kinds.count("step") == len(RAW["steps"])
    end = events[-1]
    assert end["status"] == "valide" and end["model"] == "sonnet+haiku"
    assert end["cost_usd"] == pytest.approx(end["architect_cost_usd"] + end["executor_cost_usd"])
    assert end["first_step_s"] > 0 and 0 <= end["plan_s"] <= end["total_s"]
    # the header shows the steps known so far; `plan` events add the next ones
    plans = [len(ev["plan"]) for ev in events if ev["type"] == "plan"]
    shown = len(events[0]["header"]["plan"])
    assert shown + len(plans) >= 1 and (plans[-1] if plans else shown) == len(RAW["steps"])


async def test_first_step_does_not_wait_for_the_whole_plan() -> None:
    sim_a = SimulatedLLM(ttft_s=0.02, tokens_per_s=4000)  # slow architect: ~0.2 s for the plan
    sim_e = SimulatedLLM(ttft_s=0.0)
    llms = {SONNET.name: limited(sim_a), HAIKU.name: limited(sim_e)}
    g = DuoGenerator(SONNET, HAIKU, llm_for=lambda s: llms[s.name], max_repairs=1)
    events = [ev async for ev in g.events(REQUEST, lesson="T")]
    end = events[-1]
    assert end["status"] == "valide"
    assert end["first_step_s"] < end["plan_s"]


async def test_executor_repair_carries_the_plan_of_the_step() -> None:
    g, _, e = duo([PLAN], executor_replies({"s2": [broken_step("s2"), step("s2")]}))
    result = await g.run(REQUEST, lesson="R")
    assert result.ok and result.repairs == 1 and not result.escalated
    assert not result.valid_first_draft
    repair = e.requests[2]  # s1, s2 draft, s2 repair
    text = repair.messages[-1].content
    assert "Le validateur a refusé ces étapes : s2" in text
    assert "<plan>" in text and "# ÉTAPE 2" in text
    assert "zz_absent" in repair.messages[-2].content  # the refused draft is the last turn
    labels = [r.attempt for r in result.records if r.role == EXECUTOR]
    assert "s2:reprise_1" in labels


async def test_step_escalated_to_the_architect() -> None:
    bad = broken_step("s3")
    executor = executor_replies({"s3": [bad, bad, bad]})
    g, a, _ = duo([PLAN, dumps({"steps": [step("s3")]})], executor)
    result = await g.run(REQUEST, lesson="E")
    assert result.ok and result.status == "valide"
    assert result.escalated and result.escalations and result.escalations[0].startswith("s3:")
    esc = [r for r in result.records if r.role == ESCALATION]
    assert len(esc) == 1 and esc[0].model == "sonnet" and esc[0].outcome == "valide"
    assert esc[0].escalation_reason.startswith("s3: haiku invalide après 2 reprise(s)")
    ask = a.requests[1]
    assert ask.system == "ARCHI" and ask.messages[1].content == PLAN.strip()  # its own plan
    assert "l'étape `s3`" in ask.messages[-1].content and "zz_absent" in ask.messages[-1].content
    # the escalation cost counts on the architect's side
    assert result.architect_cost_usd > result.cost_of(ARCHITECT)


async def test_step_removed_after_a_failed_escalation() -> None:
    last = RAW["steps"][-1]["id"]
    bad = broken_step(last)
    g, _, _ = duo([PLAN, dumps({"steps": [bad]})], executor_replies({last: [bad, bad, bad]}))
    events = [ev async for ev in g.events(REQUEST, lesson="X")]
    removed = [ev for ev in events if ev["type"] == "plan" and ev.get("removed")]
    assert removed and removed[0]["removed"] == last
    assert events[-1]["status"] == "partiel" and events[-1]["removed"] == [last]


async def test_bloc_strategy() -> None:
    g, _, e = duo([PLAN], [dumps(RAW)], strategy="bloc")
    result = await g.run(REQUEST, lesson="B")
    assert result.ok and result.status == "valide"
    assert len(e.requests) == 1 and "# ÉTAT FINAL" in e.requests[0].messages[0].content
    assert [r.attempt for r in result.records if r.role == EXECUTOR] == ["bloc"]


async def test_etapes_shows_the_first_step_sooner_than_bloc() -> None:
    """The measure asked by S08c, in simulation: a thinking architect (long wait before its
    first token, then ~ 60 tokens/s) and a fast executor (~ 150 tokens/s), times / 200."""

    async def first_step(strategy: str) -> tuple[float, float]:
        arch = SimulatedLLM(ttft_s=0.15, tokens_per_s=60 * 200)
        exe = SimulatedLLM(ttft_s=0.005, tokens_per_s=150 * 200)
        llms = {SONNET.name: limited(arch), HAIKU.name: limited(exe)}
        g = DuoGenerator(SONNET, HAIKU, llm_for=lambda s: llms[s.name], strategy=strategy)
        end = [ev async for ev in g.events(REQUEST, lesson=strategy)][-1]
        assert end["status"] == "valide"
        return end["first_step_s"], end["total_s"]

    # R1: the best of 3 runs each: the gap is ≈ 30 ms at this scale, one slow run of the
    # event loop (a full suite, a busy machine) made the comparison fail
    etapes = min([(await first_step("etapes"))[0] for _ in range(3)])
    bloc = min([(await first_step("bloc"))[0] for _ in range(3)])
    assert etapes < bloc


# --- comparison and CLI -------------------------------------------------------------------


async def test_comparer_duo_simule(tmp_path: Path) -> None:
    from app.providers.llm import build_llm

    llm = build_llm(Settings(_env_file=None), "simule")
    out = tmp_path / "comparaison"
    summaries, complete = await cmp.compare(
        REGISTRY, ["duo"], [1, 2], out, budget_usd=1.0, llm_for=lambda s: llm, say=lambda m: None
    )
    assert complete and summaries[0].target == "duo" and summaries[0].valid == 2
    assert (out / "duo" / "01-equation.json").exists()
    plan = (out / "duo" / "01-equation.plan.md").read_text(encoding="utf-8")
    assert plan.startswith("# EN-TÊTE") and "# ÉTAPE 1" in plan
    state = json.loads((out / "duo" / "etat.json").read_text(encoding="utf-8"))
    assert state["01"]["architect_cost_usd"] > 0 and state["01"]["executor_cost_usd"] > 0
    report = (out / "duo" / "RAPPORT.md").read_text(encoding="utf-8")
    assert "architecte sonnet" in report and "$ architecte" in report
    roles = {r.role for r in JsonlJournal(out / "journal.jsonl").records}
    assert roles == {ARCHITECT, EXECUTOR}


def test_cli_comparer_duo_simule(tmp_path: Path) -> None:
    from app.scenario.cli import main

    args = ["comparer", "--modeles", "duo", "--enonces", "01", "--simule"]
    assert main([*args, "--sortie", str(tmp_path), "--budget", "1"]) == 0
    assert (tmp_path / "duo" / "01-equation.plan.md").exists()
    assert "| duo | 1 |" in (tmp_path / "SYNTHESE.md").read_text(encoding="utf-8")


def test_sse_route_duo(monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("DATABASE_URL", "")
    monkeypatch.setenv("GENERATION_MODE", "duo")
    get_settings.cache_clear()
    try:
        client = TestClient(app)
        statement = "Résoudre 3x + 5 = 20."
        with client.stream("POST", "/generation/lecon", json={"statement": statement}) as r:
            assert r.status_code == 200
            body = "".join(r.iter_text())
        assert body.startswith("event: header")
        assert '"status": "valide"' in body and '"model": "sonnet+haiku"' in body
    finally:
        get_settings.cache_clear()
