"""R16 (feedback 88): a request follows the exchange that just took place.

The student asks something, the tutor explains it orally, then the student says « ouvre au
tableau », « écris-le », « fais un schéma »: it is about **what was just explained**, not the
step being played. This module keeps, for a lesson, the last answer of the tutor to an
intervention (its student's words, its words, its object in one sentence, its form) and the
clarifying question pending, and counts the student's turns, so that the decision is given
the last exchange first (`presented.LastExchange`) and the code can check what refers to it
(`coherence.referent`).

A « tour » is a turn of the student (an intervention decided, an answer judged) or a step of
the plan begun since (mini-steps aside). The last answer is the referent of a request without
an object when it is at most `RECENT` tours old; else the request is about the step.

The book is a plain dict (kept in `FilSession.referent`, or by the bench of interventions):
{"turns": int, "last": {...} | None, "clarify": str, "tour": int | None}.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from app.generation.coherence import flat, keywords
from app.generation.presented import LastExchange

if TYPE_CHECKING:  # pragma: no cover
    from app.generation.judge import Decision

RECENT = 2  # tours: the last answer is still the referent of a request without an object

_rx = re.compile

# a demand on the form, without its own object (normalised text, see `coherence.flat`)
_DEMAND = _rx(
    r"\b(?:ouvre|ouvrir|ouvres)\b[^.?!]*\btableau\b"
    r"|\b(?:ecris|ecrire|ecrit|note|noter|marque|dessine|dessiner|trace|tracer)"
    r"[- ](?:le|la|les|ca|moi|nous)\b"
    r"|\b(?:ecris|ecrire|note|noter|mets?)\b[^.?!]*\bau tableau\b"
    r"|\bau tableau\b"
    r"|\b(?:fais|fait|faire|tu peux faire)\b[^.?!]*\b(?:schema|dessin|croquis|figure)\b"
    r"|\b(?:un|le) (?:schema|dessin|croquis)\b"
    r"|\bmontre(?:[- ]moi|[- ]le|[- ]la|[- ]ca)?\b"
    r"|\bre-?explique|\bredis[- ]le|\brepete\b"
    r"|\bplus (?:lentement|doucement)\b|\bmoins vite\b"
)
# the step named: the request has an object of its own (« écris toute l'étape »)
_STEP = _rx(
    r"\b(?:etape|partie|depuis le debut|tout le cours|toute la lecon|le cours|la lecon"
    r"|le programme|le plan)\b"
)
# the words of a demand on the form: no subject in them
_FORM_WORDS = {
    keyword
    for w in """
    ouvre ouvres ouvrir tableau ecris ecrire ecrit note noter marque dessine dessiner trace
    tracer schema dessin croquis figure montre montrer reexplique re-explique explique
    lentement doucement vite repete redis mets mettre peux pourrais stp plait sil maintenant
    fais fait faire petit rapide
    """.split()
    for keyword in keywords(w)
}


# A1: the three sends of the raised hand (« J'ai pas compris », « Va plus loin », « Un
# exemple ? »): about what was just said, never with an object of their own
_QUICK = _rx(r"(?:j\W?ai )?pas compris|va plus loin|un exemple")


def objectless(heard: str) -> bool:
    """The request is about the form only (« ouvre au tableau », « écris-le », « fais un
    schéma », « montre », « réexplique », « plus lentement »), without an object of its own."""
    said = flat(heard)
    if _QUICK.fullmatch(said.strip(" .?!")):
        return True
    if not _DEMAND.search(said) or _STEP.search(said):
        return False
    return not (keywords(heard) - _FORM_WORDS)


def names_step(heard: str) -> bool:
    """The request names the step (« toute l'étape », « depuis le début »)."""
    return _STEP.search(flat(heard)) is not None


def _main(plan_ids: list[str], step: str) -> int:
    """The rank of `step` among the steps of the plan, mini-steps aside (-1: unknown)."""
    mains = [i for i in plan_ids if not re.fullmatch(r"q\d+t?", i)]
    if step in mains:
        return mains.index(step)
    # a mini-step: the main step before it
    if step in plan_ids:
        before = [i for i in plan_ids[: plan_ids.index(step)] if i in mains]
        return mains.index(before[-1]) if before else -1
    return -1


def count(book: dict, tour: int | None = None) -> None:
    """One turn of the student (an intervention decided, an answer judged). A turn of the
    browser (`tour`, C3) is counted once."""
    if tour is not None and book.get("tour") == tour:
        return
    book["turns"] = int(book.get("turns", 0)) + 1
    if tour is not None:
        book["tour"] = tour


def record(book: dict, heard: str, found: Decision, step: str, plan_ids: list[str]) -> None:
    """The answer just given, kept as the referent of the next requests. A clarifying question
    (`about` « doute ») leaves the answer it is about in place and is kept pending; any other
    answer clears it. A silence or a failed decision changes nothing."""
    if not found.ok or found.refused:
        return
    if found.about == "doute":
        book["clarify"] = found.said()[:300]
        return
    book["clarify"] = ""
    said = found.said()
    if found.reponse == "taire" or not said:
        return
    first = re.split(r"(?<=[.!?…])\s+", found.dit.strip())[0] if found.dit.strip() else ""
    book["last"] = {
        "eleve": heard[:300],
        "tuteur": f"{said} (Au tableau : {found.write})"[:600] if found.write else said[:600],
        "objet": (found.target or first)[:200],
        "forme": found.forme,
        "turn": int(book.get("turns", 0)),
        "rank": _main(plan_ids, step),
    }


def last_exchange(book: dict, step: str, plan_ids: list[str]) -> LastExchange | None:
    """The last answer of the tutor as the decision of the turn being decided sees it: its age
    in tours (this turn counted: 1 for the request right after it)."""
    last = book.get("last")
    if not last:
        return None
    age = int(book.get("turns", 0)) + 1 - int(last.get("turn", 0))
    now, then = _main(plan_ids, step), int(last.get("rank", -1))
    if now >= 0 and then >= 0 and now > then:
        age += now - then  # each step begun since is a tour
    return LastExchange(
        eleve=last.get("eleve", ""),
        tuteur=last.get("tuteur", ""),
        objet=last.get("objet", ""),
        forme=last.get("forme", ""),
        tours=max(1, age),
    )


def pending(book: dict) -> str:
    """The clarifying question asked by the tutor, awaiting the student's answer ("" none)."""
    return str(book.get("clarify") or "")


def about(heard: str, chosen: str, last: LastExchange | None) -> str:
    """What the request is about: the decision's choice (`porte`), else by the rule: a request
    without an object is about the last answer when it is recent, else about the step (R30:
    « etape », filled by the code)."""
    if chosen:
        return chosen
    if not objectless(heard):
        return ""
    # R30: the code fills it when the model leaves it empty (the prompt says it is fixed)
    return "reponse" if last is not None and last.tours <= RECENT else "etape"


def hint(found: Decision, last: LastExchange | None) -> str:
    """The sentence given to the mini-step that writes the last answer on the board: the
    explanation given orally, never the step from its start."""
    if last is None:
        return ""
    return (
        f"(Ce qu'il faut écrire : l'explication que tu viens de donner à l'oral sur "
        f"« {last.objet[:160]} » : « {last.tuteur[:400]} ». Écris cette explication, au "
        "propre ; ce n'est ni un retour au début de l'étape ni une réécriture de l'étape.)"
    )


def summary(book: dict[str, Any]) -> dict:
    """For the journal and tests: the state of the book, without the student's words."""
    last = book.get("last") or {}
    return {
        "turns": int(book.get("turns", 0)),
        "last_turn": last.get("turn"),
        "clarify": bool(book.get("clarify")),
    }
