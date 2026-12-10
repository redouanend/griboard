"""R8 (test of 10/12, point 55): a plan of the start refused for its length is fitted by the
code instead of being asked again (one call less, ≈ 20 s at the start).

- Too short for its `length` (or for its level, `level_header`): the `length` is lowered to the
  longest one the plan fills (a lesson a bit shorter, never a new call). Below the shortest
  plan of all (`PLAN_FLOOR`), the plan is still asked again once (`_repair_header`).
- Too long: steps are merged (two titles that fit in one) or left out at the end of the plan,
  the last step (« À retenir ») always kept.
- Longer than the schema allows (`STEPS_MAX`): cut before validation (`clip_raw_plan`).
"""

from typing import Any

from app.generation.prompts import MIN_PLAN_LENGTH, is_mini, plan_count, plan_need
from app.scenario.models import STEPS_MAX

PLAN_FLOOR = MIN_PLAN_LENGTH["court"]  # fewer steps: asked again (a lesson needs them)
# the longest plan kept for each length (the prompt asks « at least » 4 / 5 / 7)
PLAN_MAX_LENGTH = {"court": 7, "moyen": 9, "long": 12}
PLAN_MAX = 12  # no length given
TITLE_MAX = 80
_LENGTHS = ("court", "moyen", "long")


def clip_raw_plan(raw: Any) -> Any:
    """The header as the model wrote it, its plan cut to `STEPS_MAX` entries (the last one
    kept) so that it passes the schema; anything else unchanged."""
    if not isinstance(raw, dict) or not isinstance(raw.get("plan"), list):
        return raw
    plan = raw["plan"]
    if len(plan) <= STEPS_MAX:
        return raw
    return {**raw, "plan": [*plan[: STEPS_MAX - 1], plan[-1]]}


def plan_max(header) -> int:
    length = getattr(header, "length", None)
    return PLAN_MAX_LENGTH.get(length or "", PLAN_MAX)


def _merged(a: str, b: str) -> str:
    b = b.strip()
    return f"{a.strip()} et {b[:1].lower()}{b[1:]}" if b else a


def _trim(plan: list, keep: int) -> list:
    """The plan with at most `keep` steps (mini-steps aside): the step before the last one is
    merged into the one before it when both titles fit in one, else left out."""
    items = list(plan)
    while plan_count(items) > keep:
        mains = [i for i, p in enumerate(items) if not is_mini(p.id)]
        k = mains[-2]  # the last one (« À retenir ») stays
        prev = mains[-3] if len(mains) >= 3 else None
        if prev is not None and prev > 0:  # never into the first step (the introduction)
            title = _merged(items[prev].title, items[k].title)
            if len(title) <= TITLE_MAX:
                dur = min(600.0, items[prev].dur + items[k].dur)
                items[prev] = items[prev].model_copy(update={"title": title, "dur": dur})
        del items[k]
    return items


def fit_plan(header):
    """(header, note): the header with a plan the start accepts, fitted by the code, and what
    was done ("" when nothing); (None, why) when the plan is too short even for a `court`
    lesson (asked again)."""
    count = plan_count(header.plan)
    need = plan_need(header)
    if count < need:
        if count < PLAN_FLOOR:
            return None, f"plan of {count} steps (at least {PLAN_FLOOR})"
        length = max((x for x in _LENGTHS if MIN_PLAN_LENGTH[x] <= count), key=_LENGTHS.index)
        old = getattr(header, "length", None) or "-"
        note = f"plan of {count} steps kept, length {old} -> {length} (at least {need} asked)"
        return header.model_copy(update={"length": length}), note
    most = plan_max(header)
    if count > most:
        plan = _trim(header.plan, most)
        note = f"plan of {count} steps cut to {plan_count(plan)} (at most {most})"
        return header.model_copy(update={"plan": plan}), note
    return header, ""
