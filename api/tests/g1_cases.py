"""G1: replay of the refused answers of `fixtures/g1_refus.json` (shared by the tests and the
measure `python -m tests.g1_cases`, which prints the refusal rate)."""

import copy
import json
import sys
from pathlib import Path

from app.scenario.check import validate_header
from app.scenario.validate import validate_step

HERE = Path(__file__).parent
CASES = json.loads((HERE / "fixtures" / "g1_refus.json").read_text(encoding="utf-8"))["cases"]
_EXAMPLE = HERE.parent / "app" / "scenario" / "exemples" / "cone-cahier.json"


def _apply(step: dict, ops: list) -> None:
    for op, path, *value in ops:
        node = step
        for key in path[:-1]:
            node = node[key]
        if op == "set":
            node[path[-1]] = value[0]
        elif op == "del":
            del node[path[-1]]
        elif op == "append":
            node[path[-1]].append(value[0])


def run(case: dict):
    """The report of the step of `case` validated after the steps before it."""
    raw = json.loads(_EXAMPLE.read_text(encoding="utf-8"))
    header = validate_header(raw["header"])
    previous = []
    for i in range(case["step"]):
        report = validate_step(raw["steps"][i], header, previous)
        assert report.ok, report.errors
        previous.append(report.step)
    step = copy.deepcopy(raw["steps"][case["step"]])
    _apply(step, case["ops"])
    return validate_step(step, header, previous)


def main() -> int:
    refused = 0
    for case in CASES:
        report = run(case)
        refused += not report.ok
        what = (
            "valide"
            if report.ok
            else f"refuse ({','.join(sorted({e.type for e in report.errors}))})"
        )
        print(f"{case['name']:<45} {what:<22} fixes={len(report.fixes)}")
    print(f"refus : {refused}/{len(CASES)}")
    estimate()
    return 0


# Measured on 10/12 (llm_calls, 2 days): 6 Haiku steps out of 10 refused at the first answer;
# a lesson of 5 steps = 14 Haiku calls (0.023 $) + 1 escalation to Sonnet without cache (0.106 $)
REAL_TYPES = {"schema": 20, "overlap": 14, "column,mark": 2, "length": 1, "calc": 1}
HAIKU_CALL_USD = 0.023 / 14
ESCALATION_USD = 0.106
NO_CACHE_WRITE = 0.8  # G1: the escalation no longer writes the cache (2.00 $/M, not 2.50)


def estimate(steps: int = 5, base_calls: int = 14) -> dict:
    """Estimated text cost of a lesson of `steps` steps, before and after G1. Assumptions: an
    answer is refused with the same probability at each try (first answer or repair); a type
    of refusal is repaired by the code as often as in the fixtures (`column,mark`: every mark
    left out; `length` and `calc` never)."""
    share = {}
    for kind in ("schema", "overlap"):
        cases = [c for c in CASES if c["type"] == kind]
        share[kind] = sum(c["expect"] == "repare" for c in cases) / len(cases)
    share |= {"column,mark": 1.0, "length": 0.0, "calc": 0.0}
    total = sum(REAL_TYPES.values())
    repaired = sum(n * share[k] for k, n in REAL_TYPES.items()) / total
    out = {}
    for name, p, repairs, esc in (
        ("avant", 0.6, 2, 1.0),
        ("apres", 0.6 * (1 - repaired), 3, NO_CACHE_WRITE),
    ):
        calls = sum(p**k for k in range(repairs + 1))  # per step
        escalations = steps * p ** (repairs + 1)
        haiku = base_calls - steps * 1.96 + steps * calls  # the start and the rest unchanged
        cost = haiku * HAIKU_CALL_USD + escalations * ESCALATION_USD * esc
        out[name] = {
            "refus_1er_jet": round(p, 3),
            "appels_haiku": round(haiku, 1),
            "escalades": round(escalations, 4),
            "cout_usd": round(cost, 4),
        }
        print(f"{name}: {out[name]}")
    print(f"part des refus réparés par le code : {repaired:.0%}")
    return out


if __name__ == "__main__":
    sys.exit(main())
