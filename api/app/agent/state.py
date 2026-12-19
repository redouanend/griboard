"""AG1: the agent's user message, built by the code from the lesson (`FilSession`) and what the
browser really presented (`PresentationState`, I1): tagged blocks, all of them data
(docs/recherche/AG0-agent.md § 1.2). The student's words and the lesson's texts can never close
a tag (`_data`)."""

import re
from dataclasses import dataclass, field
from typing import Any

from app.generation.presented import PresentationState
from app.scenario.titres import programme_lines

STATEMENT_MAX = 800
HEARD_MAX = 1000
BOARD_MAX = 30
EXCHANGES = 6  # the last turns of the agent shown


def _data(text: Any, limit: int = 300) -> str:
    """A text as data: no tag can be opened or closed from inside (whatever case or spaces)."""
    out = re.sub(r"<\s*/?\s*[A-Za-z_]+\s*>", " ", str(text or ""))
    return " ".join(out.split())[:limit]


@dataclass
class Lesson:
    """What the code knows of the lesson when the student speaks."""

    mode: str = "exercise"  # exercise or notion
    statement: str = ""
    level: str = ""
    # the programme as the board numbers it: (number, title, state) with state in
    # « faite », « en cours », « à venir »
    programme: list[tuple[int, str, str]] = field(default_factory=list)
    beat: int | None = None  # the beat being played of the step en cours
    board: list[tuple[str, str, str]] = field(default_factory=list)  # (id, text, type)
    sentence: str = ""  # the sentence being said when the student spoke
    log: list[dict] = field(default_factory=list)  # the agent's last turns (session.agent_log)


def programme_of(plan: list, played: set[str], current: str) -> list[tuple[int, str, str]]:
    """The lines of the programme (mini-steps aside) with their state."""
    out = []
    seen_current = False
    for n, item in enumerate(programme_lines(plan), start=1):
        if item.id == current:
            state, seen_current = "en cours", True
        elif item.id in played and not seen_current:
            state = "faite"
        else:
            state = "à venir"
        out.append((n, item.title, state))
    return out


def message(lesson: Lesson, state: PresentationState | None, heard: str) -> str:
    """The user message of one turn of the agent."""
    parts: list[str] = []
    mode = "une notion (un cours)" if lesson.mode == "notion" else "un exercice"
    head = [f"Mode : {mode}"]
    if lesson.level:
        head.append(f"Niveau : {_data(lesson.level, 60)}")
    if lesson.statement.strip():
        head.append(f"Énoncé : {_data(lesson.statement, STATEMENT_MAX)}")
    parts.append("<lecon>\n" + "\n".join(head) + "\n</lecon>")

    lines = [f"{n}. {_data(title, 100)} ({where})" for n, title, where in lesson.programme]
    current = next((n for n, _, w in lesson.programme if w == "en cours"), 0)
    if current:
        beat = f", au temps {lesson.beat}" if lesson.beat is not None else ""
        lines.append(f"Étape en cours : {current}{beat}")
    elif state is not None and state.etape == 0:
        lines.append("La leçon n'a pas encore commencé (ouverture).")
    parts.append("<programme>\n" + ("\n".join(lines) or "(vide)") + "\n</programme>")

    board = lesson.board[-BOARD_MAX:]
    if not board and state is not None and state.tableau:
        board = [(v.id, v.sens, v.type) for v in state.tableau[-BOARD_MAX:]]
    rows = []
    for b_id, text, kind in board:
        what = f" ({_data(kind, 20)})" if kind else ""
        rows.append(f"- {_data(b_id, 60)}{what} : {_data(text, 160)}")
    if state is not None and state.en_cours:
        rows.append(f"En train d'être écrit : {_data(state.en_cours, 60)}")
    parts.append("<tableau>\n" + ("\n".join(rows) or "(rien d'écrit)") + "\n</tableau>")

    said = list(state.dites[-3:]) if state is not None and state.dites else []
    if not said and lesson.sentence:
        said = [lesson.sentence]
    if said:
        body = "\n".join(f"- {_data(s)}" for s in said)
        parts.append(f"<dit>\n{body}\n(la dernière phrase a été coupée là)\n</dit>")

    if state is not None and state.question:
        wait = [f"Question posée à l'élève : {_data(state.question, 400)}"]
        if state.verdict:
            wait.append(f"Verdict déjà établi par le code : {state.verdict}")
        parts.append("<attente>\n" + "\n".join(wait) + "\n</attente>")

    turns = lesson.log[-EXCHANGES:]
    if turns:
        rows = []
        for t in turns:
            rows.append(f"- élève : {_data(t.get('eleve'), 200)}")
            if t.get("dit"):
                rows.append(f"  toi : {_data(t.get('dit'), 300)}")
            for tool in t.get("outils") or []:
                rows.append(
                    f"  outil {_data(tool.get('nom'), 30)} : {_data(tool.get('resultat'), 120)}"
                )
        parts.append("<echanges>\n" + "\n".join(rows) + "\n</echanges>")

    parts.append(f"<eleve>\n{_data(heard, HEARD_MAX)}\n</eleve>")
    return "\n\n".join(parts)
