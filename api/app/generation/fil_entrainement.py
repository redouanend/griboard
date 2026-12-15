"""X1: the practice exercise at the end of the board of a lesson « au fil ». Split out of
`fil.py` (N1a)."""

from typing import Any

from app.scenario.models import Section, Step

PRACTICE_LABEL = "Entraînement"


PRACTICE_SECTION = "à toi de jouer"


# (title, kind, genre) of each step of a practice exercise: the structure of Q4 (a question of
# method, the student computes, the result boxed, « À retenir »)
PRACTICE_STEPS: tuple[tuple[str, str, str | None], ...] = (
    ("l'énoncé", "explain", None),
    ("on fait quoi ?", "question", "methode"),
    ("à toi le calcul", "question", "calcul"),
    ("à retenir", "explain", None),
)


def practice_of(session: Any, step_id: str) -> dict | None:
    """X1: the practice exercise the step `step_id` belongs to, None when it is none."""
    for done in getattr(session, "practice", None) or []:
        if step_id in done["ids"]:
            return done
    return None


def practice_finals(session: Any) -> set[str]:
    """X1: the step where the student computes the practice's result (boxed when written)."""
    return {p["ids"][2] for p in getattr(session, "practice", None) or [] if len(p["ids"]) > 2}


def practice_zone(session: Any, expect: str, step: Step) -> Step:
    """X1: the first step of a practice exercise starts on a blank zone of the board, under
    everything written (never over it): its first section opens it (`Section.blank`); a step
    that does not start with a section gets one, written by the code. Cahier layout only."""
    done = practice_of(session, expect)
    header = getattr(session, "header", None)
    if done is None or done["ids"][0] != expect or getattr(header, "layout", "") != "cahier":
        return step
    first = step.beats[0]
    acts = list(first.do)
    if acts and isinstance(acts[0], Section):
        if acts[0].blank:
            return step
        acts[0] = acts[0].model_copy(update={"blank": True})
    else:
        title = done["title"]
        if expect in getattr(session, "numbering", {}):
            title = f"{session.numbering[expect]}. {title}"
        acts.insert(0, Section(do="section", title=title[:80], blank=True))
    beat = first.model_copy(update={"do": acts})
    return step.model_copy(update={"beats": [beat, *step.beats[1:]]})
