"""Q9 (DECISIONS 14/12 3 h 45 and 3 h 50): the level always given, short reminders of the tools
at the student's level, the intuition before the conclusion, « À retenir » at the end of an
exercise.

Bench Haiku after M2: « niveau trouvé : – (non donné) » in 5 lessons out of 5. Cause: the
header's `niveau` is optional; the rule that asks for it is in the system prompt only (« si
`niveau` vaut `à déduire`, déduis-le… »), far behind, and the two hand-made examples of the
prompt have no `niveau` in their header: Haiku copies their shape. The start au fil
(`FIL_START`) never named it. Now:

- `FIL_RAPPELS`, told once with the start (the conversation keeps it): `niveau` always in the
  header, the reminders (one sentence said, one line written, at the student's level, when
  the tool is used; the model chooses, examples given, nothing obvious), the intuition and
  « À retenir » of an exercise;
- `leveled`: the header always carries a level: the student's when known (the request's
  level, « L3 », « Terminale »…), else the class the statement states (Q6), else the model's,
  else one guessed from the statement's words (« licence », « BTS »…), else `lycee` (logged);
- `planned_level`: a notion's plan by ROLE_PLAN_NOTION (Q7) gives its level when the start's
  was only guessed by the code;
- `step_note`: one short line with each step (the level, the reminders), and at the last step
  of an exercise the intuition and « À retenir »;
- `retenir_error`: the last step of an exercise that writes no « À retenir » is refused once
  (first answer), then signalled: never a failed lesson.

Patterns only; never Python's evaluation.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.generation.niveau import with_stated_level

LEVELS = ("college", "lycee", "prepa_bts_but", "licence", "master")
LABELS = {
    "college": "collège",
    "lycee": "lycée",
    "prepa_bts_but": "prépa, BTS ou BUT",
    "licence": "licence",
    "master": "master",
}
DEFAULT_LEVEL = "lycee"  # no level given, stated nor guessed (logged)
# Q11: a header with no level is asked again once (the tests that script a model answering
# without `niveau` turn it off: tests/conftest.py)
ASK_LEVEL = True

_rx = re.compile  # patterns only


def _plain(text: str) -> str:
    t = unicodedata.normalize("NFD", str(text).casefold().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


# --- 1. the level ------------------------------------------------------------------------------

# the words of a student's level (the request's `level`, free text): short codes allowed
_GIVEN = (
    ("master", _rx(r"\b(?:master|m[12]|bac\s*\+\s*[45]|ingenieur|doctorat)\b")),
    ("licence", _rx(r"\b(?:licence|l[123]|fac|universite|bac\s*\+\s*3)\b")),
    (
        "prepa_bts_but",
        _rx(r"\b(?:prepa|cpge|mpsi|pcsi|mp|pc|psi|bts|but|iut|dut|sup|spe|bac\s*\+\s*[12])\b"),
    ),
    ("lycee", _rx(r"\b(?:lycee|seconde|2nde|premiere|1re|1ere|terminale|tle|bac(?!\s*\+))\b")),
    (
        "college",
        _rx(r"\b(?:college|[3-6]e|[3-6]eme|sixieme|cinquieme|quatrieme|troisieme|brevet)\b"),
    ),
)
# the words of a statement that name a level of higher education (never a short code: « L1 »,
# « M2 » are often a coil or a point)
_STATED = (
    ("master", _rx(r"\b(?:en|de) master\b")),
    ("licence", _rx(r"\b(?:licence|universite|(?:en|a la) fac)\b")),
    ("prepa_bts_but", _rx(r"\b(?:prepa|cpge|bts|iut|(?:en|de) but)\b")),
)


def level_of(text: str) -> str | None:
    """The level a student's level names (« L3 », « Terminale », « lycée », `licence`…), None
    for a text that names none (or two)."""
    plain = _plain(text).strip()
    if plain in LEVELS:
        return plain
    found = {level for level, rx in _GIVEN if rx.search(plain)}
    return found.pop() if len(found) == 1 else None


def guessed_level(statement: str) -> str | None:
    """A level of higher education the statement names in words (« en licence », « BTS »)."""
    plain = _plain(statement)
    found = {level for level, rx in _STATED if rx.search(plain)}
    return found.pop() if len(found) == 1 else None


def leveled(header: Any, request: Any) -> tuple[Any, str, str]:
    """The header with a level, always: (header, source, line for the journal or '').
    Source: `eleve` (the request's level), `enonce` (the class stated, Q6), `modele`, `devine`
    (the statement's words), `defaut`."""
    given = level_of(getattr(request, "level", "") or "")
    current = getattr(header, "niveau", None)
    if given is not None:
        if given == current:
            return header, "eleve", ""
        line = f"niveau {current or '–'} → {given} (niveau de l'élève)"
        return header.model_copy(update={"niveau": given}), "eleve", line
    statement = getattr(request, "statement", "") or ""
    header, line = with_stated_level(header, statement)
    if line:
        return header, "enonce", line
    if getattr(header, "niveau", None):
        return header, "modele", ""
    guess = guessed_level(statement)
    if guess is not None:
        line = f"niveau non donné par le modèle → {guess} (mots de l'énoncé)"
        return header.model_copy(update={"niveau": guess}), "devine", line
    line = f"niveau non donné par le modèle → {DEFAULT_LEVEL} (par défaut)"
    return header.model_copy(update={"niveau": DEFAULT_LEVEL}), "defaut", line


LEVEL_MISSING = (
    "level_missing: header.niveau is missing and neither the student nor the statement gives "
    "it: write `niveau` (`college`, `lycee`, `prepa_bts_but`, `licence` or `master`), the level "
    "the statement shows (its tools, its vocabulary: a derivative of a composite or a matrix is "
    "not `college`; an integral, an ODE, an embedding is at least `prepa_bts_but`)"
)


def level_missing(header: Any, request: Any) -> str:
    """Q11 (decision of Redouane, 14/12: the model gives the level): the error of a header
    with no `niveau` when neither the student's level, nor the class stated, nor the words of
    the statement give one ('' otherwise). Asked once with the header alone (like M3's
    `domain_errors`); after that `leveled` falls back on `lycee`, logged."""
    if not ASK_LEVEL or getattr(header, "niveau", None):
        return ""
    if level_of(getattr(request, "level", "") or "") is not None:
        return ""
    statement = getattr(request, "statement", "") or ""
    if with_stated_level(header, statement)[1] or guessed_level(statement) is not None:
        return ""
    return LEVEL_MISSING


def planned_level(header: Any, planned: Any, source: str) -> Any:
    """Q7's plan of a notion: its level when the start's was only guessed by the code."""
    theirs = getattr(planned, "niveau", None)
    if source in ("devine", "defaut") and theirs and theirs != getattr(header, "niveau", None):
        return header.model_copy(update={"niveau": theirs})
    return header


# --- 2. the prompt -----------------------------------------------------------------------------

RETENIR_MARK = "dernière étape de l'exercice"
FIL_RAPPELS = (
    '**Niveau** : l\'en-tête porte **toujours** `"niveau"` (`college`, `lycee`, '
    "`prepa_bts_but`, `licence` ou `master`) : celui du message s'il est donné, sinon celui "
    "que tu déduis de l'énoncé ; toute la leçon est écrite à ce niveau.\n"
    "**Rappels courts** : avant d'utiliser un outil qui risque de ne pas être acquis à ce "
    "niveau, rappelle-le **au moment où il sert**, en **une phrase dite** et **une ligne "
    "écrite** (« Rappel : $V = \\frac{1}{3}\\pi r^2 h$ »), avec les mots du niveau. Exemples : "
    "au lycée, le volume du cône, la dérivée de $h^3$ (c'est $3h^2$), la dérivée d'une "
    "composée ($h(t)^3$ donne $3h^2 \\cdot h'$) ; au collège, l'aire d'un disque, un produit "
    "en croix ; dans le supérieur, une formule de cours moins courante (Bayes, une "
    "primitive par parties). Tu choisis d'après le niveau, sans liste : **rien pour ce qui est "
    "évident** à ce niveau (la dérivée de $x^2$ en terminale, $a^2 - b^2$ en licence).\n"
    "**Exercice, intuition** : avant la conclusion, une phrase dit **pourquoi** le résultat a "
    "ce sens (cône : l'eau monte de moins en moins vite parce que la surface s'élargit en "
    "haut : le même débit s'étale sur plus de surface).\n"
    "**Exercice, « À retenir »** : la dernière étape écrit un texte « **À retenir** : … » de 1 "
    "à 3 lignes (ici, plutôt que 3 à 5 étapes) qui donne la **méthode générale**, réutilisable "
    "sur un autre énoncé (vitesses liées : relier les grandeurs, dériver par rapport au temps, "
    "remplacer à l'instant voulu) ; jamais les résultats de l'exercice. Sans lui, la dernière "
    "étape est refusée."
)
FIL_RAPPEL_STEP = (
    "Niveau {level} : un outil pas forcément acquis à ce niveau est rappelé quand il sert (une "
    "phrase dite, une ligne écrite) ; rien d'évident."
)
FIL_RETENIR_STEP = (
    "C'est la " + RETENIR_MARK + " : avant de conclure, une phrase d'intuition (**pourquoi** "
    "le résultat a ce sens) ; puis écris « **À retenir** : … », 1 à 3 lignes, la méthode "
    "générale réutilisable sur un autre énoncé (pas les résultats)."
)


def start_note(request: Any) -> str:
    """The block told once with the start (never for a mock exam: questions only)."""
    if getattr(request, "exam", "") == "blanc":
        return ""
    return FIL_RAPPELS


def _mini(step_id: str) -> bool:
    return re.fullmatch(r"q\d+t?", str(step_id)) is not None


def last_step(header: Any) -> str | None:
    """The id of the last step of the plan (mini-steps aside)."""
    mains = [p.id for p in getattr(header, "plan", None) or [] if not _mini(p.id)]
    return mains[-1] if mains else None


def _concerned(header: Any, session: Any) -> bool:
    return header is not None and not getattr(session, "mock", False)


def step_note(session: Any, expect: str) -> str:
    """The lines told with a step: the level and the reminders; at the last step of an
    exercise, the intuition and « À retenir ». '' for a mini-step or a mock exam."""
    header = getattr(session, "header", None)
    if not _concerned(header, session) or _mini(expect):
        return ""
    level = LABELS.get(getattr(header, "niveau", None) or "", LABELS[DEFAULT_LEVEL])
    lines = [FIL_RAPPEL_STEP.format(level=level)]
    if retenir_due(header, expect):
        lines.append(FIL_RETENIR_STEP)
    return "\n".join(lines)


# --- 3. « À retenir » at the end of an exercise -------------------------------------------------

_RETENIR = _rx(r"\ba retenir\b")


def _dump(step: Any) -> dict:
    if isinstance(step, dict):
        return step
    return step.model_dump(mode="json", by_alias=True, exclude_none=True)


def retenir_due(header: Any, step_id: str) -> bool:
    """The last step of an exercise's plan (a notebook board or not)."""
    return getattr(header, "mode", "") == "exercise" and step_id == last_step(header)


def _written(node: Any, key: str = "") -> list[str]:
    """The texts written by a step (titles, texts, items), its voice (`say`) aside."""
    if isinstance(node, str):
        return [] if key == "say" else [node]
    if isinstance(node, dict):
        return [t for k, v in node.items() for t in _written(v, k)]
    if isinstance(node, list):
        return [t for v in node for t in _written(v, key)]
    return []


def writes_retenir(step: Any) -> bool:
    """The step writes « À retenir » (a section title, a text, a note), said aside."""
    data = _dump(step)
    return any(_RETENIR.search(_plain(t)) for t in _written(data.get("beats") or []))


def retenir_error(header: Any, step: Any) -> str:
    """The error of the last step of an exercise that writes no « À retenir », '' if none."""
    sid = str(_dump(step).get("id"))
    if not retenir_due(header, sid) or writes_retenir(step):
        return ""
    return (
        f"retenir_missing: step `{sid}` ends the exercise: before concluding, one sentence says "
        "why the result makes sense (the intuition); then write a text « À retenir : … » of 1 "
        "to 3 lines giving the general method, reusable on another statement (not the results)"
    )
