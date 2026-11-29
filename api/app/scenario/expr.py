"""Expression strings used by bindings (S02: lexical checks only, no evaluation).

The grammar is documented in docs/SCENARIO.md. The safe parser and evaluator come in S03;
nothing here ever evaluates an expression.
"""

import re

EXPR_MAX_LEN = 200
# Allowed characters: digits, letters, underscore, spaces, operators, parentheses, comma, dot.
EXPR_PATTERN = r"^[0-9A-Za-z_ +\-*/^().,<>=!]+$"

FUNCTIONS = frozenset(
    {
        "sin", "cos", "tan", "asin", "acos", "atan", "atan2",
        "sinh", "cosh", "tanh",
        "exp", "ln", "log10", "sqrt", "cbrt", "abs", "sign",
        "min", "max", "clamp", "floor", "ceil", "round",
        "if", "and", "or", "not",
    }
)  # fmt: skip
CONSTANTS = frozenset({"pi", "e"})
RESERVED = FUNCTIONS | CONSTANTS

IDENT = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\b(\s*\()?")
_EXPR_RE = re.compile(EXPR_PATTERN)
# Placeholder in a text or a formula: {{expr}} or {{expr:digits}}.
PLACEHOLDER = re.compile(r"\{\{([^{}]+?)\}\}")


def lexical_errors(expr: str, known: set[str]) -> list[str]:
    """Problems detectable without parsing: charset, parentheses, unknown names."""
    if len(expr) > EXPR_MAX_LEN:
        return [f"expression longer than {EXPR_MAX_LEN} characters"]
    if not _EXPR_RE.match(expr):
        return [f"expression {expr!r} contains forbidden characters"]
    errors = []
    depth = 0
    for ch in expr:
        depth += (ch == "(") - (ch == ")")
        if depth < 0:
            break
    if depth != 0:
        errors.append(f"unbalanced parentheses in {expr!r}")
    for match in IDENT.finditer(expr):
        name, call = match.group(1), match.group(2)
        if call:
            if name not in FUNCTIONS:
                errors.append(f"unknown function {name!r} in {expr!r}")
        elif name not in known and name not in CONSTANTS:
            errors.append(f"unknown name {name!r} in {expr!r}")
    return errors


def placeholders(text: str) -> list[tuple[str, int | None]]:
    """Expressions embedded in a text as {{expr}} or {{expr:digits}}."""
    found = []
    for match in PLACEHOLDER.finditer(text):
        body = match.group(1)
        expr, sep, digits = body.rpartition(":")
        if sep and digits.isdigit():
            found.append((expr.strip(), int(digits)))
        else:
            found.append((body.strip(), None))
    return found
