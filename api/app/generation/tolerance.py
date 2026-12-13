"""Q5 (DECISIONS 13/12 1 h 50, point 6): the tolerance of a `number` answer, fitted by the
code after the step is validated (never a call, never a refused step).

Bench Q4 of 13/12: 0,21 W (found with the hint's rounded current) refused for 0,22 ± 0,005;
0,013 mol (2 significant figures asked) refused for 0,0125 ± 0,0003; 0,31 s (the error the
solution strikes, 2π/ω₀) accepted for 0,32 ± 0,01.
- `expr` is computed from the exact data (the header's constants and definitions);
- when the question asks a rounding (decimals, significant figures), or when the value is the
  exact one rounded, the tolerance covers one unit of that last place (a result found with
  rounded intermediate values is right);
- a typical error (the struck error of the solution, the `erreurs` of the question) is never
  within the tolerance: it is narrowed to 90 % of the way to the closest one.
"""

from __future__ import annotations

from typing import Any

from app.generation import mistakes
from app.scenario.checks import Env
from app.scenario.rounding import asked_places, rounds_to, written_places

NARROW = 0.9  # of the way to the closest typical error


def exact_value(answer: Any, header: Any) -> float | None:
    """`expr` computed from the exact data, None when it cannot be (a variable, no expr)."""
    expr = getattr(answer, "expr", None)
    if not expr or header is None:
        return None
    try:
        return float(Env(header, {}).value(expr))
    except Exception:  # noqa: BLE001 - a variable moving, a name unknown: not computed
        return None


def fitted_tol(question: Any, header: Any = None) -> tuple[float | None, str]:
    """The tolerance the answer should have, and why ('' when unchanged)."""
    answer = question.answer
    if answer.type != "number":
        return answer.tol if hasattr(answer, "tol") else None, ""
    value = float(answer.value)
    tol = float(answer.tol) if answer.tol is not None else 0.01 * abs(value)
    why: list[str] = []
    places = asked_places(question.ask, value)
    exact = exact_value(answer, header)
    if places is None and exact is not None and abs(exact - value) > 1e-9 * max(1.0, abs(value)):
        written = written_places(value)
        if rounds_to(exact, value, written):
            places = written
    if places is not None and value:
        unit = 10.0**-places
        if unit > tol and unit <= abs(value) / 2:
            tol = unit
            why.append(f"arrondi (±{unit:g})")
    errors = []
    for e in mistakes.completed(question):
        got = mistakes._number(e.reponse)
        if got is not None and abs(got - value) > 1e-12 * max(1.0, abs(value)):
            errors.append(got)
    near = [abs(e - value) for e in errors if abs(e - value) <= tol * (1 + 1e-6) + 1e-12]
    if near:
        tol = NARROW * min(near)
        why.append("erreur typique exclue")
    if not why:
        return answer.tol, ""
    return round(tol, 12), " ; ".join(why)


def fitted(step: Any, header: Any = None) -> tuple[Any, str]:
    """The step with the tolerance of its question fitted (a copy), and the line logged."""
    q = getattr(step, "question", None)
    if q is None or q.answer.type != "number":
        return step, ""
    tol, why = fitted_tol(q, header)
    if not why or tol == q.answer.tol:
        return step, ""
    answer = q.answer.model_copy(update={"tol": tol})
    question = q.model_copy(update={"answer": answer})
    line = f"tolérance {q.answer.tol!r} → {tol:g} ({why})"
    return step.model_copy(update={"question": question}), line
