"""F2: a start no longer refused for a small header fault (trial of 11/12, 23 h 10, lesson
« Comprendre la dérivée d'une fonction en un point »): an empty unit and a def that calls
another def as a function are mended by the code, with no call; the start refusals measured
in /cout (`depart`) and on /admin (`suivi`). The simulated model only: no real call."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import pytest

from app.providers.simulated import SimulatedLLM
from app.scenario import expr as ex
from app.scenario.check import ScenarioInvalid, mended_header, validate_header
from app.scenario.header_defs import mend_defs
from tests.test_judge import client  # noqa: F401 - fixture

STATEMENT = "Comprendre la dérivée d'une fonction en un point"
# the two faults of the trial, as the model wrote them
EMPTY_UNIT = {"name": "h", "unit": "", "init": 1, "min": 0.1, "max": 2}
VAR_X = {"name": "x", "init": 2, "min": -3, "max": 3}
TA = {"name": "ta", "expr": "(f(2 + h) - f(2)) / h"}
F = {"name": "f", "expr": "x^2"}


def _header(**more) -> dict:
    return {
        "version": 1,
        "lang": "fr",
        "title": "Dérivée en un point",
        "mode": "notion",
        "plan": [{"id": "s1", "title": "Le taux", "kind": "explain", "dur": 40}],
        **more,
    }


@dataclass
class TwoFaults(SimulatedLLM):
    """The simulated model whose start header has the two faults of the trial."""

    spoil: str = "trial"
    asked: list[str] = field(default_factory=list)

    def reply_for(self, request):
        text = super().reply_for(request)
        first = request.messages[0].content if request.messages else ""
        start = len(request.messages) == 1 and "Leçon au fil" in first
        if "Leçon au fil" in first:
            self.asked.append("debut" if start else request.messages[-1].content)
        if not start or not self.spoil:
            return text
        answer = json.loads(text)
        header = answer["header"]
        if self.spoil == "trial":
            header["vars"] = [dict(EMPTY_UNIT), dict(VAR_X)]
            header["defs"] = [dict(TA), dict(F)]
        elif self.spoil == "refused":  # a header the code cannot mend
            del header["plan"][0]["title"]
        self.spoil = ""
        return json.dumps(answer, ensure_ascii=False)


def _events(text: str) -> list[dict]:
    return [json.loads(x[5:]) for x in text.splitlines() if x.startswith("data:")]


def _start(client, monkeypatch, spoil: str):  # noqa: F811
    import app.routes.generation as gen

    llm = TwoFaults(spoil=spoil)
    monkeypatch.setattr(gen, "get_llm", lambda *a, **k: llm)
    with client.stream("POST", "/generation/fil", json={"statement": STATEMENT}) as res:
        assert res.status_code == 200, res.read()
        events = _events("".join(res.iter_text()))
    cout = client.get(f"/generation/fil/{events[0]['id']}/cout").json()
    return events, llm, cout


# --- 1. the two faults of the trial, mended by the code ------------------------------------------


def test_the_trial_header_is_refused_as_written() -> None:
    raw = _header(vars=[EMPTY_UNIT, VAR_X], defs=[TA, F])
    with pytest.raises(ScenarioInvalid):
        validate_header(raw)


def test_the_two_faults_of_the_trial_are_mended_without_changing_the_lesson() -> None:
    header, fixes = mended_header(_header(vars=[EMPTY_UNIT, VAR_X], defs=[TA, F]))
    assert header.vars[0].unit is None  # the empty unit left out
    ta = next(d for d in header.defs if d.name == "ta")
    assert ta.expr == "((2 + h)^2 - 2^2) / h"
    assert [d.name for d in header.defs] == ["ta", "f"]  # f kept (the steps may use it)
    # the same value as f(2 + h) - f(2) over h: 4 + h
    for h in (0.1, 0.5, 2):
        assert ex.evaluate(ta.expr, {"h": h}) == pytest.approx(4 + h)
    messages = " | ".join(f[2] for f in fixes)
    assert "empty unit left out" in messages and "f(…) expanded" in messages


def test_a_call_to_a_def_is_expanded_with_its_argument_in_place() -> None:
    raw = _header(
        vars=[{"name": "t", "init": 1, "min": 0, "max": 5}],
        consts=[{"name": "a", "value": 3}],
        defs=[
            {"name": "g", "expr": "a * t^2 - t"},
            {"name": "m", "expr": "(g(t + 1) - g(-t)) / 2 + sqrt(g(2))"},
        ],
    )
    fixes = mend_defs(raw)
    m = raw["defs"][1]["expr"]
    assert "g(" not in m and len(fixes) == 1
    expected = ((3 * 4 - 2) - (3 * 1 + 1)) / 2 + (3 * 4 - 2) ** 0.5  # t = 1
    assert ex.evaluate(m, {"t": 1, "a": 3}) == pytest.approx(expected)
    validate_header(raw)


def test_defs_out_of_order_are_put_in_order() -> None:
    raw = _header(
        vars=[{"name": "x", "init": 1, "min": 0, "max": 2}],
        defs=[{"name": "b", "expr": "2 * a"}, {"name": "a", "expr": "x + 1"}],
    )
    header, fixes = mended_header(raw)
    assert [d.name for d in header.defs] == ["a", "b"]
    assert any("order" in f[2] for f in fixes)


def test_a_def_calling_an_unknown_function_is_left_out_when_nothing_uses_it() -> None:
    header, fixes = mended_header(_header(vars=[EMPTY_UNIT], defs=[TA]))  # f defined nowhere
    assert header.defs == []
    assert any("{ta} left out" in f[2] for f in fixes)
    # used by another def: never left out (the header stays refused, asked again)
    used = _header(vars=[EMPTY_UNIT], defs=[TA, {"name": "d", "expr": "2 * ta"}])
    with pytest.raises(ScenarioInvalid):
        mended_header(used)


def test_a_function_of_several_variables_is_never_guessed() -> None:
    raw = _header(
        vars=[VAR_X, {"name": "y", "init": 0, "min": -1, "max": 1}],
        defs=[
            {"name": "f", "expr": "x * y"},
            {"name": "d", "expr": "f(2)"},
            {"name": "u", "expr": "2 * d"},
        ],
    )
    with pytest.raises(ScenarioInvalid):
        mended_header(raw)


def test_var_bounds_swapped_or_widened_and_empty_units_everywhere() -> None:
    raw = _header(
        vars=[{"name": "v", "init": 5, "min": 2, "max": 0.5, "unit": ""}],
        consts=[{"name": "k", "value": 2, "unit": ""}],
        defs=[{"name": "w", "expr": "k * v", "unit": ""}],
    )
    header, fixes = mended_header(raw)
    v = header.vars[0]
    assert (v.min, v.max, v.init) == (0.5, 5, 5)  # swapped, then widened to its start
    assert header.consts[0].unit is None and header.defs[0].unit is None
    assert len(fixes) == 5


def test_unparse_gives_the_tree_back() -> None:
    for text in ("-(x + 1)^2", "2^-x", "(-2)^2", "a - (b - c)", "a / (b * c)", "-x^2",
                 "(a < b) + 1", "2^3^4", "(2^3)^4", "1e-05 * x", "min(a, -b) / -(c)"):  # fmt: skip
        tree = ex.parse(text)
        assert ex.parse(ex.unparse(tree)) == tree, text


def test_the_restricted_parser_still_refuses_unknown_calls() -> None:
    assert ex.lexical_errors("f(2)", {"f"})  # outside the header mending: refused as before
    with pytest.raises(ex.ExprError):
        ex.parse("f(2)")
    with pytest.raises(ex.ExprError):
        ex.parse_calls("g(2)", frozenset({"f"}))
    with pytest.raises(ex.ExprError):
        ex.parse_calls("f(1, 2)", frozenset({"f"}))


# --- 2 and 4: the simulated lesson with exactly those faults starts with no new attempt -----------


def test_the_lesson_of_the_trial_starts_without_a_new_attempt(client, monkeypatch) -> None:  # noqa: F811
    events, llm, cout = _start(client, monkeypatch, "trial")
    assert events[-1]["status"] == "valide", events[-1]
    assert llm.asked == ["debut"]  # no header repair, no new attempt: one call
    assert [c["appel"] for c in cout["start_calls"]] == ["debut"]
    assert cout["refusals"] == []
    header = next(e for e in events if e["type"] == "header")["header"]
    assert next(d for d in header["defs"] if d["name"] == "ta")["expr"] == "((2 + h)^2 - 2^2) / h"
    assert "unit" not in header["vars"][0] or header["vars"][0]["unit"] is None
    depart = cout["depart"]
    assert depart["refuse"] is False and depart["refus"] == 0
    assert depart["temps_perdu_s"] == 0.0 and depart["pret_s"] is not None
    assert len(depart["reparations_code"]) == 3  # Q11: the default level, in the journal
    assert "(par défaut)" in depart["reparations_code"][-1]
    # step 1 written in the same answer is kept (validated with the mended header)
    assert sum(1 for e in events if e["type"] == "step") == 1


def test_a_refused_start_is_counted_with_its_time_lost(client, monkeypatch) -> None:  # noqa: F811
    events, llm, cout = _start(client, monkeypatch, "refused")
    assert events[-1]["status"] == "valide", events[-1]
    depart = cout["depart"]
    assert depart["refuse"] is True and depart["refus"] >= 1
    assert depart["temps_perdu_s"] is not None and depart["temps_perdu_s"] >= 0
