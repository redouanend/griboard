"""Exact computation with SymPy, built from the restricted parser's tree (expr.py).

Expressions are never given to SymPy as text (no `sympify`, `parse_expr` or `eval`): the
hand-written parser makes the tree, and each node is mapped here to a SymPy object from a
fixed table. Numbers become exact rationals (0.1 -> 1/10).

Used for:
- `checks` on a text or a formula: a number written in the text (`"Δ = 25"`) is declared
  with the expression that computes it (`{"expr": "b^2 - 4*a*c", "value": 25}`); the
  symbols are the constants, the defs and the variables at the moment the element is drawn
  (a variable that moves then cannot be used: show the value live with `{{...}}`);
- the `expr` of a number answer, and the symbolic comparison of expression answers
  (answers.py).
"""

import math
from collections.abc import Callable, Mapping

import sympy as sp

from . import expr as ex
from .report import Problem

ExprError = ex.ExprError

_ONE = sp.Integer(1)
_ZERO = sp.Integer(0)

_FUNCS: dict[str, Callable[..., sp.Expr]] = {
    "sin": sp.sin, "cos": sp.cos, "tan": sp.tan, "asin": sp.asin, "acos": sp.acos,
    "atan": sp.atan, "atan2": sp.atan2, "sinh": sp.sinh, "cosh": sp.cosh, "tanh": sp.tanh,
    "exp": sp.exp, "ln": sp.log, "log10": lambda x: sp.log(x, 10), "sqrt": sp.sqrt,
    "cbrt": lambda x: sp.real_root(x, 3), "abs": sp.Abs, "sign": sp.sign, "min": sp.Min,
    "max": sp.Max, "clamp": lambda x, lo, hi: sp.Min(sp.Max(x, lo), hi), "floor": sp.floor,
    "ceil": sp.ceiling, "round": lambda x: sp.floor(x + sp.Rational(1, 2)),
}  # fmt: skip
_COMPARE = {"<": sp.Lt, "<=": sp.Le, ">": sp.Gt, ">=": sp.Ge, "==": sp.Eq, "!=": sp.Ne}
assert set(_FUNCS) | {"if", "and", "or", "not"} == set(ex.FUNCTIONS)


def number(value: float) -> sp.Rational:
    """Exact rational of a float as written (0.1 -> 1/10)."""
    return sp.Rational(repr(float(value)))


def _cond(tree, name: Callable[[str], sp.Expr]):
    """A tree used as a condition: relational, logic, or `value != 0`."""
    kind = tree[0]
    if kind == "bin" and tree[1] in _COMPARE:
        return _COMPARE[tree[1]](to_sympy(tree[2], name), to_sympy(tree[3], name))
    if kind == "call" and tree[1] in ("and", "or"):
        op = sp.And if tree[1] == "and" else sp.Or
        return op(_cond(tree[2][0], name), _cond(tree[2][1], name))
    if kind == "call" and tree[1] == "not":
        return sp.Not(_cond(tree[2][0], name))
    return sp.Ne(to_sympy(tree, name), 0)


def to_sympy(tree, name: Callable[[str], sp.Expr]) -> sp.Expr:
    """SymPy object of a parser tree; `name` gives the value (or symbol) of each name."""
    kind = tree[0]
    if kind == "num":
        return number(tree[1])
    if kind == "name":
        if tree[1] == "pi":
            return sp.pi
        if tree[1] == "e":
            return sp.E
        return name(tree[1])
    if kind == "neg":
        return -to_sympy(tree[1], name)
    if kind == "bin":
        op = tree[1]
        if op in _COMPARE:
            return sp.Piecewise((_ONE, _cond(tree, name)), (_ZERO, True))
        a, b = to_sympy(tree[2], name), to_sympy(tree[3], name)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            return a / b
        return sp.Pow(a, b)
    fn, args = tree[1], tree[2]
    if fn == "if":
        then, other = to_sympy(args[1], name), to_sympy(args[2], name)
        return sp.Piecewise((then, _cond(args[0], name)), (other, True))
    if fn in ("and", "or", "not"):
        return sp.Piecewise((_ONE, _cond(tree, name)), (_ZERO, True))
    return _FUNCS[fn](*(to_sympy(a, name) for a in args))


def symbolic(expr: str) -> sp.Expr:
    """An expression with free symbols (expected answers). Raises ExprError."""
    return to_sympy(ex.parse(expr), lambda n: sp.Symbol(n, real=True))


def numeric(value: sp.Expr, expr: str) -> float:
    """Float of an exact value; ExprError when it is not a finite real number."""
    try:
        z = complex(sp.N(value, 30))
    except (TypeError, ValueError, ZeroDivisionError):
        raise ExprError(f"cannot compute {expr!r} (division by zero or undefined)") from None
    if abs(z.imag) > 1e-12 * max(1.0, abs(z.real)):
        raise ExprError(f"{expr!r} is not a real number (domain error)")
    if not math.isfinite(z.real):
        raise ExprError(f"{expr!r} is not finite")
    return z.real


class Env:
    """Exact values of the constants, defs and fixed variables of a header at one moment."""

    def __init__(self, header, values: Mapping[str, float | None]):
        self.consts = {c.name: number(c.value) for c in header.consts}
        self.vars = dict(values)
        self.defs = {d.name: d.expr for d in header.defs}
        self.cache: dict[str, sp.Expr] = {}

    def __call__(self, name: str) -> sp.Expr:
        if name in self.cache:
            return self.cache[name]
        if name in self.consts:
            value = self.consts[name]
        elif name in self.vars:
            v = self.vars[name]
            if v is None:
                raise _Moving(name)
            value = number(v)
        elif name in self.defs:
            value = to_sympy(ex.parse(self.defs[name]), self)
        else:
            raise ExprError(f"unknown name {name!r}")
        self.cache[name] = value
        return value

    def value(self, expr: str) -> float:
        return numeric(to_sympy(ex.parse(expr), self), expr)


class _Moving(ExprError):
    def __init__(self, name: str):
        super().__init__(name)
        self.name = name


def default_tol(value: float) -> float:
    """Half a unit of the last decimal written (0.159 -> 0.0005); integers: exact."""
    if float(value).is_integer():
        return 1e-9 * max(1.0, abs(value))
    text = repr(float(value))
    if "e" in text or "." not in text:
        return 1e-9 * max(1.0, abs(value))
    return 0.5 * 10 ** -len(text.split(".")[1]) + 1e-12


def _fmt(x: float) -> str:
    return f"{x:.6g}"


def compare(
    expr: str, value: float, tol: float | None, env: Env
) -> tuple[str | None, float | None]:
    """(problem, computed value): problem is None when `expr` equals `value` within tol."""
    try:
        computed = env.value(expr)
    except _Moving as err:
        return (
            f"{expr!r} uses {err.name!r}, which is moving (or not fixed) at that moment: "
            f"show the value live with {{{{{expr}}}}}",
            None,
        )
    except ExprError as err:
        return str(err), None
    tol = default_tol(value) if tol is None else tol
    if abs(computed - value) > tol:
        return f"says {_fmt(value)}, computed {_fmt(computed)}", computed
    return None, computed


def check_problems(scenario, timeline, scope: int) -> list[Problem]:
    """`calc` problems of the `checks` of the texts drawn from step `scope` on."""
    problems = []
    header = scenario.header
    for d in timeline.drawn.values():
        checks = getattr(d.el, "checks", None)
        if d.step < scope or not checks:
            continue
        env = Env(header, d.values)
        step = scenario.steps[d.step].id
        for c in checks:
            msg, computed = compare(c.expr, c.value, c.tol, env)
            if msg is None:
                continue
            if computed is not None:
                suggest = (
                    f"write {_fmt(computed)} (or show it live: {{{{{c.expr}}}}}), "
                    "or fix the check's expr"
                )
                msg = f"'{d.id}' {msg} ({c.expr})"
            else:
                suggest, msg = "", f"'{d.id}' check: {msg}"
            problems.append(Problem("calc", step, d.beat, (d.id,), msg, suggest))
    return problems
