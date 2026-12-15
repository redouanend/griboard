"""R43 (trial of 15/12, « chute libre 45 m »): the plan of an exercise in a logical order.

The plan asked « Temps de chute » (step 3) before « Méthode : quelle équation ? » (step 4) and
« Calcul du temps » (step 5): the result before the method and the calculation that lead to it.
A deterministic check of the plan (titles and declared genres, no call): in an exercise, a step
that asks or announces a result never comes before a step of method or of calculation of the
same quantity (its content words all in the result's title), nor a calculation before the
method of the same quantity. Refused once with the start's header (same way as
`rappels.level_missing`, Q11), then only signalled. A prediction (« À ton avis, … plus
long ? », genre `predire`) is a legit question before the calculation: never refused.
The first step (the situation) neither.

The other half of the rule (« a formula is written only at the step that establishes it, or
after ») is in the prompt (`FIL_ORDRE`): which formula a step establishes is not readable from
titles alone.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.scenario.titres import unprefixed

_rx = re.compile  # patterns only (no Python evaluation)

FIL_ORDRE = (
    "Ordre du plan d'un exercice : d'abord la situation, puis la méthode (quelle loi, quelle "
    "équation, quelle formule), puis le calcul, puis le résultat et sa vérification. Une étape "
    "qui demande ou annonce un résultat (« Temps de chute », « Vitesse à l'arrivée ») ne vient "
    "jamais avant les étapes de méthode et de calcul qui y mènent : sinon le plan est refusé. "
    "Une formule (y(t) = …, v = …) n'est écrite qu'à l'étape qui l'établit, ou après ; avant, on "
    "décrit la situation avec des mots. Les titres n'ont pas de numéro (« 1) », « a. ») : le "
    "code numérote le programme."
)

_METHOD = _rx(
    r"\bm[ée]thode\b|\bquel(?:le)?s? (?:[ée]quation|formule|loi|relation|m[ée]thode|outil|"
    r"th[ée]or[èe]me|principe)|on fait quoi|strat[ée]gie|\b[ée]tabli[rs]?\b|mise en [ée]quation|"
    r"bilan des forces|principe fondamental|\bpfd\b|mod[ée]lis|"
    # R46 (review V5, point 10): « Aire du triangle : la formule » asks the method, not the result
    r"\bla formule\b|\bla loi\b|\bl['’ ][ée]quation\b|\bla relation\b|\ble th[ée]or[èe]me\b"
)
_CALC = _rx(
    r"\bcalcul|\bcalculer\b|\br[ée]solution\b|\br[ée]soudre\b|application num[ée]rique|"
    r"\bon r[ée]sout\b"
)
_PREDICT = _rx(r"[àa] ton avis|pr[ée]di|devine|intuition|estime|selon toi|parie")
# a step that gives a result: said by its title (an explanation step), or any question
_RESULT = _rx(r"r[ée]sultat|valeur de|r[ée]ponse|combien|on trouve|=")
_WHY = _rx(r"^\W*(?:pourquoi|comment|d'o[ùu] vient|qu'est-ce)")

# words that say what kind of step it is, never which quantity
_GENERIC = {
    "calcul",
    "calculer",
    "calculons",
    "methode",
    "etape",
    "question",
    "quelle",
    "quel",
    "quels",
    "quelles",
    "equation",
    "equations",
    "formule",
    "formules",
    "relation",
    "resultat",
    "valeur",
    "conclusion",
    "verification",
    "verifier",
    "reponse",
    "partie",
    "exercice",
    "application",
    "numerique",
    "resolution",
    "resoudre",
    "trouver",
    "determiner",
    "expression",
    "avis",
    "fait",
    "quoi",
    "pourquoi",
    "comment",
    "donc",
    "alors",
    "avec",
    "dans",
    "pour",
    "entre",
    "sans",
    "sous",
    "vers",
    "depuis",
    "cette",
    "notre",
    "votre",
    "leur",
    "leurs",
    "etablir",
    "etablit",
    "bilan",
    "principe",
    "fondamental",
    "dynamique",
    "strategie",
    "retenir",
    "situation",
    "enonce",
    "schema",
    "rappel",
    "loi",
    "lois",
    "deux",
    "trois",
}


def _fold(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _words(title: str) -> set[str]:
    """The content words of a title (folded, plural dropped), generic words aside."""
    out = set()
    for w in re.findall(r"[a-z]{4,}", _fold(title)):
        w = w[:-1] if len(w) > 4 and w[-1] in "sx" else w
        if w not in _GENERIC:
            out.add(w)
    return out


def role(item: Any) -> str:
    """`methode`, `calcul`, `prediction`, `resultat` or `autre` for a plan item."""
    title = _fold(unprefixed(str(getattr(item, "title", ""))))
    genre = getattr(item, "genre", None)
    if genre == "predire" or _PREDICT.search(title) and not _METHOD.search(title):
        return "prediction"
    if genre == "methode" or _METHOD.search(title):
        return "methode"
    if genre == "calcul" or _CALC.search(title):
        return "calcul"
    if _RESULT.search(title) or getattr(item, "kind", "") == "question" and not _WHY.search(title):
        return "resultat"
    return "autre"


def disorders(plan: list[Any]) -> list[tuple[int, int]]:
    """The pairs (i, j), i < j, of an exercise plan out of order: step i asks or announces a
    result (or calculates) the later step j (method or calculation) leads to."""
    roles = [role(p) for p in plan]
    words = [_words(str(getattr(p, "title", ""))) for p in plan]
    out: list[tuple[int, int]] = []
    for i in range(1, len(plan)):  # the first step (the situation) is never out of order
        if roles[i] not in ("resultat", "calcul"):
            continue
        for j in range(i + 1, len(plan)):
            leads = roles[j] == "methode" or roles[j] == "calcul" and roles[i] == "resultat"
            # the same quantity: the result's title names all the words of the later one (« Temps
            # de chute » / « Calcul du temps »; never « La sécante » / « Pente de la sécante »)
            same = bool(words[j]) and words[j] <= words[i]
            if leads and same:
                out.append((i, j))
                break
    return out


def order_error(header: Any, mode: str) -> str:
    """The message of a plan out of order (an exercise only), or ""."""
    if mode != "exercise":
        return ""
    plan = list(getattr(header, "plan", []) or [])
    found = disorders(plan)
    if not found:
        return ""
    lines = []
    for i, j in found[:4]:
        a, b = plan[i], plan[j]
        what = "asks or announces its result" if role(a) == "resultat" else "calculates"
        lines.append(
            f"« {a.title} » (`{a.id}`, step {i + 1}) {what} before « {b.title} » (`{b.id}`, "
            f"step {j + 1}) that leads to it"
        )
    return (
        "plan_order: "
        + "; ".join(lines)
        + ". Reorder the plan: situation, method, calculation, then the result (same steps, "
        "same `id`, the first one in its place); a formula is written only at the step that "
        "establishes it, or after."
    )
