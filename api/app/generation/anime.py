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

Expressions are read by the restricted parser (`visuel` → `expr.names_of`), never evaluated.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.generation import visuel

MIN_BOUND = 2  # drawings bound to a variable (the level and a point or a curve)
NOTE_IDS = 6  # ids listed per variable in the note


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
    """`vars_unused: …` when `step` is the step at which the scene must be alive and a
    declared variable is bound to fewer than two drawings or never animated; '' otherwise."""
    if not due(header, previous, step):
        return ""
    dead = [s for s in states(header, [*previous, step]) if not s.alive]
    if not dead:
        return ""
    sid = _dump(step).get("id")
    scene_id = scene_step(header, [*previous, step])
    found = next((s for s in [*previous, step] if _dump(s).get("id") == scene_id), None)
    scene = _figure_of(found) if found is not None else "scene"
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
    lines = []
    for s in found:
        unit = f" {s.unit}" if s.unit else ""
        bound = ", ".join(f"`{i}`" for i in s.bound[:NOTE_IDS]) or "rien"
        more = f" (+{len(s.bound) - NOTE_IDS})" if len(s.bound) > NOTE_IDS else ""
        lines.append(
            f"`{s.name}` ({_num(s.lo)} à {_num(s.hi)}{unit}) : liés {bound}{more} ; "
            + ("animée" if s.animated else "pas encore animée")
        )
    text = "Variables de la scène : " + " ; ".join(lines)
    if defs:
        text += " ; `defs` : " + ", ".join(f"`{d}`" for d in defs)
    text += "."
    scene = scene_step(header, steps)
    if any(not s.alive for s in found) and scene is None:
        text += (
            " La scène qui les montre se dessine (figure) puis, au plus tard à l'étape "
            f"suivante, {MIN_BOUND} dessins liés à chaque variable et une animation ; sinon "
            "refusé."
        )
    elif any(not s.alive for s in found) and due_step(header, steps) == expect:
        text += (
            f" Cette étape fait vivre la scène : au moins {MIN_BOUND} dessins liés à chaque "
            'variable ou à ses `defs` (niveau, point ou courbe `domain: [0, "t"]`), et '
            "un `animate` ou un `clock` pendant que la voix dit ce qui bouge ; sinon refusé."
        )
    else:
        text += " Réutilise-les (`set`, `animate`, `clock`) plutôt que des positions fixes."
    return text
