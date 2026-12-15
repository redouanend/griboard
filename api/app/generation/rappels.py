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
from typing import Any

from app.generation.niveau import with_stated_level
from app.scenario.niveaux import LEVELS, SUP_LEVEL, level_of
from app.scenario.niveaux import plain as _plain

__all__ = ["LEVELS", "level_of"]  # R45: defined with the schema (app.scenario.niveaux)

LABELS = {
    "college": "collège",
    "lycee": "lycée",
    "prepa_bts_but": "prépa, BTS ou BUT",
    "licence": "licence",
    "master": "master",
}
DEFAULT_LEVEL = "lycee"  # no level given, stated nor guessed (logged)
BELOW_SUP = ("college", "lycee")  # R47: a model's level the statement's vocabulary overrides
# Q11: a header with no level is asked again once (the tests that script a model answering
# without `niveau` turn it off: tests/conftest.py)
ASK_LEVEL = True

_rx = re.compile  # patterns only


# --- 1. the level ------------------------------------------------------------------------------

# the words of a statement that name a level of higher education (never a short code: « L1 »,
# « M2 » are often a coil or a point)
_FIELD = (
    r"(?:maths?|mathematiques|info|informatique|bio|biologie|chimie|physique|eco|economie|droit"
    r"|gestion|psycho|staps|meca|mecanique|eea|sciences?|svt)"
)
_STATED = (
    # R45: « L2 maths », « (M1 info) »: a code followed by its field is a year, not a coil
    ("master", _rx(rf"\b(?:(?:en|de) master|m[12] {_FIELD})\b")),
    (
        "licence",
        _rx(
            rf"\b(?:licence|universite|(?:en|a la) fac|l[123] {_FIELD}"
            r"|ecole d'inge(?:nieurs?)?)\b"
        ),
    ),
    (
        "prepa_bts_but",
        _rx(r"\b(?:prepa|cpge|bts|iut|(?:en|de) but|but (?:info|gea|tc|mmi|geii))\b"),
    ),
)
# R45 (bench of 14/12: « lycée » for the damped oscillator and the RAG): the vocabulary of
# higher education, for a statement that names no level: what the French curricula never
# teach before the baccalauréat (a word also met at the lycée is left out: matrix, integral,
# Bernoulli, potentiel d'action, tri fusion…)
_SUP_WORDS = _rx(
    r"\b(?:"
    + "|".join(
        (
            # maths
            r"integrales? (?:generalisees?|impropres?|doubles?|triples?|curvilignes?)",
            r"integrales? de (?:riemann|lebesgue)",
            r"series? (?:entieres?|numeriques?|de fourier|de taylor)",
            r"developpements? limites?",
            r"convergence (?:uniforme|absolue|normale|simple)",
            r"algebre lineaire",
            r"(?:sous-)?espaces? vectoriels?",
            r"applications? lineaires?",
            r"endomorphismes?",
            r"valeurs? propres?",
            r"vecteurs? propres?",
            r"polynomes? caracteristiques?",
            r"diagonalis\w+",
            r"derivees? partielles?",
            r"jacobien\w*",
            r"hessien\w*",
            r"transformees? (?:de fourier|de laplace|en z)",
            r"equations? differentielles? (?:lineaires? )?(?:du|d'ordre) (?:second|deuxieme|2)",
            r"espaces? (?:metriques?|euclidiens?|prehilbertiens?|de hilbert|de banach)",
            r"topologi\w+",
            r"maximum de vraisemblance",
            r"estimateurs?",
            r"tests? d'hypotheses?",
            r"loi de poisson",
            # physics, engineering, chemistry
            r"oscillateurs? (?:harmoniques? )?(?:amortis?|forces?)",
            r"regimes? (?:pseudo-?periodiques?|aperiodiques?|critiques?)",
            r"pseudo-?periode",
            r"facteur de qualite",
            r"fonctions? de transfert",
            r"diagrammes? de bode",
            r"impedances? complexes?",
            r"equations? de maxwell",
            r"theoreme (?:de gauss|d'ampere|de stokes|des residus)",
            r"schrodinger",
            r"hamiltonien\w*",
            r"lagrangien\w*",
            r"moments? d'inertie",
            r"torseurs?",
            r"entropie",
            r"enthalpie",
            r"asservissements?",
            r"mecanique (?:quantique|des fluides|analytique)",
            r"navier-?stokes",
            r"orbitales? (?:atomiques?|moleculaires?)",
            r"(?:equation|loi|formule) de nernst",
            # computer science, AI, economics
            r"rag",
            r"retrieval",
            r"embeddings?",
            r"llm",
            r"transformeurs?",
            r"mecanisme d'attention",
            r"reseaux? de neurones",
            r"retropropagation",
            r"descente de gradient",
            r"apprentissage (?:automatique|profond|supervise|par renforcement)",
            r"machine learning",
            r"deep learning",
            r"data science",
            r"bases? vectorielles?",
            r"fine-?tuning",
            r"regression logistique",
            r"automates? finis?",
            r"np-?compl\w+",
            r"finance quantitative",
            r"black-?scholes",
            r"(?:micro|macro)economie",
        )
    )
    + r")\b"
)


def guessed_level(statement: str) -> str | None:
    """A level of higher education the statement shows: named in words (« en licence »,
    « BTS », « L2 maths »), else (R45) by its vocabulary (`_SUP_WORDS`: `prepa_bts_but`)."""
    plain = _plain(statement)
    found = {level for level, rx in _STATED if rx.search(plain)}
    if len(found) == 1:
        return found.pop()
    if not found and _SUP_WORDS.search(plain):
        return SUP_LEVEL
    return None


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
    guess = guessed_level(statement)
    theirs = getattr(header, "niveau", None)
    if theirs in BELOW_SUP and guess is not None:
        # R47 (decision of Redouane, 15/12): the model says « lycée » or « collège » but the
        # statement uses the vocabulary of higher education: the vocabulary wins
        line = f"niveau {theirs} → {guess} (mots de l'énoncé, contre le modèle)"
        return header.model_copy(update={"niveau": guess}), "devine", line
    if theirs:
        return header, "modele", ""
    if guess is not None:
        line = f"niveau non donné par le modèle → {guess} (mots de l'énoncé)"
        return header.model_copy(update={"niveau": guess}), "devine", line
    line = f"niveau non donné par le modèle → {DEFAULT_LEVEL} (par défaut)"
    return header.model_copy(update={"niveau": DEFAULT_LEVEL}), "defaut", line


LEVEL_MISSING = (
    "level_missing: header.niveau is missing and neither the student nor the statement gives "
    "it: write `niveau` (`college`, `lycee`, `prepa_bts_but`, `licence` or `master`), the level "
    "the statement shows (its tools, its vocabulary: a derivative of a composite or a matrix is "
    "not `college`; an integral, an ODE, an embedding is at least `prepa_bts_but`; higher "
    "education with nothing more said: `licence`, never `lycee`)"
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
    "que tu déduis de l'énoncé (un outil du supérieur, comme une intégrale généralisée, "
    "l'algèbre linéaire, un oscillateur amorti ou un RAG : jamais `lycee` ; le supérieur sans "
    "plus de précision : `licence`) ; toute la leçon est écrite à ce niveau.\n"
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
