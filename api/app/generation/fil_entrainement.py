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


# R48 (trials of 15/12, decisions of Redouane): one more exercise asked in the student's words
# (« donne-moi un exercice supplémentaire »): its statement alone, one step, one short call, on
# a free zone of the board; the student searches. Then he asks for the correction of one
# question (« corrige la question 1 ») or of the whole exercise (« corrige tout »): each
# correction is one more step, written under the statement (`FilGenerator.correction`).
PRACTICE_ALONE_TITLE = "à toi de chercher"
PRACTICE_ALONE: tuple[tuple[str, str, str | None], ...] = ((PRACTICE_ALONE_TITLE, "explain", None),)
CORRECTION_TITLE = "correction"
QUESTIONS_MAX = 9


def correction_title(label: str, question: int) -> str:
    """The title of a correction step: of one question (`question` ≥ 1) or of the whole (0)."""
    if question > 0:
        return f"{label} : {CORRECTION_TITLE} de la question {question}"
    return f"{label} : {CORRECTION_TITLE}"


def practice_of(session: Any, step_id: str) -> dict | None:
    """X1: the practice exercise the step `step_id` belongs to, None when it is none."""
    for done in getattr(session, "practice", None) or []:
        if step_id in done["ids"]:
            return done
    return None


def practice_finals(session: Any) -> set[str]:
    """X1: the step where the student computes the practice's result (boxed when written)."""
    done = getattr(session, "practice", None) or []
    # R48: the statement alone has no question step; its corrections box their results
    guided = {p["ids"][2] for p in done if len(p["ids"]) > 2 and not p.get("alone")}
    return guided | {i for p in done for i in (p.get("corrections") or {})}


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
