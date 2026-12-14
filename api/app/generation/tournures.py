"""Q10 (re-reading of the Haiku cone after M2, 14/12): varied turns of phrase over the whole
lesson, credible typical errors.

- `openings`: the opening of each sentence said (its first `OPENING_WORDS` words, normalised:
  lower case, no accent, a formula read as one word), over the beats and the solutions of the
  steps; sentences shorter than `MIN_WORDS` words are not counted (« C'est ça. »).
- `problems`: the step refused (once: the faulty beats or the solution only) when one of its
  sentences takes an opening already said `MAX_SAME` times in the lesson, with the list of the
  openings already taken; `note`: that list told to the model with each step.
- `pick`: the sentences the code says itself (validation of a right answer, the right answer
  after a wrong one) rotate between variants: the least said in the lesson, never the same twice
  in a row (deterministic: the same step prepared twice says the same).
- `FIL_TOURNURES`: the rules told once with the start (varied turns, credible typical errors,
  several ways to bring an error).

Choice (session Q10): the credibility of an error is told by the prompt only, never checked by
the code (no reliable check without false refusals).
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from typing import Any

from app.scenario.report import Problem

OPENING_WORDS = 3
MIN_WORDS = 4
MAX_SAME = 2  # said more than twice in the lesson: refused
NOTE_OPENINGS = 10  # openings told with each step (the most said first)

_SENTENCE = r"(?<=[.!?…])\s+"
_TEX = r"\$[^$]*\$"
_WORD = r"[^\W_]+(?:'[^\W_]+)?"


def _dump(obj: Any) -> dict:
    if isinstance(obj, dict):
        return obj
    dump = getattr(obj, "model_dump", None)
    return dump(mode="json", exclude_none=True) if dump else {}


def _plain(word: str) -> str:
    out = unicodedata.normalize("NFD", word)
    return "".join(c for c in out if not unicodedata.combining(c))


def opening(sentence: str) -> tuple[str, str] | None:
    """(key, shown) of a sentence: its first words normalised and as written (lower case);
    None for a short sentence."""
    text = re.sub(_TEX, " x ", sentence.replace("’", "'")).lower()
    words = re.findall(_WORD, text)
    if len(words) < MIN_WORDS:
        return None
    first = words[:OPENING_WORDS]
    return " ".join(_plain(w) for w in first), " ".join(first)


def sentences(text: str) -> list[str]:
    return [s for s in re.split(_SENTENCE, text or "") if s.strip()]


def said_parts(step: Any) -> list[tuple[str, str]]:
    """(where, text) of what a step says: `beats[i]`, then `solution[i]` of its question."""
    raw = _dump(step)
    out = [
        (f"beats[{i}]", str(b.get("say") or ""))
        for i, b in enumerate(raw.get("beats") or [])
        if isinstance(b, dict)
    ]
    question = raw.get("question")
    if isinstance(question, dict):
        out += [
            (f"solution[{i}]", str(b.get("say") or ""))
            for i, b in enumerate(question.get("solution") or [])
            if isinstance(b, dict)
        ]
    return out


def said_texts(steps: list[Any]) -> list[str]:
    """Every sentence said by the steps, in their order (the beats of the code included)."""
    return [s for step in steps for _, text in said_parts(step) for s in sentences(text)]


def openings(steps: list[Any]) -> tuple[Counter[str], dict[str, str], dict[str, int]]:
    """Count of each opening over `steps`, its shown form (first seen) and its last rank."""
    count: Counter[str] = Counter()
    shown: dict[str, str] = {}
    last: dict[str, int] = {}
    for rank, sentence in enumerate(said_texts(steps)):
        found = opening(sentence)
        if found is None:
            continue
        key, form = found
        count[key] += 1
        shown.setdefault(key, form)
        last[key] = rank
    return count, shown, last


def _taken(count: Counter[str], shown: dict[str, str], last: dict[str, int]) -> list[str]:
    keys = sorted(count, key=lambda k: (-count[k], -last.get(k, 0)))
    return [f"« {shown[k]} » ×{count[k]}" for k in keys[:NOTE_OPENINGS]]


def problems(previous: list[Any], step: Any, played: int = 0) -> list[Problem]:
    """The parts of `step` (beats from `played` on, solution) whose sentence takes an opening
    already said `MAX_SAME` times in the lesson (previous steps, then this step in order)."""
    count, shown, last = openings(previous)
    rank = len(said_texts(previous))
    sid = str(_dump(step).get("id") or "")
    found: dict[str, list[str]] = {}
    for where, text in said_parts(step):
        index = int(where.split("[")[1].rstrip("]"))
        for sentence in sentences(text):
            got = opening(sentence)
            rank += 1
            if got is None:
                continue
            key, form = got
            count[key] += 1
            shown.setdefault(key, form)
            last[key] = rank
            if count[key] <= MAX_SAME:
                continue
            if where.startswith("beats") and index < played:
                continue  # F1: already played, never asked again
            found.setdefault(where, [])
            if form not in found[where]:
                found[where].append(form)
    if not found:
        return []
    taken = "; ".join(_taken(count, shown, last))  # this step's sentences counted too
    out = []
    for where, forms in found.items():
        said = ", ".join(f"« {f} »" for f in forms)
        out.append(
            Problem(
                "tournure",
                sid,
                where,
                (),
                f"tournure: {where} opens a sentence with {said}, already said {MAX_SAME} times "
                f"in the lesson (more is refused). Openings already taken: {taken}. Say the same "
                "content with another structure (not a synonym of the same mold): a question, a "
                "fact, the goal left, a look back at the figure, a short « Piège : … ».",
            )
        )
    return out


def warning(previous: list[Any], step: Any, played: int = 0) -> str:
    found = problems(previous, step, played)
    if not found:
        return ""
    return f"tournures: step `{found[0].step}` repeats an opening in {[p.beat for p in found]}"


def exhausted(steps: list[Any]) -> list[str]:
    """Q11: the openings already said MAX_SAME times (one more is refused), most recent first."""
    count, shown, last = openings(steps)
    keys = sorted((k for k in count if count[k] >= MAX_SAME), key=lambda k: -last.get(k, 0))
    return [shown[k] for k in keys]


EXHAUSTED = (
    "Ouvertures **épuisées** (déjà {n} fois : interdites désormais, solution comprise) : {forms}. "
)


def note(steps: list[Any]) -> str:
    """The openings already said in the lesson, told with each step ('' at the start). Q11:
    the exhausted ones first, by name (« interdites »), before the model writes anything."""
    count, shown, last = openings(steps)
    if not count:
        return ""
    worn = [k for k in count if count[k] >= MAX_SAME]
    out = ""
    if worn:  # Q11: named first, before the model writes its beats and its solution
        forms = ", ".join(f"« {f} »" for f in exhausted(steps))
        out = EXHAUSTED.format(n=MAX_SAME, forms=forms)
        count = Counter({k: n for k, n in count.items() if k not in worn})
    taken = _taken(count, shown, last)
    if taken:
        out += (
            "Ouvertures de phrase déjà employées (les plus dites d'abord) : "
            + " ; ".join(taken)
            + ". "
        )
    return out + (
        f"Change d'ouverture : au-delà de {MAX_SAME} fois dans la leçon, c'est refusé ; "
        "transitions et erreurs amenées chaque fois autrement."
    )


# --- the sentences of the code, rotating -------------------------------------------------------

# Q5 (point 5): right first time, a short validation; index 0: the sentence before Q10
FIRST = (
    "Du premier coup, c'est ça.",
    "Exactement, bien vu.",
    "Oui, c'est juste du premier coup.",
    "Parfait, c'est la bonne réponse.",
)
HELPED = (
    "C'est bien ça.",
    "Voilà, tu y es.",
    "Oui, c'est juste.",
    "Tu l'as, bravo.",
)
FIRST_RESULT = (
    "Du premier coup ! J'écris le résultat.",
    "Exact, bien vu ! Je note le résultat.",
    "Parfait, c'est juste. Le résultat va au tableau.",
    "Oui, du premier essai ! J'écris ce résultat.",
)
FIRST_CHOICE = (
    "Du premier coup ! J'écris la réponse.",
    "Exact, bien vu ! Je note la réponse.",
    "Parfait, c'est juste. La réponse va au tableau.",
    "Oui, du premier essai ! J'écris cette réponse.",
)
RESULT = (
    "C'est bien ça : j'écris le résultat.",
    "Voilà, tu y es : je note le résultat.",
    "Oui, c'est juste ; le résultat va au tableau.",
    "Tu l'as : j'écris ce résultat.",
)
CHOICE = (
    "C'est bien ça : j'écris la réponse.",
    "Voilà, tu y es : je note la réponse.",
    "Oui, c'est juste ; la réponse va au tableau.",
    "Tu l'as : j'écris cette réponse.",
)
# R9: the right answer after a wrong one (`{said}`: the answer said), or without it
CORRECTION = (
    "La bonne réponse, c'était {said}.",
    "Il fallait trouver {said}.",
    "La réponse attendue : {said}.",
)
CORRECTION_BARE = (
    "Voici la bonne réponse.",
    "Je te montre la bonne réponse.",
    "Regarde la bonne réponse.",
)
GROUPS = (FIRST, HELPED, FIRST_RESULT, FIRST_CHOICE, RESULT, CHOICE, CORRECTION, CORRECTION_BARE)


def _head(variant: str) -> str:
    """What a variant starts with (before `{said}`)."""
    return variant.split("{", 1)[0]


def said_in(steps: list[Any]) -> list[str]:
    """The `say` of every beat of `steps`, in order (where the code puts its sentences)."""
    return [
        str(b.get("say") or "")
        for step in steps
        for b in _dump(step).get("beats") or []
        if isinstance(b, dict)
    ]


def pick(variants: tuple[str, ...], earlier: list[str]) -> str:
    """The variant said the least in `earlier` (the beats said so far), never the last one said
    of this group (when there are several); the first one on ties. Deterministic."""
    uses = [0] * len(variants)
    last: int | None = None
    for say in earlier:
        for i, v in enumerate(variants):
            if say.startswith(_head(v)) if "{" in v else say == v:
                uses[i] += 1
                last = i
                break
    order = sorted(range(len(variants)), key=lambda i: (uses[i], i))
    choice = next((i for i in order if i != last), order[0])
    return variants[choice]


def by_code(say: str) -> bool:
    """A sentence the code says before a step (a validation, the right answer)."""
    for group in GROUPS:
        for v in group:
            if say == v or ("{" in v and say.startswith(_head(v))):
                return True
    return False


# --- the rules told once with the start --------------------------------------------------------

FIL_TOURNURES = (
    "**Tournures variées** (toute la leçon) : deux phrases d'une étape ne commencent jamais "
    "pareil, et une même ouverture (les 3 premiers mots) ne revient pas plus de "
    f"{MAX_SAME} fois dans la leçon (au-delà, refusé). Varie les **transitions** : une "
    "question (« Et si le rayon change aussi ? »), un constat (« Le volume ne dépend plus que "
    "de h. »), ce qui reste à faire (« Reste à dériver. »), un retour à l'image (« Regarde le "
    "cône : … ») ; jamais toujours « Maintenant qu'on a X, voyons Y ».\n"
    "**Erreurs typiques crédibles** : une erreur écrite et barrée est une erreur que font "
    "vraiment les élèves de ce niveau à ce pas-là : signe, facteur oublié, mauvaise formule, "
    "confusion de grandeur ou d'unité, condition oubliée ; jamais un calcul inventé que "
    "personne ne ferait (« dh/dt = 1/h² »). Exemples : maths : oublier le 3 en dérivant h³, "
    "(a + b)² = a² + b², oublier la dérivée de l'intérieur ; physique : prendre le débit "
    "dV/dt pour la vitesse du niveau dh/dt, oublier de passer les km/h en m/s, garder le rayon "
    "du haut du cône pour celui de l'eau ; chimie : oublier les coefficients de l'équation, "
    "confondre masse et quantité de matière, oublier la dilution ; SVT : confondre mitose et "
    "méiose, croire que la plante tire sa masse du sol, inverser veines et artères ; "
    "informatique : `range(n)` qui s'arrête à n − 1 oublié, WHERE au lieu de HAVING sur un "
    "agrégat, deux boucles imbriquées comptées n ; supérieur : ω pris pour f (le 2π oublié), "
    "variance d'une somme sans la covariance, gain en dB lu comme un rapport. Elle est "
    "réfutée par une raison vraie (unité, ordre de grandeur, contre-exemple).\n"
    "**Amener l'erreur autrement** : pas toujours « On pourrait penser… Mais… » : « Piège "
    "classique : … », « Beaucoup écrivent … », « Si on oublie …, on trouve … : trois fois trop "
    "grand », la ligne fausse écrite puis « Qu'est-ce qui cloche ? », un contre-exemple, "
    "l'unité qui ne colle pas."
)
