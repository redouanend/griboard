"""M2: the variables declared in the header animate the scene (lessons written « au fil »).

Bench « visuel » of 14/12: the header of the cone declared `vars: t` and `defs: h, dhdt`, but
no step bound a drawing to them nor animated them (the water a fixed polygon, no curve h(t)).
Each step is written alone; nothing reminded the model of the variables, nothing checked that
a declared variable was used.

- `states`: for each declared variable, the drawings bound to it (through `defs` and groups,
  as `visuel` measures them) and whether an `animate` or a running `clock` moves it;
- `due`: the step at which the scene must be alive: the main step after the one that drew
  the first figure (the hand-made cone draws the cone in step 1 and binds the water, the
  curve and the clock in step 2: both pass);
- `error`: at that step, a declared variable bound to fewer than two drawings or never
  animated is refused, with what to do (`vars_unused: …`);
- `note`: the reminder told to the model with every step (variables, what is bound to them,
  animated or not), short.

M3 (bench Haiku after M2, 14/12): a variable that is a **time** (named `t`, or a unit of
time) must also have, at the step due, a **curve bound to it by its domain** (`"domain":
[0, "t"]`: it is traced while `t` runs); the time is the variable animated, never a second
variable for a quantity a def of `t` already gives (the cone: `h(t)` declared, `hh` animated
by hand); time never runs backward through an `animate` (a `set` is an explicit jump). One
message for all of them (`error`): refused once, then signalled, like `vars_unused`.

Expressions are read by the restricted parser (`visuel` → `expr.names_of`), never evaluated.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from app.generation import visuel

_rx = re.compile  # patterns only
MIN_BOUND = 2  # drawings bound to a variable (the level and a point or a curve)
NOTE_IDS = 6  # ids listed per variable in the note
# M3: the units that make a variable a time (lower case, as written in `unit`)
TIME_UNITS = frozenset(
    "s ms min h j an ans jour jours semaine semaines mois année années heure heures "
    "seconde secondes minute minutes day days year years".split()
)
BACK_EPS = 1e-9  # an `animate` to a lower value than this below the current one goes back

# M3: told with the start and the plan of a notion (with FIL_VARS)
FIL_TIME = (
    "**Temps** : si une grandeur dépend du temps, déclare `t` (unité de temps) dans `vars` et "
    "la grandeur en `def` de `t` (`h = …t…`) ; les dessins passent par cette `def` et c'est "
    "`t` qu'on anime, jamais une 2e variable pour la même grandeur ; une courbe de la grandeur "
    'en fonction du temps, `"domain": [0, "t"]`, se trace pendant l\'animation (exigée). Le '
    "temps ne recule pas : pour revenir à un instant, `set` puis dis-le. Chaque `def` se "
    "calcule sur tout l'intervalle de ses variables, bornes comprises (jamais une division "
    "par zéro à `min` : `max(…, 0.001)` ou des bornes plus étroites)."
)


def _dump(model: Any) -> dict:
    if isinstance(model, dict):
        return model
    if hasattr(model, "model_dump"):
        return model.model_dump(mode="json", exclude_unset=True, by_alias=True)
    return {}  # a stand-in without fields (tests): nothing declared


def _mini(step_id: str) -> bool:
    from app.generation.prompts import is_mini

    return is_mini(step_id)


@dataclass
class VarState:
    name: str
    unit: str = ""
    lo: float = 0.0
    hi: float = 0.0
    bound: list[str] = field(default_factory=list)  # drawings moved by it
    animated: bool = False

    @property
    def alive(self) -> bool:
        return len(self.bound) >= MIN_BOUND and self.animated


def declared(header: Any) -> list[dict]:
    head = _dump(header)
    return [v for v in head.get("vars") or [] if isinstance(v, dict) and v.get("name")]


def states(header: Any, steps: list[Any]) -> list[VarState]:
    """Each declared variable with the drawings bound to it and whether it is animated, over
    `steps` (dumped or models)."""
    head = _dump(header)
    variables = declared(head)
    if not variables:
        return []
    scenario = {"header": head, "steps": [_dump(s) for s in steps]}
    _, drawn = visuel.drawings(scenario)
    moving = visuel.animated_variables(scenario)
    out: list[VarState] = []
    for v in variables:
        name = str(v["name"])
        bound = [d.id for d in drawn if name in d.variables and d.id]
        out.append(
            VarState(
                name,
                str(v.get("unit") or ""),
                float(v.get("min", 0) or 0),
                float(v.get("max", 0) or 0),
                list(dict.fromkeys(bound)),
                name in moving,
            )
        )
    return out


def time_vars(header: Any) -> list[str]:
    """M3: the declared variables that are a time: named `t`, or with a unit of time."""
    out = []
    for v in declared(header):
        unit = str(v.get("unit") or "").strip().lower().rstrip(".")
        if v["name"] == "t" or unit in TIME_UNITS:
            out.append(str(v["name"]))
    return out


def _elements(step: Any):
    """Every element drawn by a step, groups and figures opened."""
    stack = [
        a.get("el")
        for a in visuel._actions(_dump(step))
        if a.get("do") == "draw" and isinstance(a.get("el"), dict)
    ]
    while stack:
        el = stack.pop(0)
        yield el
        stack += [i for i in el.get("items") or [] if isinstance(i, dict)]


def traced_curves(header: Any, steps: list[Any], var: str) -> list[str]:
    """M3: the curves whose domain moves with `var` (directly or through `defs`): they are
    traced while it is animated (`"domain": [0, "t"]`)."""
    deps = visuel._var_deps(_dump(header))
    out = []
    for step in steps:
        for el in _elements(step):
            if el.get("type") != "curve":
                continue
            moved: set[str] = set()
            for n in visuel._names(el.get("domain")):
                moved |= deps.get(n, set())
            if var in moved and el.get("id"):
                out.append(str(el["id"]))
    return list(dict.fromkeys(out))


def _of_time(header: Any, time: str) -> list[dict]:
    """The defs that depend on the time variable `time`."""
    head = _dump(header)
    deps = visuel._var_deps(head)
    return [
        d
        for d in head.get("defs") or []
        if isinstance(d, dict) and time in deps.get(str(d.get("name")), set())
    ]


def _animated_in(step: Any) -> list[str]:
    return [
        str(a["var"])
        for a in visuel._actions(_dump(step))
        if a.get("do") in ("animate", "clock") and isinstance(a.get("var"), str)
    ]


def _same_name(a: str, b: str) -> bool:
    """`hh`, `h2`, `h_eau` for `h` (either way round); never `vol` for `v`."""
    short, long_ = sorted((a, b), key=len)
    rest = long_[len(short) :]
    return long_.startswith(short) and bool(
        rest == short or re.fullmatch(r"\d+|_\w*", rest) or rest == short[-1:]
    )


def twins(header: Any) -> dict[str, tuple[str, str]]:
    """M3: the declared variables that are not a time while a def of the time gives the same
    quantity (same unit, or one name the start of the other: `hh` and `h(t)`) -> (def, time).
    Never required by `vars_unused` (the scene goes through the def)."""
    times = time_vars(header)
    out: dict[str, tuple[str, str]] = {}
    for v in declared(header):
        name, unit = str(v["name"]), str(v.get("unit") or "").strip()
        if name in times:
            continue
        for t in times:
            for d in _of_time(header, t):
                dn, du = str(d.get("name")), str(d.get("unit") or "").strip()
                if (du and du == unit) or _same_name(name, dn):
                    out.setdefault(name, (dn, t))
    return out


def doubles(header: Any, step: Any) -> list[tuple[str, str, str]]:
    """M3 (the cone of Haiku: `t` and `h(t)` declared, then `hh` animated by hand): the twins
    of a def of the time animated by `step` -> (variable, def, time)."""
    found = twins(header)
    return [(v, *found[v]) for v in dict.fromkeys(_animated_in(step)) if v in found]


# M3: the voice says why the time goes back (« Revenons au moment où… », the hand-made cones)
SAID_BACK = _rx(
    r"(?<!aller-)\b(revenons|reviens|revenir|retourn\w*|retour|reprenons|reprend\w*|recommen\w*|"
    r"rembobin\w*|en arrière|le moment où|au moment où|l'instant où|à l'instant)\b",
    re.IGNORECASE,
)


def _beats(step: Any):
    """(voice, actions) of each beat of a step, the solution's included."""
    d = _dump(step)
    beats = list(d.get("beats") or [])
    q = d.get("question")
    if isinstance(q, dict):
        beats += list(q.get("solution") or [])
    for b in beats:
        if isinstance(b, dict):
            acts = [a for a in b.get("do") or [] if isinstance(a, dict)]
            yield str(b.get("say") or ""), acts


def backwards(header: Any, previous: list[Any], step: Any) -> list[tuple[str, float, float]]:
    """M3: the `animate` of `step` that take a time variable back (`to` below its value then)
    without the voice of the beat saying it (`SAID_BACK`) -> (variable, from, to); a negative
    `clock` too. A `set` is an explicit jump: allowed; after a running `clock` the value is
    not known: not compared."""
    times = set(time_vars(header))
    if not times:
        return []
    value: dict[str, float | None] = {
        str(v["name"]): float(v.get("init", 0) or 0) for v in declared(header)
    }
    out = []
    for k, s in enumerate([*previous, step]):
        mine = k == len(previous)
        for say, acts in _beats(s):
            said = bool(SAID_BACK.search(say))
            for a in acts:
                var = a.get("var")
                if var not in times:
                    continue
                kind = a.get("do")
                if kind == "set" and isinstance(a.get("value"), int | float):
                    value[var] = float(a["value"])
                elif kind == "animate" and isinstance(a.get("to"), int | float):
                    now, to = value.get(var), float(a["to"])
                    if mine and not said and now is not None and to < now - BACK_EPS:
                        out.append((var, now, to))
                    value[var] = to
                elif kind == "clock":
                    rate = a.get("rate")
                    if mine and not said and isinstance(rate, int | float) and rate < 0:
                        out.append((var, value.get(var) or 0.0, float("nan")))
                    value[var] = None if rate else value.get(var)
    return out


def _main(header: Any) -> list[str]:
    plan = _dump(header).get("plan") or []
    return [str(p.get("id")) for p in plan if isinstance(p, dict) and not _mini(str(p.get("id")))]


def _methods(header: Any) -> set[str]:
    plan = _dump(header).get("plan") or []
    return {str(p.get("id")) for p in plan if isinstance(p, dict) and p.get("genre") == "methode"}


def _draws_figure(step: Any) -> bool:
    for act in visuel._actions(_dump(step)):
        el = act.get("el")
        if act.get("do") == "draw" and isinstance(el, dict) and el.get("type") == "figure":
            return True
    return False


def _figure_of(step: Any) -> str:
    for act in visuel._actions(_dump(step)):
        el = act.get("el")
        if act.get("do") == "draw" and isinstance(el, dict) and el.get("type") == "figure":
            return str(el.get("id"))
    return ""


def scene_step(header: Any, steps: list[Any]) -> str | None:
    """The main step that drew the first figure among `steps`, None if none did."""
    main = set(_main(header))
    for s in steps:
        d = _dump(s)
        if d.get("id") in main and _draws_figure(d):
            return str(d.get("id"))
    return None


def due_step(header: Any, steps: list[Any]) -> str | None:
    """The step at which the declared variables must be bound and animated: the main step
    after the scene step (the scene may be drawn still in one step, brought to life in the
    next); None when no figure is drawn yet or the plan ends there."""
    scene = scene_step(header, steps)
    if scene is None:
        return None
    main = _main(header)
    k = main.index(scene) if scene in main else -1
    if k < 0:
        return scene
    # a question of method (« À ton avis, on fait quoi ? », Q4) gives nothing away: skipped
    method = _methods(header)
    later = [m for m in main[k + 1 :] if m not in method]
    return later[0] if later else scene


def due(header: Any, previous: list[Any], step: Any) -> bool:
    """`step` is the step at which the scene must be alive (checked once, there)."""
    if not declared(header):
        return False
    sid = str(_dump(step).get("id"))
    if _mini(sid):
        return False
    return due_step(header, [*previous, step]) == sid


def error(header: Any, previous: list[Any], step: Any) -> str:
    """The problems of the scene's variables in `step`, in one message ('' when none):
    `vars_unused` (M2) and `curve_missing` (M3) at the step at which the scene must be alive;
    `time_double` and `time_back` (M3) at any main step that animates. Refused once (the
    first answer), then signalled: every message goes in the same repair."""
    sid = str(_dump(step).get("id"))
    if not declared(header) or _mini(sid):
        return ""
    parts = [
        _unused(header, previous, step),
        _curve_missing(header, previous, step),
        _double(header, step),
        _back(header, previous, step),
    ]
    return "\n".join(p for p in parts if p)


def _scene_figure(header: Any, previous: list[Any], step: Any) -> str:
    scene_id = scene_step(header, [*previous, step])
    found = next((s for s in [*previous, step] if _dump(s).get("id") == scene_id), None)
    return _figure_of(found) if found is not None else "scene"


def _unused(header: Any, previous: list[Any], step: Any) -> str:
    """`vars_unused: …` when `step` is the step at which the scene must be alive and a
    declared variable is bound to fewer than two drawings or never animated; '' otherwise."""
    if not due(header, previous, step):
        return ""
    spare = twins(header)  # M3: the scene goes through the def of the time instead
    dead = [s for s in states(header, [*previous, step]) if not s.alive and s.name not in spare]
    if not dead:
        return ""
    sid = _dump(step).get("id")
    scene = _scene_figure(header, previous, step)
    parts = []
    for s in dead:
        what = []
        if len(s.bound) < MIN_BOUND:
            got = ", ".join(f"`{i}`" for i in s.bound[:NOTE_IDS]) or "none"
            what.append(f"{len(s.bound)} drawing(s) bound ({got}), {MIN_BOUND} needed")
        if not s.animated:
            what.append("never animated")
        parts.append(f"`{s.name}`: " + ", ".join(what))
    names = ", ".join(f"`{s.name}`" for s in dead)
    first = dead[0].name
    return (
        f"vars_unused: step `{sid}`: the header declares {names} but the scene "
        f"(figure `{scene}`) does not use it ({'; '.join(parts)}). In this step, add to the figure "
        f'(`"in": "{scene}"`) at least {MIN_BOUND} drawings whose geometry is an expression '
        f"of `{first}` or of its `defs` (e.g. the water polygon with points like "
        f'`["300 - 50 * h", "510 - 100 * h"]`, a point `on` the axes with `"x": "{first}"`, '
        f'a curve with `"domain": [0, "{first}"]`), then animate it in a beat '
        f'(`{{"do": "animate", "var": "{first}", "to": <max>, "dur": 6}}` or '
        f'`{{"do": "clock", "var": "{first}", "rate": 2}}`), while the voice says what moves. '
        "Fixed coordinates do not move: bind them."
    )


def _curve_missing(header: Any, previous: list[Any], step: Any) -> str:
    """M3 (decision of Redouane, 14/12): at the step due, a time variable has at least one
    curve traced with it (its domain bound to it)."""
    if not due(header, previous, step):
        return ""
    steps = [*previous, step]
    missing = [t for t in time_vars(header) if not traced_curves(header, steps, t)]
    if not missing:
        return ""
    t = missing[0]
    sid = _dump(step).get("id")
    scene = _scene_figure(header, previous, step)
    of_t = [str(d.get("name")) for d in _of_time(header, t)]
    what = f"`{of_t[0]}`" if of_t else "the quantity that changes"
    return (
        f"curve_missing: step `{sid}`: `{t}` is a time, and no curve is traced with it. In "
        f'this step, add to the figure (`"in": "{scene}"`) axes (time → {what}) and a curve of '
        f"{what} against time whose domain grows with `{t}` "
        f'(`{{"type": "curve", "on": "<axes>", "fn": "<{what} with x for the time>", '
        f'"domain": [0, "{t}"]}}`), drawn before `{t}` is animated, so that it is traced '
        "while the scene moves; a point `on` the axes at its tip helps."
    )


def _double(header: Any, step: Any) -> str:
    found = doubles(header, step)
    if not found:
        return ""
    sid = _dump(step).get("id")
    v, d, t = found[0]
    return (
        f"time_double: step `{sid}`: `{v}` is animated by hand while the def `{d}` already "
        f"gives this quantity as a function of the time `{t}`. Do not animate `{v}`: bind the "
        f"drawings to `{d}` (their geometry an expression of `{d}`) and animate `{t}` "
        f'(`{{"do": "animate", "var": "{t}", "to": <later instant>, "dur": 6}}` or a `clock`), '
        "so that the scene follows the real time; never a back-and-forth « to see »."
    )


def _back(header: Any, previous: list[Any], step: Any) -> str:
    found = backwards(header, previous, step)
    if not found:
        return ""
    sid = _dump(step).get("id")
    v, now, to = found[0]
    how = f"from {_num(now)} back to {_num(to)}" if to == to else "with a negative `rate`"
    return (
        f"time_back: step `{sid}`: the time `{v}` is animated {how}: time never runs "
        f'backward. To show an earlier instant, `set` it (`{{"do": "set", "var": "{v}", '
        '"value": <instant>}`) in a beat whose voice says it (« Revenons à … »), then animate '
        "forward."
    )


def _num(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def note(header: Any, steps: list[Any], expect: str) -> str:
    """M2: the variables of the scene told with each step (what is bound, animated or not),
    and at the step due what it must do; '' without a declared variable."""
    if _mini(expect):  # an annex page: its own short drawing, no reminder (tokens)
        return ""
    found = states(header, steps)
    if not found:
        return ""
    head = _dump(header)
    defs = [str(d.get("name")) for d in head.get("defs") or [] if isinstance(d, dict)]
    times = time_vars(header)  # M3: a curve traced with each time
    curves = {t: traced_curves(header, steps, t) for t in times}
    lines = []
    for s in found:
        unit = f" {s.unit}" if s.unit else ""
        bound = ", ".join(f"`{i}`" for i in s.bound[:NOTE_IDS]) or "rien"
        more = f" (+{len(s.bound) - NOTE_IDS})" if len(s.bound) > NOTE_IDS else ""
        traced = ""
        if s.name in curves:
            got = ", ".join(f"`{i}`" for i in curves[s.name][:NOTE_IDS])
            traced = f" ; courbe tracée {got}" if got else " ; aucune courbe tracée"
        lines.append(
            f"`{s.name}` ({_num(s.lo)} à {_num(s.hi)}{unit}) : liés {bound}{more} ; "
            + ("animée" if s.animated else "pas encore animée")
            + traced
        )
    text = "Variables de la scène : " + " ; ".join(lines)
    if defs:
        text += " ; `defs` : " + ", ".join(f"`{d}`" for d in defs)
    text += "."
    scene = scene_step(header, steps)
    spare = twins(header)
    pending = any(not s.alive and s.name not in spare for s in found)
    pending = pending or any(not c for c in curves.values())
    curve = ""
    if times:
        curve = f', et une courbe `domain: [0, "{times[0]}"]` tracée pendant l\'animation'
    if pending and scene is None:
        text += (
            " La scène qui les montre se dessine (figure) puis, au plus tard à l'étape "
            f"suivante, {MIN_BOUND} dessins liés à chaque variable et une animation{curve} ; "
            "sinon refusé."
        )
    elif pending and due_step(header, steps) == expect:
        text += (
            f" Cette étape fait vivre la scène : au moins {MIN_BOUND} dessins liés à chaque "
            'variable ou à ses `defs` (niveau, point ou courbe `domain: [0, "t"]`), et '
            f"un `animate` ou un `clock` pendant que la voix dit ce qui bouge{curve} ; sinon "
            "refusé."
        )
    else:
        text += " Réutilise-les (`set`, `animate`, `clock`) plutôt que des positions fixes."
    for t in times:  # M3: the animation follows the time
        of_t = ", ".join(f"`{d.get('name')}`" for d in _of_time(header, t)) or "ses `defs`"
        text += (
            f" `{t}` est le temps : c'est `{t}` qu'on anime, les dessins passent par {of_t}, "
            "jamais une autre variable pour la même grandeur ; le temps ne recule pas (pour "
            "revenir à un instant : `set`, dit à voix haute)."
        )
    return text
