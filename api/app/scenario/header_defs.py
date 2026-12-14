"""F2: the named quantities of a start header (`vars`, `consts`, `defs`), mended by the code
before the header is refused, never asked again to the model. Only repairs that keep the
meaning of the lesson are made; each is a fix `("header", name, message)`, logged, never sent
back to the model:

- a def that calls another def as a function of one argument (`ta = (f(2 + h) - f(2)) / h`
  with `f = x^2`): the call is expanded (the body of `f`, its argument put in place of its
  one free variable), on the restricted parser's tree (`expr.parse_calls`), never by Python
  evaluation; the result is checked equal with SymPy (built from the trees, `checks.to_sympy`);
- defs written before the defs they use: put back in the order of their dependencies;
- a def still refused after that (unknown function or name) that no other def uses: left out.

A unit written empty (`"unit": ""`) is left out by `mend.mend_header` (structure errors).
"""

from typing import Any

import sympy as sp

from . import expr as ex
from .checks import to_sympy

Fix = tuple[str, str, str]


def _defs(raw: Any) -> list[dict]:
    defs = raw.get("defs") if isinstance(raw, dict) else None
    if not isinstance(defs, list):
        return []
    return [d for d in defs if isinstance(d, dict) and isinstance(d.get("name"), str)]


def _names(raw: dict, key: str) -> set[str]:
    items = raw.get(key)
    if not isinstance(items, list):
        return set()
    return {i["name"] for i in items if isinstance(i, dict) and isinstance(i.get("name"), str)}


def _argument(body, consts: set[str], defs: set[str]) -> str | None | bool:
    """The one free variable of a def read as a function (its argument); None when it has no
    variable (a constant function); False when it has several (which one is meant?)."""
    free = sorted(ex.names(body) - consts - defs)
    if len(free) > 1:
        return False
    return free[0] if free else None


def _put(tree, name: str, value):
    """`tree` with every `name` replaced by the tree `value`."""
    kind = tree[0]
    if kind == "name":
        return value if tree[1] == name else tree
    if kind == "neg":
        return ("neg", _put(tree[1], name, value))
    if kind == "bin":
        return ("bin", tree[1], _put(tree[2], name, value), _put(tree[3], name, value))
    if kind == "call":
        return ("call", tree[1], tuple(_put(a, name, value) for a in tree[2]))
    return tree


def _calls(tree, user: set[str]) -> set[str]:
    kind = tree[0]
    if kind == "neg":
        return _calls(tree[1], user)
    if kind == "bin":
        return _calls(tree[2], user) | _calls(tree[3], user)
    if kind == "call":
        found = {tree[1]} if tree[1] in user else set()
        return found.union(*(_calls(a, user) for a in tree[2]))
    return set()


def _expanded(tree, bodies: dict[str, tuple[Any, str | None]]):
    kind = tree[0]
    if kind == "neg":
        return ("neg", _expanded(tree[1], bodies))
    if kind == "bin":
        return ("bin", tree[1], _expanded(tree[2], bodies), _expanded(tree[3], bodies))
    if kind == "call":
        args = tuple(_expanded(a, bodies) for a in tree[2])
        if tree[1] in bodies:
            body, arg = bodies[tree[1]]
            return body if arg is None else _put(body, arg, args[0])
        return ("call", tree[1], args)
    return tree


def _same(before, after, bodies: dict[str, tuple[Any, str | None]]) -> bool:
    """SymPy check: the expanded tree equals the call of each function (sp.Lambda)."""
    symbol = lambda n: sp.Symbol(n, real=True)  # noqa: E731
    lambdas = {}
    for fname, (body, arg) in bodies.items():
        x = sp.Symbol(arg or "_x", real=True)
        lambdas[fname] = sp.Lambda(x, to_sympy(body, symbol))

    def call_tree(tree) -> sp.Expr:
        # each call of a def becomes a placeholder name, valued by its Lambda applied
        values: dict[str, sp.Expr] = {}

        def hide(node):
            if node[0] == "call" and node[1] in lambdas:
                key = f"_call{len(values)}"
                values[key] = lambdas[node[1]](call_tree(node[2][0]))
                return ("name", key)
            if node[0] == "neg":
                return ("neg", hide(node[1]))
            if node[0] == "bin":
                return ("bin", node[1], hide(node[2]), hide(node[3]))
            if node[0] == "call":
                return ("call", node[1], tuple(hide(a) for a in node[2]))
            return node

        plain = hide(tree)
        return to_sympy(plain, lambda n: values[n] if n in values else symbol(n))

    try:
        return sp.simplify(call_tree(before) - to_sympy(after, symbol)) == 0
    except Exception:  # noqa: BLE001 - a check that cannot conclude refuses the expansion
        return False


def _expand_calls(raw: dict, fixes: list[Fix]) -> None:
    defs = _defs(raw)
    consts = _names(raw, "consts")
    def_names = {d["name"] for d in defs}
    bodies: dict[str, tuple[Any, str | None]] = {}
    for d in defs:
        if not isinstance(d.get("expr"), str):
            continue
        try:
            body = ex.parse(d["expr"])
        except ex.ExprError:
            continue  # a function whose own body is refused is never put in place
        arg = _argument(body, consts, def_names)
        if arg is not False:
            bodies[d["name"]] = (body, arg)
    for i, d in enumerate(defs):
        text = d.get("expr")
        if not isinstance(text, str):
            continue
        user = set(bodies) - {d["name"]}
        try:
            tree = ex.parse_calls(text, frozenset(user))
        except ex.ExprError:
            continue
        called = _calls(tree, user)
        if not called:
            continue
        own = {k: v for k, v in bodies.items() if k in called}
        new_tree = _expanded(tree, own)
        new = ex.unparse(new_tree)
        if len(new) > ex.EXPR_MAX_LEN or not _same(tree, new_tree, own):
            continue
        try:
            ex.parse(new)
        except ex.ExprError:
            continue
        d["expr"] = new
        names = ", ".join(f"{n}(…)" for n in sorted(called))
        fixes.append(
            ("header", d["name"], f"defs[{i}]{{{d['name']}}}.expr: {names} expanded: {new!r}")
        )


def _deps(d: dict, def_names: set[str]) -> set[str]:
    try:
        return set(ex.names_of(d["expr"])) & def_names - {d["name"]}
    except (ex.ExprError, TypeError, KeyError):
        return set()


def _reorder(raw: dict, fixes: list[Fix]) -> None:
    defs = raw.get("defs")
    if not isinstance(defs, list) or not all(isinstance(d, dict) for d in defs):
        return
    named = _defs(raw)
    if len(named) != len(defs):
        return
    def_names = {d["name"] for d in defs}
    deps = {d["name"]: _deps(d, def_names) for d in defs}
    order: list[dict] = []
    placed: set[str] = set()
    left = list(defs)
    while left:
        ready = next((d for d in left if deps[d["name"]] <= placed), None)
        if ready is None:
            return  # a cycle: left as written (refused)
        order.append(ready)
        placed.add(ready["name"])
        left.remove(ready)
    if [d["name"] for d in order] != [d["name"] for d in defs]:
        raw["defs"] = order
        fixes.append(("header", "", "defs put in the order of their dependencies"))


def _drop_refused(raw: dict, fixes: list[Fix]) -> None:
    defs = raw.get("defs")
    if not isinstance(defs, list):
        return
    known = _names(raw, "vars") | _names(raw, "consts")
    kept: list = []
    for i, d in enumerate(defs):
        if not isinstance(d, dict) or not isinstance(d.get("expr"), str):
            kept.append(d)  # the structure check speaks for it
            continue
        errors = ex.lexical_errors(d["expr"], known)
        name = d.get("name")
        used = any(
            isinstance(o, dict) and isinstance(o.get("expr"), str) and _uses(o["expr"], name)
            for o in defs
            if o is not d
        )
        if errors and not used:
            fixes.append(("header", str(name), f"defs[{i}]{{{name}}} left out ({errors[0]})"))
            continue
        kept.append(d)
        if isinstance(name, str):
            known.add(name)
    if len(kept) != len(defs):
        raw["defs"] = kept


def _uses(text: str, name: Any) -> bool:
    import re

    return isinstance(name, str) and re.search(rf"\b{re.escape(name)}\b", text) is not None


def mend_defs(raw: Any) -> list[Fix]:
    """F2: the defs of a raw header mended in place (see the module docstring); the fixes."""
    fixes: list[Fix] = []
    if not isinstance(raw, dict) or not _defs(raw):
        return fixes
    known = _names(raw, "vars") | _names(raw, "consts")
    refused = False
    for d in _defs(raw):
        if isinstance(d.get("expr"), str) and ex.lexical_errors(d["expr"], known):
            refused = True
        known.add(d["name"])
    if not refused:
        return fixes
    _expand_calls(raw, fixes)
    _reorder(raw, fixes)
    _drop_refused(raw, fixes)
    return fixes


# --- M3: a def evaluated on the whole range of the variables -----------------------------

DOMAIN_SAMPLES = 41  # values of each variable, both bounds included
DOMAIN_CORNERS = 3  # at most this many variables: every combination of their bounds too


def _samples(header) -> list[dict[str, float]]:
    """Values of the variables where the defs must evaluate: each variable over [min, max]
    (bounds included) with the others at their initial value, then every combination of the
    bounds (a few variables)."""
    variables = list(header.vars)
    init = {v.name: float(v.init) for v in variables}
    out: list[dict[str, float]] = [dict(init)]
    for v in variables:
        lo, hi = float(v.min), float(v.max)
        for k in range(DOMAIN_SAMPLES):
            out.append({**init, v.name: lo + (hi - lo) * k / (DOMAIN_SAMPLES - 1)})
    if 1 < len(variables) <= DOMAIN_CORNERS:
        corners: list[dict[str, float]] = [{}]
        for v in variables:
            corners = [{**c, v.name: float(b)} for c in corners for b in (v.min, v.max)]
        out += corners
    return out


def _where(values: dict[str, float], header) -> str:
    parts = []
    for v in header.vars:
        x = values[v.name]
        bound = " (min)" if x == v.min else " (max)" if x == v.max else ""
        parts.append(f"{v.name} = {x:g}{bound}")
    return ", ".join(parts)


def domain_errors(header) -> list[tuple[int, str, str]]:
    """M3 (bench « visuel » of 14/12, the lying tank: `Q / (2 * sqrt(R^2 - (R - h)^2) * L)`
    divides by zero at h = 0, the lesson died): each def computed by the restricted
    evaluator (never Python's) on the range of the variables, bounds included; a def that
    fails somewhere -> (index, name, message). The model guards it or narrows the range."""
    if not header.defs:
        return []
    consts = {c.name: float(c.value) for c in header.consts}
    failed: dict[int, str] = {}
    for values in _samples(header):
        env = {**consts, **values}
        for i, d in enumerate(header.defs):
            if i in failed:
                env.pop(d.name, None)
                continue
            try:
                env[d.name] = ex.evaluate(d.expr, env)
            except ex.ExprError as err:
                if "unknown name" in str(err):  # told by the lexical check
                    break
                where = _where(values, header)
                failed[i] = (
                    f"does not evaluate at {where}: {err}. A def must evaluate on the whole "
                    "range of the variables, bounds included: guard it (e.g. "
                    "`max(<denominator>, 0.001)`, `if(h > 0, <expr>, 0)`) or move `min`/`max` "
                    "of the variable where it is defined"
                )
                break
    return [(i, header.defs[i].name, msg) for i, msg in sorted(failed.items())]
