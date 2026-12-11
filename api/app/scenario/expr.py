"""Expression strings used by bindings: lexical checks, a restricted parser and an evaluator.

The grammar is documented in docs/SCENARIO.md. Expressions are tokenized and parsed by hand
into a small tree of tuples, then evaluated by walking that tree with a fixed table of math
functions. Nothing here uses Python's own evaluation machinery, attributes or arbitrary calls.
"""

import math
import re
from collections.abc import Callable, Mapping
from functools import lru_cache

EXPR_MAX_LEN = 200
# Allowed characters: digits, letters, underscore, spaces, operators, parentheses, comma, dot.
EXPR_PATTERN = r"^[0-9A-Za-z_ +\-*/^().,<>=!]+$"


def _round(x: float) -> float:
    return math.floor(x + 0.5)


def _sign(x: float) -> float:
    return (x > 0) - (x < 0)


def _clamp(x: float, lo: float, hi: float) -> float:
    return min(max(x, lo), hi)


# name -> (min args, max args (None = any), implementation). if/and/or/not are lazy: below.
_MATH: dict[str, tuple[int, int | None, Callable[..., float]]] = {
    "sin": (1, 1, math.sin), "cos": (1, 1, math.cos), "tan": (1, 1, math.tan),
    "asin": (1, 1, math.asin), "acos": (1, 1, math.acos), "atan": (1, 1, math.atan),
    "atan2": (2, 2, math.atan2),
    "sinh": (1, 1, math.sinh), "cosh": (1, 1, math.cosh), "tanh": (1, 1, math.tanh),
    "exp": (1, 1, math.exp), "ln": (1, 1, math.log), "log10": (1, 1, math.log10),
    "sqrt": (1, 1, math.sqrt), "cbrt": (1, 1, math.cbrt), "abs": (1, 1, abs),
    "sign": (1, 1, _sign),
    "min": (1, None, lambda *a: min(a)), "max": (1, None, lambda *a: max(a)),
    "clamp": (3, 3, _clamp),
    "floor": (1, 1, math.floor), "ceil": (1, 1, math.ceil), "round": (1, 1, _round),
}  # fmt: skip
_LOGIC = {"if": (3, 3), "and": (2, 2), "or": (2, 2), "not": (1, 1)}

FUNCTIONS = frozenset(_MATH) | frozenset(_LOGIC)
CONSTANTS = frozenset({"pi", "e"})
_CONST_VALUES = {"pi": math.pi, "e": math.e}
RESERVED = FUNCTIONS | CONSTANTS

IDENT = r"\b([A-Za-z_][A-Za-z0-9_]*)\b(\s*\()?"  # a name, then "(" for a call
# Placeholder in a text or a formula: {{expr}} or {{expr:digits}}.
PLACEHOLDER = r"\{\{([^{}]+?)\}\}"

_TOKEN = (
    r"\s*(?:(?P<num>\d+(?:\.\d+)?(?:[eE]-?\d+)?)|(?P<name>[A-Za-z][A-Za-z0-9_]*)"
    r"|(?P<op><=|>=|==|!=|[-+*/^(),<>]))"
)
_COMPARE = ("<", "<=", ">", ">=", "==", "!=")


class ExprError(ValueError):
    """Syntax error, unknown name or function, or evaluation error (domain, division...)."""


# --- Parser ------------------------------------------------------------------------------
# Tree nodes: ("num", value) | ("name", n) | ("neg", a) | ("bin", op, a, b) | ("call", f, args)


def _tokenize(expr: str) -> list[tuple[str, str]]:
    tokens, pos = [], 0
    while pos < len(expr):
        if expr[pos:].strip() == "":
            break
        m = re.match(_TOKEN, expr[pos:])
        if not m:
            raise ExprError(f"unexpected {expr[pos:].strip()[0]!r} in {expr!r}")
        kind = m.lastgroup
        tokens.append((kind, m.group(kind)))
        pos += m.end()
    return tokens


class _Parser:
    def __init__(self, expr: str, user_functions: frozenset[str] = frozenset()):
        self.expr = expr
        self.tokens = _tokenize(expr)
        self.i = 0
        # F2: names of the header's defs read as one-argument functions (`f(2 + h)`), only
        # by `parse_calls` (the header mending); never evaluated as such
        self.user = user_functions

    def peek(self) -> tuple[str, str] | None:
        return self.tokens[self.i] if self.i < len(self.tokens) else None

    def take(self, value: str | None = None) -> tuple[str, str]:
        tok = self.peek()
        if tok is None:
            raise ExprError(f"unexpected end of {self.expr!r}")
        if value is not None and tok[1] != value:
            raise ExprError(f"expected {value!r} but found {tok[1]!r} in {self.expr!r}")
        self.i += 1
        return tok

    def at(self, *values: str) -> bool:
        tok = self.peek()
        return tok is not None and tok[0] == "op" and tok[1] in values

    def parse(self):
        node = self.cond()
        if self.peek() is not None:
            raise ExprError(f"unexpected {self.peek()[1]!r} in {self.expr!r}")
        return node

    def cond(self):
        node = self.sum()
        if self.at(*_COMPARE):
            op = self.take()[1]
            node = ("bin", op, node, self.sum())
            if self.at(*_COMPARE):
                raise ExprError(f"chained comparison in {self.expr!r}: use and(a, b)")
        return node

    def sum(self):
        node = self.product()
        while self.at("+", "-"):
            op = self.take()[1]
            node = ("bin", op, node, self.product())
        return node

    def product(self):
        node = self.unary()
        while self.at("*", "/"):
            op = self.take()[1]
            node = ("bin", op, node, self.unary())
        return node

    def unary(self):
        if self.at("-"):
            self.take()
            return ("neg", self.unary())
        return self.power()

    def power(self):
        node = self.atom()
        if self.at("^"):
            self.take()
            node = ("bin", "^", node, self.unary())
        return node

    def atom(self):
        kind, value = self.take()
        if kind == "num":
            return ("num", float(value))
        if kind == "name":
            if self.at("("):
                return self.call(value)
            if value in FUNCTIONS:
                raise ExprError(f"function {value!r} needs arguments in {self.expr!r}")
            return ("name", value)
        if value == "(":
            node = self.cond()
            self.take(")")
            return node
        raise ExprError(f"unexpected {value!r} in {self.expr!r}")

    def call(self, name: str):
        if name not in FUNCTIONS and name not in self.user:
            raise ExprError(f"unknown function {name!r} in {self.expr!r}")
        self.take("(")
        args = [self.cond()]
        while self.at(","):
            self.take()
            args.append(self.cond())
        self.take(")")
        if name in self.user:
            if len(args) != 1:
                raise ExprError(f"{name}() takes 1 argument(s) in {self.expr!r}")
            return ("call", name, tuple(args))
        lo, hi, *_ = _MATH.get(name) or _LOGIC[name]
        if len(args) < lo or (hi is not None and len(args) > hi):
            want = f"{lo}" if lo == hi else f"at least {lo}"
            raise ExprError(f"{name}() takes {want} argument(s) in {self.expr!r}")
        return ("call", name, tuple(args))


@lru_cache(maxsize=4096)
def parse(expr: str):
    """Parse an expression into a tree (cached). Raises ExprError."""
    if len(expr) > EXPR_MAX_LEN:
        raise ExprError(f"expression longer than {EXPR_MAX_LEN} characters")
    if not re.match(EXPR_PATTERN, expr):
        raise ExprError(f"expression {expr!r} contains forbidden characters")
    return _Parser(expr).parse()


def parse_calls(expr: str, user_functions: frozenset[str]):
    """F2: like `parse`, where the names of `user_functions` may also be called with one
    argument (`f(2 + h)`): the tree keeps them as ("call", name, (arg,)) nodes, to be expanded
    by the caller. Never cached, never evaluated. Raises ExprError."""
    if len(expr) > EXPR_MAX_LEN:
        raise ExprError(f"expression longer than {EXPR_MAX_LEN} characters")
    if not re.match(EXPR_PATTERN, expr):
        raise ExprError(f"expression {expr!r} contains forbidden characters")
    return _Parser(expr, frozenset(user_functions)).parse()


_LEVEL = {"<": 0, "<=": 0, ">": 0, ">=": 0, "==": 0, "!=": 0, "+": 1, "-": 1, "*": 2, "/": 2}


def _num_text(value: float) -> str:
    if float(value).is_integer() and abs(value) < 1e15:
        return str(int(value))
    return repr(float(value)).replace("e+", "e")


def unparse(tree) -> str:
    """F2: the text of a parser tree in the expression grammar (parentheses where the
    priorities need them); `parse(unparse(t))` gives `t` back for every tree of `parse`."""
    kind = tree[0]
    if kind == "num":
        return _num_text(tree[1])
    if kind == "name":
        return tree[1]
    if kind == "neg":
        inner = tree[1]
        text = unparse(inner)
        return f"-({text})" if inner[0] in ("bin", "neg") or text.startswith("-") else f"-{text}"
    if kind == "call":
        return f"{tree[1]}({', '.join(unparse(a) for a in tree[2])})"
    op, a, b = tree[1], tree[2], tree[3]
    if op == "^":  # right associative, above unary minus: both sides in parentheses if needed
        left = unparse(a)
        left = left if a[0] in ("num", "name", "call") and not left.startswith("-") else f"({left})"
        right = unparse(b)
        right = (
            right
            if b[0] in ("num", "name", "call") and not right.startswith("-")
            else (f"({right})")
        )
        return f"{left}^{right}"
    level = _LEVEL[op]

    def side(node, right: bool) -> str:
        text = unparse(node)
        if node[0] == "bin" and node[1] != "^":
            inner = _LEVEL[node[1]]
            if inner < level or (right and inner == level) or (level == 0 and inner == 0):
                return f"({text})"
        if node[0] == "neg" or (node[0] == "num" and text.startswith("-")):
            return f"({text})"
        return text

    return f"{side(a, False)} {op} {side(b, True)}"


def names(tree) -> set[str]:
    """Variable names used by a tree (constants excluded)."""
    kind = tree[0]
    if kind == "name":
        return set() if tree[1] in CONSTANTS else {tree[1]}
    if kind == "neg":
        return names(tree[1])
    if kind == "bin":
        return names(tree[2]) | names(tree[3])
    if kind == "call":
        return set().union(*(names(a) for a in tree[2]))
    return set()


# --- Evaluator -----------------------------------------------------------------------------


def _eval(tree, env: Mapping[str, float], expr: str) -> float:
    kind = tree[0]
    if kind == "num":
        return tree[1]
    if kind == "name":
        name = tree[1]
        if name in env:
            return env[name]
        if name in _CONST_VALUES:
            return _CONST_VALUES[name]
        raise ExprError(f"unknown name {name!r} in {expr!r}")
    if kind == "neg":
        return -_eval(tree[1], env, expr)
    if kind == "bin":
        op = tree[1]
        a, b = _eval(tree[2], env, expr), _eval(tree[3], env, expr)
        if op == "+":
            return a + b
        if op == "-":
            return a - b
        if op == "*":
            return a * b
        if op == "/":
            if b == 0:
                raise ExprError(f"division by zero in {expr!r}")
            return a / b
        if op == "^":
            if a == 0 and b < 0:
                raise ExprError(f"division by zero in {expr!r}")
            return math.pow(a, b)  # ValueError (not complex) for a < 0 and fractional b
        return float(
            {"<": a < b, "<=": a <= b, ">": a > b, ">=": a >= b, "==": a == b, "!=": a != b}[op]
        )
    name, args = tree[1], tree[2]
    if name == "if":
        branch = args[1] if _eval(args[0], env, expr) != 0 else args[2]
        return _eval(branch, env, expr)
    if name == "and":
        return float(_eval(args[0], env, expr) != 0 and _eval(args[1], env, expr) != 0)
    if name == "or":
        return float(_eval(args[0], env, expr) != 0 or _eval(args[1], env, expr) != 0)
    if name == "not":
        return float(_eval(args[0], env, expr) == 0)
    return _MATH[name][2](*(_eval(a, env, expr) for a in args))


@lru_cache(maxsize=4096)
def names_of(expr: str) -> frozenset[str]:
    """Variable names used by an expression (cached). Raises ExprError."""
    return frozenset(names(parse(expr)))


def evaluate(expr: str, env: Mapping[str, float]) -> float:
    """Value of an expression; env maps variable names to numbers. Raises ExprError."""
    key = tuple(sorted((n, env[n]) for n in names_of(expr) if n in env))
    return _evaluate(expr, key)


@lru_cache(maxsize=65536)
def _evaluate(expr: str, key: tuple) -> float:
    try:
        value = float(_eval(parse(expr), dict(key), expr))
    except ExprError:
        raise
    except ZeroDivisionError:
        raise ExprError(f"division by zero in {expr!r}") from None
    except (ValueError, OverflowError) as err:
        raise ExprError(f"math error in {expr!r} ({err})") from None
    if not math.isfinite(value):
        raise ExprError(f"non-finite value in {expr!r}")
    return value


# --- Static checks used by check.py ----------------------------------------------------------


def lexical_errors(expr: str, known: set[str]) -> list[str]:
    """Problems found without evaluating: charset, syntax, unknown names and functions."""
    if len(expr) > EXPR_MAX_LEN:
        return [f"expression longer than {EXPR_MAX_LEN} characters"]
    if not re.match(EXPR_PATTERN, expr):
        return [f"expression {expr!r} contains forbidden characters"]
    errors = []
    depth = 0
    for ch in expr:
        depth += (ch == "(") - (ch == ")")
        if depth < 0:
            break
    if depth != 0:
        return [f"unbalanced parentheses in {expr!r}"]
    for match in re.finditer(IDENT, expr):
        name, call = match.group(1), match.group(2)
        if call and name not in FUNCTIONS:
            errors.append(f"unknown function {name!r} in {expr!r}")
        elif not call and name not in known and name not in CONSTANTS and name not in FUNCTIONS:
            errors.append(f"unknown name {name!r} in {expr!r}")
    if errors:
        return errors
    try:
        parse(expr)
    except ExprError as err:
        return [str(err)]
    return []


def placeholders(text: str) -> list[tuple[str, int | None]]:
    """Expressions embedded in a text as {{expr}} or {{expr:digits}}."""
    found = []
    for match in re.finditer(PLACEHOLDER, text):
        body = match.group(1)
        expr, sep, digits = body.rpartition(":")
        if sep and digits.isdigit():
            found.append((expr.strip(), int(digits)))
        else:
            found.append((body.strip(), None))
    return found


def format_value(value: float, digits: int | None, lang: str = "fr") -> str:
    """How a live value {{expr:n}} is shown (default: up to 2 decimals, zeros trimmed)."""
    if digits is None:
        text = f"{value:.2f}".rstrip("0").rstrip(".")
    else:
        text = f"{value:.{digits}f}"
    if text in ("-0", "") or (text.startswith("-") and float(text) == 0):
        text = text.lstrip("-") or "0"
    if text.startswith("-"):
        text = "−" + text[1:]  # true minus sign
    return text.replace(".", ",") if lang.startswith("fr") else text
