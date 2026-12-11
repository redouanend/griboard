"""G1: fewer refusals of the validator, almost no escalation. The refused answers known from
the journal (types `schema` and `overlap`) are replayed from hand-written fixtures; no paid
call (scripted models only)."""

import copy

import pytest

from app.generation.fil import FilGenerator, FilSession, generation_counts
from app.generation.journal import CallRecord
from app.providers.simulated import ScriptedLLM, _long_enough
from app.scenario.mend import closest, rename_duplicates
from tests.g1_cases import CASES, run
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_generation import RAW as _RAW

RAW = _long_enough(copy.deepcopy(_RAW))


# --- 2. repair instead of refusing --------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=[c["name"] for c in CASES])
def test_known_refusals_are_repaired_or_still_refused(case: dict) -> None:
    report = run(case)
    if case["expect"] == "repare":
        assert report.ok, [str(e) for e in report.errors]
        assert report.fixes  # every repair is counted
    else:
        assert not report.ok
        assert {e.type for e in report.errors} == {case["type"]}


def test_refusal_rate_of_the_fixtures_goes_down() -> None:
    before = sum(c["avant"] == "refuse" for c in CASES)
    after = sum(not run(c).ok for c in CASES)
    assert before == len(CASES) and after == sum(c["expect"] == "refuse" for c in CASES)
    assert after <= len(CASES) // 3


def test_closest_allowed_value() -> None:
    sizes = ["s", "m", "l", "xl"]
    assert closest("M", sizes) == "m"
    assert closest(" XL ", sizes) == "xl"
    assert closest("enorme", sizes) is None
    assert closest("Expliquer", ["explain", "question"]) is None  # another word: refused
    assert closest("explian", ["explain", "question"]) == "explain"
    assert closest("élevé", ["eleve", "bas"]) == "eleve"
    assert closest(3, sizes) is None


def test_a_duplicate_id_is_renamed_only_after_its_definition() -> None:
    step = {
        "id": "s2",
        "beats": [
            {"say": "a", "do": [{"do": "erase", "ids": ["t_a"]}]},
            {
                "say": "b",
                "do": [
                    {"do": "draw", "el": {"type": "text", "id": "t_a", "text": "x"}},
                    {"do": "circle", "id": "t_a"},
                ],
            },
        ],
        "overlaps": [{"ids": ["t_a", "fig"], "why": "w"}],
    }
    fixes = rename_duplicates(step, {"t_a", "fig"}, "s2")
    assert step["beats"][0]["do"][0]["ids"] == ["t_a"]  # before: the old element
    assert step["beats"][1]["do"][0]["el"]["id"] == "t_a_2"
    assert step["beats"][1]["do"][1]["id"] == "t_a_2"
    assert step["overlaps"][0]["ids"] == ["t_a_2", "fig"]
    assert fixes == [("s2", "t_a_2", "id 't_a' already used: renamed 't_a_2'")]


def test_an_unknown_drawing_type_far_from_any_is_never_removed() -> None:
    case = copy.deepcopy(next(c for c in CASES if c["name"] == "schema_type_mal_ecrit"))
    case["ops"][0][2]["el"]["type"] = "zigouigoui"
    report = run(case)
    assert not report.ok and "zigouigoui" in str(report.errors[0])


# --- 1. the journal keeps the detail of each refusal --------------------------------------------


async def test_a_refused_answer_keeps_its_errors_and_fixes_in_the_journal() -> None:
    header, steps = RAW["header"], RAW["steps"]
    wrong = copy.deepcopy(steps[1])
    wrong["aside"] = "fixed by the code"
    wrong["beats"][0]["do"].append({"do": "highlight", "id": "fantome"})
    main = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [steps[0]]}),
            dumps({"step": wrong}),
            dumps({"step": steps[1]}),
        ]
    )
    g = FilGenerator(HAIKU, llm_for=lambda s: limited(main), system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.next_step(session, "s1", [])
    refused = g.records[1]
    assert refused.outcome == "invalide" and refused.error_types == "schema"
    assert refused.fixes == 0  # the structure error stops before the fixes are kept
    msg = refused.error_messages[0]
    assert "fantome" in msg and ".do[" in msg and len(msg) <= 300  # field and message
    # D3: the faulty beat only is asked again (C5 for every step)
    assert g.records[2].outcome == "valide" and g.records[2].attempt == "s2:reprise_1_partielle"
    assert "fantome" in main.requests[2].messages[-1].content


# --- 3. escalation as a last resort -------------------------------------------------------------


async def test_three_haiku_repairs_then_one_escalation_without_cache_write() -> None:
    header, steps = RAW["header"], RAW["steps"]
    wrong = copy.deepcopy(steps[1])
    wrong["beats"][0]["do"] = [{"do": "erase", "ids": ["nothing_here"]}]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]})] + [dumps({"step": wrong})] * 4
    )
    backup = ScriptedLLM(replies=[dumps({"step": wrong}), dumps({"step": steps[1]})])
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM", max_repairs=3)
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.next_step(session, "s1", [])
    labels = [(r.model, r.attempt) for r in g.records[1:]]
    assert labels == [
        ("haiku", "suite"),
        ("haiku", "s2:reprise_1_partielle"),  # D3: the faulty beat only
        ("haiku", "s2:reprise_2_partielle"),
        ("haiku", "s2:reprise_3_partielle"),
        ("sonnet", "s2:escalade"),
        ("sonnet", "s2:reprise_1"),
    ]
    assert all(r.cache_system for r in main.requests)
    assert not any(r.cache_system for r in backup.requests)
    counts = g.summary(session)
    assert counts["refused"] == 5 and counts["escalations"] == 2 and counts["repairs"] == 4


async def test_the_escalation_has_one_repair_at_most() -> None:
    header, steps = RAW["header"], RAW["steps"]
    wrong = copy.deepcopy(steps[1])
    wrong["beats"][0]["do"] = [{"do": "erase", "ids": ["nothing_here"]}]
    main = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]})] + [dumps({"step": wrong})] * 3
    )
    backup = ScriptedLLM(replies=[dumps({"step": wrong})] * 3)
    llms = {HAIKU.name: limited(main), SONNET.name: limited(backup)}
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: llms[s.name], system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    try:
        await g.next_step(session, "s1", [])
    except Exception:  # noqa: BLE001 - how the lesson goes on is not the point here
        pass
    assert len(main.requests) == 4 and len(backup.requests) == 2  # 1 + 2 repairs, 1 + 1


def test_generation_counts() -> None:
    def rec(**kw) -> CallRecord:
        return CallRecord(
            lesson="l", role="scenario", model="haiku", model_id="h", attempt="s1", **kw
        )

    records = [
        rec(outcome="invalide", error_types="overlap,schema", fixes=2),
        rec(outcome="illisible", error_types="schema"),
        rec(outcome="valide", fixes=3),
        CallRecord("l", "escalade", "sonnet", "s", "s1:escalade", cost_usd=0.1, outcome="valide"),
    ]
    assert generation_counts(records) == {
        "refused": 2,
        "refused_types": {"overlap": 1, "schema": 2},
        "fixes": 5,
        "repairs": 0,
        "escalations": 1,
        "escalation_cost_usd": 0.1,
        "dropped": 0,
        "dropped_items": [],
        "dropped_steps": [],
    }
