"""Restricted expression parser and evaluator (never Python's own evaluation)."""

import math
import re
from pathlib import Path

import pytest

from app.scenario import expr as ex
from app.scenario.expr import ExprError, evaluate, format_value, lexical_errors


@pytest.mark.parametrize(
    ("text", "value"),
    [
        ("1 + 2 * 3", 7),
        ("(1 + 2) * 3", 9),
        ("2^3^2", 512),  # right associative
        ("-2^2", -4),
        ("2^-1", 0.5),
        ("10 / 4 - 1", 1.5),
        ("1.5e2 + 2E-1", 150.2),
        ("cbrt(27) + sqrt(16) + abs(-1)", 8),
        ("min(3, 1, 2) + max(1, 5)", 6),
        ("clamp(12, 0, 10)", 10),
        ("round(2.5) + floor(1.7) + ceil(1.2)", 3 + 1 + 2),
        ("sign(-3) + sign(0)", -1),
        ("atan2(1, 1) * 4", math.pi),
        ("ln(e) + log10(1000)", 4),
        ("3 > 2", 1),
        ("3 <= 2", 0),
        ("if(t > 5, 1, 2)", 2),
        ("and(1, 0) + or(1, 0) + not(0)", 2),
        ("if(t == 0, 1, 1 / t)", 1),  # the other branch is never evaluated
    ],
)
def test_evaluate(text, value):
    assert evaluate(text, {"t": 0}) == pytest.approx(value)


def test_variables_and_cache():
    assert evaluate("700 - 40 * h", {"h": 2.5}) == 600
    assert evaluate("700 - 40 * h", {"h": 5}) == 500
    assert ex.parse("700 - 40 * h") is ex.parse("700 - 40 * h")  # parsed once
    assert ex.names_of("cbrt(75 * t / (2 * pi))") == {"t"}


@pytest.mark.parametrize(
    ("text", "message"),
    [
        ("depth + 1", "unknown name 'depth'"),
        ("eval(h)", "unknown function 'eval'"),
        ("__import__(h)", "unexpected '_'"),
        ("h.real", "unexpected '.'"),
        ("open('x')", "forbidden characters"),
        ("1 / (h - 2)", "division by zero"),
        ("sqrt(h - 3)", "math error"),
        ("(h - 3)^0.5", "math error"),
        ("ln(0 * h)", "math error"),
        ("exp(1000)", "math error"),
        ("1 +", "unexpected end"),
        ("(1 + 2", "unexpected end"),
        ("1 < 2 < 3", "chained comparison"),
        ("clamp(1, 2)", "takes 3 argument"),
        ("max()", "unexpected ')'"),
        ("sin", "needs arguments"),
        ("2 3", "unexpected '3'"),
    ],
)
def test_errors(text, message):
    with pytest.raises(ExprError, match=re.escape(message)):
        evaluate(text, {"h": 2})


def test_lexical_errors_keep_their_messages():
    assert lexical_errors("eval(h)", {"h"}) == ["unknown function 'eval' in 'eval(h)'"]
    assert lexical_errors("depth", {"h"}) == ["unknown name 'depth' in 'depth'"]
    assert lexical_errors("(h", {"h"}) == ["unbalanced parentheses in '(h'"]
    assert lexical_errors("h * * 2", {"h"}) == ["unexpected '*' in 'h * * 2'"]
    assert lexical_errors("if(h > 1, h, 0)", {"h"}) == []


def test_format_value():
    assert format_value(3.14159, 1) == "3,1"
    assert format_value(2.0, None) == "2"
    assert format_value(-0.001, 1) == "0,0"
    assert format_value(1.5, 2, "en-GB") == "1.50"


def test_no_python_evaluation_in_the_code():
    app = Path(__file__).parents[1] / "app"
    pattern = re.compile(r"\beval\(|\bexec\(|\bcompile\(|sympify\(|parse_expr\(|new Function")
    hits = [
        f"{path.name}:{n}"
        for path in app.rglob("*.py")
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
        if pattern.search(line)
    ]
    assert hits == []
