"""Cross-check fixtures for the TypeScript ports of expr.py (web/src/lib/scenario/expr.ts) and
of clock.py (web/src/lib/board/timing.ts + vars.ts: values of the variables in time).

    uv run python -m app.scenario.fixtures          # writes the fixtures
    uv run python -m app.scenario.fixtures --check  # exit code 1 if they are stale

Vitest evaluates the same expressions with the port and compares (values, errors, formats),
and replays the examples' variables at the same lesson times (values of the vars and defs).
"""

import json
import math
import sys
from pathlib import Path

from . import expr as ex
from .clock import build_lesson, build_tracks, values_at
from .models import Scenario
from .timeline import header_env

OUT = Path(__file__).parents[3] / "web" / "src" / "lib" / "scenario" / "__fixtures__" / "expr.json"
OUT_VARS = OUT.with_name("vars.json")
EXAMPLES = Path(__file__).parent / "exemples"

_ENV = {"x": 1.5, "t": 12.0, "h": 2.25, "a": -3.0, "b": 0.0, "n": 4.0}

EXPRESSIONS = [
    "1", "2.5", "1e3", "1.5E-2", "pi", "e", "x", "-x", "--x", "- - 2",
    "1 + 2 * 3", "(1 + 2) * 3", "10 - 4 - 3", "100 / 10 / 5", "2 ^ 3 ^ 2", "-2 ^ 2",
    "2 ^ -1", "(-2) ^ 2", "(-8) ^ (1/3)", "x ^ 0.5", "0 ^ 0", "0 ^ -1", "b ^ 2",
    "1 / b", "x / (t - 12)", "sqrt(a)", "ln(b)", "ln(0 - 1)", "log10(1000)", "exp(1)",
    "exp(1000)", "asin(2)", "acos(0.5)", "atan(1)", "atan2(1, -1)", "sin(pi / 6)",
    "cos(x) ^ 2 + sin(x) ^ 2", "tan(x)", "sinh(1)", "cosh(1)", "tanh(0.5)", "cbrt(27)",
    "cbrt(-8)", "cbrt(75 * t / (2 * pi))", "abs(a)", "sign(a)", "sign(b)", "sign(x)",
    "min(3, 1, 2)", "max(a, b, x)", "min(x)", "clamp(t, 0, 10)", "clamp(a, 0, 10)",
    "floor(-2.5)", "ceil(-2.5)", "round(2.5)", "round(-2.5)", "round(0.49999)",
    "x < 2", "x <= 1.5", "x > 2", "x >= 2", "x == 1.5", "x != 1.5", "1 + 2 < 4",
    "if(x > 1, 10, 20)", "if(b, 1 / b, 0)", "and(x, b)", "or(b, x)", "not(b)", "not(x)",
    "if(and(x > 1, t < 20), 700 - 40 * h, 0)", "260 - 16 * h", "700 - 40 * h",
    "60 * a + 12", "x * x * x - 3 * x", "(t - 2) ^ 2 / 4 + 1", "h * n ^ 2 / 3",
    "1 < 2 < 3", "sqrt()", "sqrt(1, 2)", "atan2(1)", "clamp(1, 2)", "foo(1)", "y + 1",
    "sin", "2 +", "(1 + 2", "1 + 2)", "*2", "2 ** 3", "1..2", "a.b", "1 $ 2", "",
    "  3  ", "x+t*h-n/a", "pi * 2 ^ 2", "e ^ 1", "-sqrt(4)", "max(-1, -2) - min(1, 2)",
]  # fmt: skip

FORMATS = [
    (0.0, None), (-0.0, None), (1.0, None), (1.5, None), (2.25, None), (0.125, None),
    (0.375, 2), (2.675, 2), (1.005, 2), (0.5, 0), (1.5, 0), (2.5, 0), (-0.4, 0), (-0.004, 2),
    (3.14159, 1), (3.14159, 3), (1234.5678, 1), (-12.0, None), (100.0, None), (1e-7, None),
    (0.1 + 0.2, None), (159.0, 3), (12.3456, 0), (-1.25, 1), (9.995, 2), (7.0, 4),
    (math.pi, None), (math.e, 2), (2 / 3, None), (-2 / 3, 3), (1e6, None), (123456.789, 2),
]  # fmt: skip


def build() -> dict:
    cases = []
    for expr in EXPRESSIONS:
        case = {"expr": expr}
        try:
            # 12 significant digits: libm results differ in the last bits between systems
            case["value"] = float(f"{ex.evaluate(expr, _ENV):.12g}")
        except ex.ExprError as err:
            case["error"] = str(err)
        cases.append(case)
    formats = []
    for value, digits in FORMATS:
        for lang in ("fr", "en-GB"):
            formats.append(
                {
                    "value": value,
                    "digits": digits,
                    "lang": lang,
                    "text": ex.format_value(value, digits, lang),
                }
            )
    return {"env": _ENV, "cases": cases, "formats": formats}


def dump() -> str:
    return json.dumps(build(), ensure_ascii=False, indent=1) + "\n"


def _g(x: float) -> float:
    return float(f"{x:.12g}")


def build_vars() -> dict:
    """Values of the variables and defs of each example at the start, a third and two thirds of
    every played segment, without and with the solutions shown."""
    out = {}
    for path in sorted(EXAMPLES.glob("*.json")):
        scenario = Scenario.model_validate(json.loads(path.read_text(encoding="utf-8")))
        lesson = build_lesson(scenario)
        runs = []
        questions = sorted(s.id for s in scenario.steps if s.question is not None)
        for shown in ([], questions):
            tracks = build_tracks(scenario, set(shown))
            samples = []
            for seg, start in zip(lesson, tracks.starts, strict=True):
                if start is None:
                    continue
                for f in (0.0, 1 / 3, 2 / 3):
                    t = _g(start + seg.dur * f)
                    env = header_env(scenario.header, values_at(tracks, t))
                    samples.append({"t": t, "env": {k: _g(v) for k, v in sorted(env.items())}})
            runs.append({"shown": shown, "end": _g(tracks.end), "samples": samples})
        out[path.stem] = runs
    return out


def dump_vars() -> str:
    return json.dumps(build_vars(), ensure_ascii=False, indent=1) + "\n"


def main(argv: list[str]) -> int:
    stale = 0
    for out, text in ((OUT, dump()), (OUT_VARS, dump_vars())):
        if "--check" in argv:
            if not out.exists() or out.read_text(encoding="utf-8") != text:
                print(f"{out} is stale: run `uv run python -m app.scenario.fixtures`")
                stale = 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8", newline="\n")
        print(f"wrote {out}")
    return stale


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
