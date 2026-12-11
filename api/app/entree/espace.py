"""B3 (DECISIONS 11/12 03 h 10): « Mon examen » becomes a course (« Un cours » on the home page).

A course sent gives a plan in chapters and notions (the short call of E2 groups its notions,
else one chapter); the student changes it: renames, moves, removes, adds a notion by a sentence
(plain code, no model). Each notion is « À voir » (`-`), « En cours » (`e`, with its lesson to
take up) or « Vue » (`v`); the page shows the progress of each chapter and of the course and
proposes the next notion. After a notion seen, a small exercise (the 1st question of the quiz of
its recap, A3) is proposed once (`exercice`).

The plan is kept with the account (table `course_spaces`, migration 0020) as long as the text
of its course (kept.COURSE_DAYS days), both prolonged each time the course is used (`touch`).
Erased with the account, purged by the daily task. Without a database (dev, tests): kept in
this process. Logs carry the page's id, never a notion's name.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Literal

from pydantic import BaseModel, Field
from sqlalchemy import delete, select

from app.accounts.models import CourseSpace, CourseText, aware, now
from app.config import get_settings
from app.entree.exam import NOTION_CHARS

log = logging.getLogger(__name__)

SPACE_DAYS = 30  # as the text of the course (kept.COURSE_DAYS)
NOTIONS_MAX = 30  # notions in a plan (the student may add some)
CHAPTERS_MAX = 12
CHAPTER_CHARS = 80
TOUCH_EVERY = timedelta(hours=1)  # a page only read prolongs its days at most once an hour
State = Literal["-", "e", "v"]
_rx = re.compile  # patterns only (no Python evaluation anywhere)
SESSION = _rx(r"^[A-Za-z0-9_-]{1,40}$")
MOCK = "blanc"
_MEMORY: dict[str, tuple[str | None, dict[str, Any]]] = {}  # without a database


class PlanError(ValueError):
    """A change the plan refuses (said to the student as is)."""


class Notion(BaseModel):
    id: str
    titre: str
    etat: State = "-"
    session: str = ""
    vue_le: str = ""  # when it was seen (ISO): the exercise of the latest one first
    exercice: bool = False  # its small exercise answered (or skipped)


class Chapter(BaseModel):
    id: str
    titre: str
    notions: list[Notion] = Field(default_factory=list)


class Mock(BaseModel):
    etat: State = "-"
    session: str = ""


class Plan(BaseModel):
    chapitres: list[Chapter] = Field(default_factory=list)
    blanc: Mock = Field(default_factory=Mock)
    suivant: int = 1  # the next id (never given twice: a lesson keeps pointing at its notion)

    def new_id(self, prefix: str) -> str:
        out = f"{prefix}{self.suivant}"
        self.suivant += 1
        return out

    def notions(self) -> list[Notion]:
        return [n for c in self.chapitres for n in c.notions]


# --- the plan ------------------------------------------------------------------------------------


def clean(text: object, limit: int = NOTION_CHARS) -> str:
    out = re.sub(r"\s+", " ", str(text or "")).strip(" .;:«»\"'-–•")
    if len(out) > limit:
        cut = out[:limit].rsplit(" ", 1)[0]
        out = cut if len(cut) >= limit // 2 else out[:limit]
    return out.strip()


_ASKING = _rx(
    r"^(?:(?:et\s+)?(?:peux-tu\s+|tu\s+peux\s+|merci\s+d[e']\s*)?"
    r"(?:ajoute[rz]?|rajoute[rz]?|mets|mettre|il\s+manque|j'aimerais|je\s+voudrais|je\s+veux)"
    r"(?:\s+(?:aussi|encore))?\s+)?"
    r"(?:(?:une\s+|la\s+)?notion\s+(?:sur|de|d'|du|des)\s*|(?:un\s+point\s+sur)\s+)?",
    re.IGNORECASE,
)


def notion_from(sentence: str) -> str:
    """A notion added by a sentence (« ajoute la notion sur les intervalles de confiance ») named
    by the code: the asking words left out, the first letter in capital. Never a model."""
    text = clean(sentence, 400)
    text = _ASKING.sub("", text, count=1).strip()
    text = clean(text)
    return text[:1].upper() + text[1:] if text else ""


def new_plan(chapters: list[tuple[str, list[str]]]) -> Plan:
    plan = Plan()
    total = 0
    for title, names in chapters[:CHAPTERS_MAX]:
        chapter = Chapter(id=plan.new_id("c"), titre=clean(title, CHAPTER_CHARS) or "Le cours")
        for name in names:
            name = clean(name)
            if name and total < NOTIONS_MAX:
                chapter.notions.append(Notion(id=plan.new_id("n"), titre=name))
                total += 1
        plan.chapitres.append(chapter)
    return plan


def from_flat(title: str, notions: list[str], states: list[str], sessions: list[str]) -> Plan:
    """A page « Mon examen » made before B3 (kept in « Mes tableaux » only): one chapter, its
    states and lessons kept; the mock exam last."""
    plan = new_plan([(title, notions)])
    for i, n in enumerate(plan.notions()):
        _set(n, states[i] if i < len(states) else "-", sessions[i] if i < len(sessions) else "")
        n.exercice = n.etat == "v"  # seen before B3: no exercise proposed afterwards
    rest = len(notions)
    mock = plan.blanc
    state = states[rest] if rest < len(states) else "-"
    _set(mock, state, sessions[rest] if rest < len(sessions) else "")
    return plan


def _set(item: Notion | Mock, state: str, session: str = "") -> None:
    if state in ("e", "v"):
        # a notion seen stays seen when its board is opened again
        item.etat = "v" if item.etat == "v" else state  # type: ignore[assignment]
        if state == "v":
            item.etat = "v"
    if session and SESSION.match(session):
        item.session = session


def _find(plan: Plan, target: str) -> tuple[Chapter | None, Notion | None]:
    for c in plan.chapitres:
        if c.id == target:
            return c, None
        for n in c.notions:
            if n.id == target:
                return c, n
    raise PlanError("Cette partie du plan n'existe plus.")


class Change(BaseModel):
    """One change of the plan (POST /examen/{id}/plan)."""

    op: Literal["renommer", "deplacer", "retirer", "ajouter", "chapitre"]
    cible: str = Field(default="", max_length=12)  # a notion (`n…`) or a chapter (`c…`)
    titre: str = Field(default="", max_length=400)  # renommer, chapitre
    phrase: str = Field(default="", max_length=400)  # ajouter
    chapitre: str = Field(default="", max_length=12)  # deplacer (a notion), ajouter
    position: int = Field(default=0, ge=0, le=NOTIONS_MAX)


def apply(plan: Plan, change: Change) -> Plan:
    """The plan changed (a copy); PlanError when the change cannot be made."""
    plan = plan.model_copy(deep=True)
    if change.op == "renommer":
        chapter, notion = _find(plan, change.cible)
        limit = NOTION_CHARS if notion else CHAPTER_CHARS
        title = clean(change.titre, limit)
        if not title:
            raise PlanError("Donne-lui un nom.")
        if notion:
            notion.titre = title
        elif chapter:
            chapter.titre = title
        return plan
    if change.op == "retirer":
        chapter, notion = _find(plan, change.cible)
        assert chapter is not None
        left = len(plan.notions()) - (1 if notion else len(chapter.notions))
        if left < 1:
            raise PlanError("Garde au moins une notion dans ton cours.")
        if notion:
            chapter.notions = [n for n in chapter.notions if n.id != notion.id]
        else:
            plan.chapitres = [c for c in plan.chapitres if c.id != chapter.id]
        return plan
    if change.op == "deplacer":
        chapter, notion = _find(plan, change.cible)
        assert chapter is not None
        if notion is None:  # a chapter among the chapters
            plan.chapitres.remove(chapter)
            plan.chapitres.insert(min(change.position, len(plan.chapitres)), chapter)
            return plan
        target = chapter
        if change.chapitre:
            target, inside = _find(plan, change.chapitre)
            if target is None or inside is not None:
                raise PlanError("Cette partie du plan n'existe plus.")
        chapter.notions.remove(notion)
        target.notions.insert(min(change.position, len(target.notions)), notion)
        return plan
    if change.op == "ajouter":
        name = notion_from(change.phrase)
        if not name:
            raise PlanError("Écris la notion à ajouter en une phrase.")
        if len(plan.notions()) >= NOTIONS_MAX:
            raise PlanError(f"Ton cours a déjà {NOTIONS_MAX} notions : retires-en une d'abord.")
        if change.chapitre:
            target, inside = _find(plan, change.chapitre)
            if target is None or inside is not None:
                raise PlanError("Cette partie du plan n'existe plus.")
        elif plan.chapitres:
            target = plan.chapitres[-1]
        else:
            target = Chapter(id=plan.new_id("c"), titre="Le cours")
            plan.chapitres.append(target)
        target.notions.append(Notion(id=plan.new_id("n"), titre=name))
        return plan
    # « chapitre »: a new chapter, empty, at the end
    title = clean(change.titre, CHAPTER_CHARS)
    if not title:
        raise PlanError("Donne un nom au chapitre.")
    if len(plan.chapitres) >= CHAPTERS_MAX:
        raise PlanError(f"Ton cours a déjà {CHAPTERS_MAX} chapitres.")
    plan.chapitres.append(Chapter(id=plan.new_id("c"), titre=title))
    return plan


def mark(
    plan: Plan, target: str, state: str, session: str = "", moment: datetime | None = None
) -> Plan:
    """The state of a notion (or of the mock exam) after its board was opened or finished."""
    plan = plan.model_copy(deep=True)
    if target == MOCK:
        _set(plan.blanc, state, session)
        return plan
    _, notion = _find(plan, target)
    if notion is None:
        raise PlanError("Cette notion n'existe plus.")
    was = notion.etat
    _set(notion, state, session)
    if notion.etat == "v" and was != "v":
        notion.vue_le = (moment or now()).isoformat()
    return plan


def exercise_done(plan: Plan, target: str) -> Plan:
    plan = plan.model_copy(deep=True)
    _, notion = _find(plan, target)
    if notion is None:
        raise PlanError("Cette notion n'existe plus.")
    notion.exercice = True
    return plan


def next_notion(plan: Plan) -> Notion | None:
    """The notion proposed next: the one in progress first, else the first to see after the
    last one seen (in the plan's order), else the first to see."""
    notions = plan.notions()
    for n in notions:
        if n.etat == "e":
            return n
    seen = [i for i, n in enumerate(notions) if n.etat == "v"]
    after = seen[-1] + 1 if seen else 0
    for n in notions[after:] + notions[:after]:
        if n.etat == "-":
            return n
    return None


def exercise_of(plan: Plan) -> Notion | None:
    """The notion whose small exercise is proposed: the latest seen, with its lesson, whose
    exercise was neither answered nor skipped."""
    waiting = [n for n in plan.notions() if n.etat == "v" and n.session and not n.exercice]
    return max(waiting, key=lambda n: n.vue_le, default=None)


def public(space_id: str, title: str, lecture: str | None, plan: Plan, date: datetime) -> dict:
    """What the page gets: the plan with the progress of each chapter and of the course."""
    chapters = []
    for c in plan.chapitres:
        seen = sum(n.etat == "v" for n in c.notions)
        chapters.append(
            {
                "id": c.id,
                "titre": c.titre,
                "notions": [n.model_dump() for n in c.notions],
                "vues": seen,
                "total": len(c.notions),
            }
        )
    notions = plan.notions()
    following = next_notion(plan)
    exercise = exercise_of(plan)
    return {
        "id": space_id,
        "titre": title,
        "lecture": lecture,
        "chapitres": chapters,
        "blanc": plan.blanc.model_dump(),
        "vues": sum(n.etat == "v" for n in notions),
        "total": len(notions),
        "suivante": following.id if following else None,
        "exercice": exercise.id if exercise else None,
        "date": date.isoformat(),
    }


# --- kept with the account -----------------------------------------------------------------------


@dataclass
class Space:
    id: str
    owner: str | None
    lecture: str | None
    title: str
    plan: Plan
    created_at: datetime
    updated_at: datetime

    def public(self) -> dict:
        return public(self.id, self.title, self.lecture, self.plan, self.created_at)


def _student(owner: str | None) -> str | None:
    return owner[2:] if owner and owner.startswith("s:") else None


def _db() -> bool:
    return bool(get_settings().database_url)


async def save(space: Space, moment: datetime | None = None) -> None:
    """The space written (made or changed): its days, and those of its course, start again."""
    moment = moment or now()
    space.updated_at = moment
    if not _db():
        _MEMORY[space.id] = (space.owner, _row(space))
        return
    student = _student(space.owner)
    if student is None:
        return  # no account: nothing kept (a database always asks for one first)
    from app.db import get_sessionmaker

    async with get_sessionmaker()() as db:
        row = await db.get(CourseSpace, space.id)
        if row is None:
            row = CourseSpace(id=space.id, student_id=student, created_at=space.created_at)
            db.add(row)
        elif row.student_id != student:
            raise PlanError("Ce cours n'existe pas.")
        row.lecture = space.lecture
        row.title = space.title[:200]
        row.plan = space.plan.model_dump_json()
        row.updated_at = moment
        row.expires_at = moment + timedelta(days=SPACE_DAYS)
        await _prolong_course(db, space.lecture, student, moment)
        await db.commit()


async def _prolong_course(db, lecture: str | None, student: str, moment: datetime) -> None:
    """The text of the course kept as long as its space is used."""
    if not lecture:
        return
    course = await db.get(CourseText, lecture)
    if course is None or course.student_id != student:
        return
    until = moment + timedelta(days=SPACE_DAYS)
    if aware(course.expires_at) < until:
        course.expires_at = until


def _row(space: Space) -> dict[str, Any]:
    return {
        "lecture": space.lecture,
        "title": space.title,
        "plan": space.plan.model_dump_json(),
        "created_at": space.created_at,
        "updated_at": space.updated_at,
        "expires_at": space.updated_at + timedelta(days=SPACE_DAYS),
    }


def _space(space_id: str, owner: str | None, row: dict[str, Any]) -> Space:
    return Space(
        id=space_id,
        owner=owner,
        lecture=row["lecture"],
        title=row["title"],
        plan=Plan.model_validate_json(row["plan"]),
        created_at=aware(row["created_at"]),
        updated_at=aware(row["updated_at"]),
    )


async def get(space_id: str, owner: str | None, moment: datetime | None = None) -> Space | None:
    """The space of this account (None for another account, or past its days). Opened: its days
    start again (at most once an hour)."""
    moment = moment or now()
    if not _db():
        found = _MEMORY.get(space_id)
        if found is None or (owner is not None and found[0] != owner):
            return None
        return _space(space_id, found[0], found[1])
    student = _student(owner)
    if student is None:
        return None
    from app.db import get_sessionmaker

    async with get_sessionmaker()() as db:
        row = await db.get(CourseSpace, space_id)
        if row is None or row.student_id != student or aware(row.expires_at) <= moment:
            return None
        space = _space(
            space_id,
            owner,
            {
                "lecture": row.lecture,
                "title": row.title,
                "plan": row.plan,
                "created_at": row.created_at,
                "updated_at": row.updated_at,
            },
        )
        if moment - aware(row.updated_at) >= TOUCH_EVERY:  # used: its days start again
            row.updated_at = moment
            row.expires_at = moment + timedelta(days=SPACE_DAYS)
            await _prolong_course(db, row.lecture, student, moment)
            await db.commit()
    return space


async def mine(owner: str | None, moment: datetime | None = None) -> list[Space]:
    """The spaces of this account, the most recently used first."""
    moment = moment or now()
    if not _db():
        out = [_space(k, o, r) for k, (o, r) in _MEMORY.items() if owner is None or o == owner]
        return sorted(out, key=lambda s: s.updated_at, reverse=True)
    student = _student(owner)
    if student is None:
        return []
    from app.db import get_sessionmaker

    async with get_sessionmaker()() as db:
        rows = await db.scalars(
            select(CourseSpace)
            .where(CourseSpace.student_id == student, CourseSpace.expires_at > moment)
            .order_by(CourseSpace.updated_at.desc())
        )
        return [
            _space(
                r.id,
                owner,
                {
                    "lecture": r.lecture,
                    "title": r.title,
                    "plan": r.plan,
                    "created_at": r.created_at,
                    "updated_at": r.updated_at,
                },
            )
            for r in rows
        ]


async def listed(db, student_id: str) -> list[CourseSpace]:
    return list(
        (
            await db.scalars(
                select(CourseSpace)
                .where(CourseSpace.student_id == student_id)
                .order_by(CourseSpace.created_at)
            )
        ).all()
    )


def exported(rows: list[CourseSpace]) -> list[dict]:
    """The export of the account: each course's plan and progress."""
    out = []
    for r in rows:
        plan = Plan.model_validate_json(r.plan)
        out.append(
            {
                "titre": r.title,
                "cree_le": aware(r.created_at).isoformat(),
                "utilise_le": aware(r.updated_at).isoformat(),
                "efface_le": aware(r.expires_at).isoformat(),
                "chapitres": [
                    {
                        "titre": c.titre,
                        "notions": [{"titre": n.titre, "etat": n.etat} for n in c.notions],
                    }
                    for c in plan.chapitres
                ],
            }
        )
    return out


async def purge(db, moment: datetime | None = None) -> int:
    """The spaces past their days, deleted; how many."""
    moment = moment or now()
    gone = (
        await db.execute(delete(CourseSpace).where(CourseSpace.expires_at <= moment))
    ).rowcount or 0
    await db.commit()
    if gone:
        log.info("course spaces: %d purged (unused for %d days)", gone, SPACE_DAYS)
    return gone


def forget_memory() -> None:
    _MEMORY.clear()


def chapters_of(raw: object, notions: list[str], title: str) -> list[tuple[str, list[str]]]:
    """The chapters named by the short call of E2 (`chapitres`), with the notions kept (each in
    one chapter only; one forgotten joins the chapter of the notion before it); one chapter
    named after the course when the call gave none."""
    if not notions:
        return []
    keys = {_key(n): n for n in notions}
    placed: dict[str, int] = {}
    chapters: list[tuple[str, list[str]]] = []
    for item in raw if isinstance(raw, list) else []:
        if not isinstance(item, dict) or len(chapters) >= CHAPTERS_MAX:
            continue
        name = clean(item.get("titre"), CHAPTER_CHARS)
        inside = item.get("notions")
        given = inside if isinstance(inside, list) else []
        names = [keys[_key(x)] for x in given if isinstance(x, str) and _key(x) in keys]
        names = [n for n in names if n not in placed]
        if not name or not names:
            continue
        for n in names:
            placed[n] = len(chapters)
        chapters.append((name, names))
    if not chapters:
        return [(title or "Le cours", list(notions))]
    for i, n in enumerate(notions):  # forgotten by the call: next to the notion before it
        if n in placed:
            continue
        at = next((placed[m] for m in reversed(notions[:i]) if m in placed), 0)
        chapters[at][1].append(n)
        placed[n] = at
    order = {n: i for i, n in enumerate(notions)}
    return [(name, sorted(names, key=order.__getitem__)) for name, names in chapters]


def _key(name: str) -> str:
    return re.sub(r"[^\w]+", " ", name.lower()).strip()
