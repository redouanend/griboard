"""S08o: last settings of Haiku « au fil » after the mini-measure (comparaison-v5-fil2):
cheaper escalation, three automatic format fixes (taken from the real messages of the journal)
and a longer lesson (shortest plan, steps of at least 3 beats). No paid call."""

import copy
import json
import re
from pathlib import Path

import pytest

from app.config import Settings
from app.generation.extract import ExtractError, StreamSplitter, extract_json, extract_json_fixed
from app.generation.fil import START_MAX_TOKENS, STEP_MAX_TOKENS, FilGenerator, FilSession
from app.generation.prompts import (
    MIN_PLAN,
    MIN_PLAN_LENGTH,
    fil_start_message,
    short_step_error,
)
from app.generation.repair import repair_json
from app.providers.simulated import ScriptedLLM, _long_enough
from app.scenario.check import validate_step as check_step
from app.scenario.models import Step
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario, validate_step
from tests.test_cahier import figure, lesson, text
from tests.test_generation import HAIKU, REQUEST, SONNET, dumps, limited
from tests.test_generation import RAW as _RAW

RAW = _long_enough(copy.deepcopy(_RAW))
ROOT = Path(__file__).parents[2]


# --- 1. escalation: sonnet-bas, max_tokens per call --------------------------------------------


def test_escalation_defaults_to_sonnet_low_effort() -> None:
    assert Settings(_env_file=None).role_escalade == "sonnet-bas"
    env = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert re.search(r"^ROLE_ESCALADE=sonnet-bas$", env, re.M)


def test_max_tokens_is_capped_per_call() -> None:
    g = FilGenerator(HAIKU, SONNET, llm_for=lambda s: None, system="SYSTEM")
    assert HAIKU.max_tokens > START_MAX_TOKENS > STEP_MAX_TOKENS == 8000
    assert g._request(HAIKU, []).max_tokens == 8000
    assert g._request(SONNET, []).max_tokens == 8000  # the escalation too
    assert g._request(HAIKU, [], cap=START_MAX_TOKENS).max_tokens == 12000


async def test_the_start_call_asks_12000_tokens_and_a_step_8000() -> None:
    header, steps = RAW["header"], RAW["steps"]
    script = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]}), dumps({"step": steps[1]})]
    )
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.next_step(session, header["plan"][0]["id"], [])
    assert [r.max_tokens for r in script.requests] == [12000, 8000]


# --- 2a. `text` on a formula: the whole formula is marked ------------------------------------

# Real messages of the mini-measure (journal.jsonl, 7 times)
TEXT_ON_MATH = [
    "schema: steps[4]{s4}.beats[2].do[0].text: `text` picks a piece of a text or a list, not"
    " of a math",
    "schema: steps[1]{s2}.beats[1].do[1].text: `text` picks a piece of a text or a list, not"
    " of a math",
]
FORMULA = {"do": "draw", "el": {"type": "math", "id": "t_pka", "tex": "pH = pK_a"}}


@pytest.mark.parametrize("kind", ["circle", "underline", "mark"])
def test_text_on_a_formula_is_left_out(kind: str) -> None:
    raw = lesson([text("a"), FORMULA], [{"do": kind, "id": "t_pka", "text": "pK_a"}])
    report = validate_scenario(raw)
    assert report.ok, report.errors
    act = report.scenario.steps[0].beats[1].do[0]
    assert act.text is None  # the whole formula is marked
    assert any(f.id == "t_pka" and "left out" in f.msg for f in report.fixes)
    assert not any("not of a math" in str(e) for e in report.errors)
    assert "not of a math" in TEXT_ON_MATH[0]  # the message that refused these steps


def test_text_on_a_formula_au_fil_is_fixed_and_logged_not_sent_back() -> None:
    raw = lesson([text("a"), FORMULA])
    header = validate_scenario(raw).scenario.header
    first = validate_scenario(raw).scenario.steps
    step = {
        "id": "s2",
        "kind": "explain",
        "beats": [
            {"say": "On souligne.", "do": [{"do": "underline", "id": "t_pka", "text": "pH"}]}
        ],
    }
    header = header.model_copy(
        update={"plan": [*header.plan, header.plan[0].model_copy(update={"id": "s2"})]}
    )
    report = validate_step(step, header, first)
    assert report.ok and report.step.beats[0].do[0].text is None
    assert [f.step for f in report.fixes] == ["s2"]
    assert report.to_dict()["errors"] == []


def test_box_with_text_and_text_on_a_drawing_are_still_refused() -> None:
    from app.scenario import ScenarioInvalid

    # SN2: in the beat of its target (a later, wrong frame is left out: tests/test_sn2.py)
    raw = lesson([text("a"), FORMULA, {"do": "box", "id": "t_pka", "text": "pH"}])
    with pytest.raises(ScenarioInvalid, match="box frames the whole block"):
        from app.scenario import validate_scenario as check_scenario

        check_scenario(raw)
    _ = check_step  # the step check takes the same path


# --- 2b. almost valid JSON -------------------------------------------------------------------

# Real messages of the mini-measure (journal.jsonl, 6 times): the answer was refused, a whole
# repair call (sometimes an escalation) followed
UNREADABLE = [
    "schema: unreadable: invalid JSON: Expecting ',' delimiter at char 2301",
    "schema: unreadable: invalid JSON: Expecting ',' delimiter at char 888",
    "schema: unreadable: invalid JSON: Expecting ',' delimiter at char 1214",
    "schema: unreadable: invalid JSON: Expecting ',' delimiter at char 1437",
]
STEP = {
    "id": "s2",
    "kind": "explain",
    "beats": [
        {"say": "On pose le problème.", "do": [{"do": "draw", "el": {"type": "text", "id": "a"}}]},
        {"say": "Puis la suite, {avec des accolades, et virgules}.", "do": []},
    ],
}


def _cases() -> list[tuple[str, str]]:
    good = json.dumps({"step": STEP}, ensure_ascii=False)
    return [
        # a missing comma between two actions / two beats / two keys
        ("comma between objects", good.replace('}]}, {"say"', '}]} {"say"')),
        ("comma between keys", good.replace('"id": "s2", "kind"', '"id": "s2" "kind"')),
        (
            "comma between values",
            good.replace('"kind": "explain", "beats"', '"kind": "explain" "beats"'),
        ),
        # a comma before a closing bracket
        ("trailing comma", good.replace('"do": []}', '"do": [],}')),
        # closing brackets missing at the end
        ("missing braces at the end", good[:-2]),
        ("missing brace before a bracket", good.replace('"a"}}]}', '"a"}]}')),
    ]


@pytest.mark.parametrize(("name", "broken"), _cases())
def test_an_almost_valid_json_is_repaired(name: str, broken: str) -> None:
    with pytest.raises(json.JSONDecodeError):
        json.loads(broken)
    value, what = extract_json_fixed(broken)
    assert value == {"step": STEP}, name
    assert what  # what was repaired, for the fixes


def test_the_missing_comma_gives_the_message_of_the_journal() -> None:
    broken = dict(_cases())["comma between objects"]
    with pytest.raises(ExtractError, match=r"invalid JSON: Expecting ',' delimiter at char \d+"):
        extract_json(broken)
    assert all("Expecting ',' delimiter" in m for m in UNREADABLE)
    assert extract_json_fixed("```json\n" + broken + "\n```")[0] == {"step": STEP}


@pytest.mark.parametrize(
    "text",
    [
        '{"a" 1}',  # a missing colon: left to the model
        '{"a": "cut',  # a cut string
        '{"a": 1} and some words {',  # text around that is not JSON
        '{"a": 1]}',  # a bracket closed that was never open
        '{"a": 1}',  # already valid: nothing to repair
    ],
)
def test_what_is_not_repaired(text: str) -> None:
    assert repair_json(text) is None


def test_the_repair_never_runs_anything() -> None:
    src = (Path(__file__).parents[1] / "app" / "generation" / "repair.py").read_text("utf-8")
    assert not re.search(r"\b(eval|exec|compile|__import__)\s*\(", src)


def test_the_stream_repairs_a_step_au_fil_only() -> None:
    header = {"title": "x"}
    broken = '{"header": ' + json.dumps(header) + ', "steps": [{"id": "s1" "kind": "explain"}]}'
    plain = StreamSplitter().feed(broken)
    assert [k for k, _ in plain] == ["header", "bad"]
    fil = StreamSplitter(repair=True).feed(broken)
    assert [k for k, _ in fil] == ["header", "repaired", "step"]
    assert fil[2][1] == {"id": "s1", "kind": "explain"}


async def test_au_fil_a_repaired_answer_needs_no_repair_call() -> None:
    header, steps = RAW["header"], RAW["steps"]
    good = dumps({"step": steps[1]})
    broken = good[:-2]  # the closing braces missing
    script = ScriptedLLM(replies=[dumps({"header": header, "steps": [steps[0]]}), broken])
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.drain()
    out = await g.next_step(session, header["plan"][0]["id"], [])
    assert out["step"]["id"] == steps[1]["id"]
    assert len(script.requests) == 2  # no repair call
    last = g.records[-1]
    assert (last.attempt, last.outcome) == ("suite", "valide") and last.fixes >= 1


# --- 2c. out of the figure: the frame grows on every side -------------------------------------

# Real messages of the mini-measure (journal.jsonl)
OUT_OF_FIGURE = [
    "out_of_figure beats[0]: 'ax' goes 35 px outside figure 'scene' (local frame 0..560 x 0..420)",
    "out_of_figure beats[3]: 'lbl_eq' goes 175 px outside figure 'fig_offre' (local frame 0..560"
    " x 0..480)",
    "out_of_figure beats[1]: 'frise_axis_t0' goes 11 px outside figure 'f_frise' (local frame"
    " 0..582 x 0..200); `frise` box (x=-11, y=44, w=585, h=154)",
    "schema: steps[2]{s3}.beats[1].do[15].el{chaine_a3}: point (146.72, 946.1) of 'chaine_a3' is"
    " outside figure 'f_chaine' (local frame 0..857.143 x 0..800 at most)",
]
AXES = {
    "type": "axes",
    "id": "ax",
    "x": 20,
    "y": 30,
    "w": 440,
    "h": 320,
    "xr": [0, 100],
    "yr": [0, 50],
    "xlabel": "quantité Q (kg)",
    "ylabel": "prix p (€/kg)",
}
FRISE = {
    "type": "timeline",
    "id": "frise",
    "x": 0,
    "y": 60,
    "w": 560,
    "start": 1900,
    "end": 1920,
    "step": 5,
    "events": [{"id": "e1", "date": 1914, "label": "Attentat de Sarajevo"}],
}
BLOCK = {"type": "rect", "id": "bloc", "x": 20, "y": 20, "w": 500, "h": 440, "fill": "#D6E4F0"}
LABEL = {
    "do": "draw",
    "el": {
        "type": "text",
        "id": "lbl_eq",
        "text": "Équilibre : p* = 30",
        "at": {"near": "bloc", "side": "right", "gap": 12},
        "size": "s",
    },
}


def _same_kind(problem: str, real: str) -> bool:
    """The problem has the same form as the real message (numbers and names aside)."""
    shape = lambda s: re.sub(r"'[^']*'|-?\d+(\.\d+)?", "#", s.split(": ", 1)[1])  # noqa: E731
    return shape(problem).split(" (")[0] == shape(real).split(" (")[0]


@pytest.mark.parametrize(
    ("name", "items", "extra", "real"),
    [
        ("axes: ticks and names at the left and the top", [AXES], [], OUT_OF_FIGURE[0]),
        ("label at the right of a full figure", [BLOCK], [LABEL], OUT_OF_FIGURE[1]),
        ("timeline starting left of the frame", [FRISE], [], OUT_OF_FIGURE[2]),
    ],
)
def test_out_of_figure_cases_of_the_measure_are_fixed(name, items, extra, real) -> None:
    raw = lesson([text("t"), figure("f", items, w=560, h=420 if name[0] != "l" else 480), *extra])
    before = validate_scenario(raw, fix=False)
    assert not before.ok and all(e.type == "out_of_figure" for e in before.errors), name
    assert any(_same_kind(str(e).split("] ", 1)[1], real.split(" ", 1)[1]) for e in before.errors)
    report = validate_scenario(raw)
    assert report.ok, (name, [str(e) for e in report.errors])
    fig = report.scenario.steps[0].beats[0].do[1].el
    assert 0.7 <= fig.fit <= 1 and any(f.id == "f" for f in report.fixes)
    # the fixed scenario is valid as it is (fit and shift kept, no new fix)
    again = validate_scenario(report.scenario.model_dump(mode="json", by_alias=True))
    assert again.ok and not again.fixes


def test_a_left_overflow_moves_the_origin_and_the_player_gets_it() -> None:
    raw = lesson([text("t"), figure("f", [AXES], w=560, h=420)])
    report = validate_scenario(raw)
    fig = report.scenario.steps[0].beats[0].do[1].el
    assert fig.shift[0] > 0 and fig.shift[1] > 0  # ticks at the left, the y name at the top
    assert "origin moved" in report.fixes[0].msg
    lay = resolve_layout(report.scenario)["els"]["f"]
    assert lay["origin"] == [
        pytest.approx(lay["box"][0] + fig.shift[0]),
        pytest.approx(lay["box"][1] + fig.shift[1]),
    ]
    # a figure that needs no move has no `origin` (the player uses its box)
    plain = validate_scenario(lesson([text("t"), figure("f", [{**AXES, "x": 80, "y": 60}])]))
    assert "origin" not in resolve_layout(plain.scenario)["els"]["f"]


def test_engine_pieces_are_left_to_the_geometry() -> None:
    """chaine_a3 (a `flow` arrow) was refused by the structure check before the geometry could
    make the figure grow: a flow a little too tall now fits, reduced."""
    boxes = [{"id": f"b{k}", "text": f"Cause {k}"} for k in range(3)]
    arrows = [{"a": f"b{k}", "b": f"b{k + 1}", "label": "entraîne"} for k in range(2)]
    flow = {"type": "flow", "id": "chaine", "x": 20, "y": 10, "boxes": boxes, "arrows": arrows}
    raw = lesson([text("t"), figure("f_chaine", [flow], w=560, h=300)])
    before = validate_scenario(raw, fix=False)
    assert not before.ok and "point (" not in str(before.errors)
    report = validate_scenario(raw)
    assert report.ok, [str(e) for e in report.errors]
    assert "at most" in OUT_OF_FIGURE[3]


def test_a_drawing_far_out_is_still_refused_with_a_clear_message() -> None:
    far = {"type": "line", "id": "l", "x1": 10, "y1": 10, "x2": 300, "y2": 1500}
    raw = lesson([text("t"), figure("f", [far])])
    from app.scenario import ScenarioInvalid
    from app.scenario import validate_scenario as check_scenario

    with pytest.raises(ScenarioInvalid, match="outside figure 'f'"):
        check_scenario(raw)


# --- 3. length: shortest plan, steps of 3 beats at least -------------------------------------


def test_the_start_message_gives_the_shortest_plan() -> None:
    msg = fil_start_message(REQUEST, "interactif")
    # S11d: the shortest plan depends on the length the plan chooses
    assert f"au moins {MIN_PLAN_LENGTH['court']} étapes" in msg and "`long`" in msg
    assert MIN_PLAN_LENGTH == {"court": 4, "moyen": 5, "long": 7}
    assert MIN_PLAN == {"exercise": 7, "exam": 7, "notion": 6}  # header without length


def _short_plan(n: int) -> tuple[dict, list[dict]]:
    header = copy.deepcopy(RAW["header"])
    header["plan"] = header["plan"][:n]
    return header, RAW["steps"]


async def test_a_short_plan_is_kept_by_the_code_without_a_new_call_r8() -> None:
    # R8 (test of 10/12, point 55): before, a plan of 5 steps for a lesson of 7 was asked again
    # (one more call, ≈ 20 s at the start); now the code keeps it and lowers its length
    short, steps = _short_plan(5)
    script = ScriptedLLM(replies=[dumps({"header": short, "steps": [steps[0]]})])
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    assert [e["type"] for e in events] == ["header", "step", "end"]
    assert events[-1]["status"] == "valide" and len(session.header.plan) == 5
    assert session.header.length == "moyen" and "length" in session.plan_fit
    assert len(script.requests) == 1  # never asked again (its usage is logged in background)
    assert not [r for r in g.records if r.outcome != "valide"]


async def test_a_plan_shorter_than_any_lesson_is_asked_again_once() -> None:
    short, steps = _short_plan(3)  # R8: below a `court` lesson (4 steps): still asked again
    script = ScriptedLLM(
        replies=[
            dumps({"header": short, "steps": [steps[0]]}),
            dumps({"header": RAW["header"], "steps": [steps[0]]}),
        ]
    )
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    assert [e["type"] for e in events] == ["header", "step", "end"]
    assert events[-1]["status"] == "valide" and len(session.header.plan) == 7
    repair = script.requests[1].messages[-1].content
    assert "3 étapes, il en faut au moins 7" in repair and '"header"' in repair
    assert [(r.attempt, r.outcome) for r in g.records] == [
        ("debut", "invalide"),
        ("debut:entete", "valide"),
    ]
    assert g.records[0].error_types == "length"


async def test_a_plan_still_short_after_its_repair_ends_the_lesson() -> None:
    short, steps = _short_plan(3)
    reply = dumps({"header": short, "steps": [steps[0]]})
    script = ScriptedLLM(replies=[reply, reply])
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    events = [e async for e in g.start(FilSession(REQUEST))]
    assert events[-1]["status"] == "echec" and "plan trop court" in events[-1]["reason"]
    assert len(script.requests) == 2  # one repair of the header only


def _two_beats(step: dict) -> dict:
    """The step with 2 beats said, its solution included (its kind kept)."""
    s = copy.deepcopy(step)
    if s.get("question"):
        s["beats"], s["question"]["solution"] = s["beats"][:1], s["question"]["solution"][:1]
    else:
        s["beats"] = s["beats"][:2]
    return s


async def test_a_step_of_2_beats_is_accepted_s11d() -> None:
    header, steps = RAW["header"], RAW["steps"]
    short = _two_beats(steps[1])
    script = ScriptedLLM(
        replies=[dumps({"header": header, "steps": [steps[0]]}), dumps({"step": short})]
        + [dumps({"step": steps[1]})]
    )
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    _ = [e async for e in g.start(session)]
    await g.drain()
    out = await g.next_step(session, header["plan"][0]["id"], [])
    assert out["step"]["id"] == short["id"]
    assert len(out["step"]["beats"]) + len(out["step"]["question"]["solution"]) == 2
    # S11d: no repair (it caused most of the escalations), a warning only
    assert [(r.attempt, r.outcome, r.error_types) for r in g.records[1:]] == [
        ("suite", "valide", ""),
    ]


async def test_a_short_step_1_from_the_stream_is_repaired_too() -> None:
    header, steps = RAW["header"], RAW["steps"]
    script = ScriptedLLM(
        replies=[
            dumps({"header": header, "steps": [_one_beat(steps[0])]}),
            dumps({"step": steps[0]}),
        ]
    )
    llm = limited(script)
    g = FilGenerator(HAIKU, llm_for=lambda s: llm, system="SYSTEM")
    session = FilSession(REQUEST)
    events = [e async for e in g.start(session)]
    assert events[-1]["status"] == "valide" and len(session.steps[0].beats) >= 3
    assert len(script.requests) == 2


def _one_beat(step: dict) -> dict:
    s = copy.deepcopy(step)
    s["beats"] = s["beats"][:1]
    return s


def _step(beats: int, solution: int = 0, sid: str = "s4") -> Step:
    beat = {"say": "Une phrase.", "do": []}
    raw = {"id": sid, "kind": "explain", "beats": [beat] * beats}
    if solution:
        asked = next(s for s in _RAW["steps"] if s.get("question"))
        raw["kind"] = "question"
        raw["question"] = {**copy.deepcopy(asked["question"]), "solution": [beat] * solution}
    return Step.model_validate(raw)


def test_what_counts_as_a_short_step() -> None:
    assert short_step_error(_step(1))
    assert not short_step_error(_step(2))  # S11d: a warning, not an error
    assert not short_step_error(_step(3))
    assert not short_step_error(_step(1, solution=2))  # the solution is said too
    assert not short_step_error(_step(1, sid="q1"))  # a mini-step is short on purpose
