"""R28 (essai du 12/12, retours 3 and 4): « Je sais pas » said at a question.

DECISIONS 12/12, 1 h 15: « je sais pas » is always an answer to the question awaited, never
« hors sujet » (« c'est pas la question »); the first time, a **new** hint; the second time,
the answer explained, then the lesson goes on. Never the same advice twice: the code compares
the hint with the ones already given at this question.

Pure functions on the student's words (data, never instructions) and on the tutor's sentences.
"""

from __future__ import annotations

import re

from app.generation import coherence

_rx = re.compile  # a regular expression (never Python evaluation)

# what may stand around the words (« euh », « bah », « désolé », « du tout »)
_FILL = r"(?:euh+|heu+|bah|ben|bon|hmm+|hum|alors|ah|oh|non|franchement|honnetement|desole|pff+)"
_CORE = (
    r"(?:je (?:ne )?(?:sais|sait|connais) (?:toujours |vraiment |absolument )?(?:pas|plus|rien)|"
    r"j ?sais pas|chais pas|ch sais pas|"
    r"sais pas|aucune idee|pas (?:la moindre |d )idee|j en sais rien|je (?:n )?en sais rien|"
    r"je (?:ne )?vois pas|je (?:ne )?trouve pas|je seche|je (?:n )?y arrive pas|"
    r"je (?:ne )?comprends pas la question|aucune piste)"
)
# R32: « je sais pas la réponse », « je sais pas, Gribou » (a name said after it)
_TAIL = (
    r"(?:du tout|trop|vraiment|la|quoi|moi|desole|non plus|encore|ce que c est|comment faire|"
    r"la reponse|gribou|lea|hugo|ines|samuel)"
)
_DONT_KNOW = _rx(rf"^(?:{_FILL} )*{_CORE}(?: {_TAIL})*(?: {_FILL})*$")
# « c'est pas la question », « revenons à la question », « hors sujet »: never said to it
_OFF_TOPIC = _rx(
    r"\b(?:(?:c est |ce n est |c est )?pas (?:la|ma) question|revenons a la question|"
    r"reviens a la question|hors sujet|ne repond pas a la question|pas une reponse)\b"
)
SAME_HINT = 0.6  # word overlap from which two hints are the same advice

# the answer explained, the second time (the solution of the step is then shown and said)
EXPLAINED = "Pas de souci, je te montre la réponse et je t'explique."


def _words(text: str) -> str:
    """Lower case, no accents nor punctuation, apostrophes as spaces, single spaces."""
    return " ".join(re.sub(r"[^\w]|_", " ", coherence.flat(text)).split())


def dont_know(text: str) -> bool:
    """The student says he does not know (« je sais pas », « aucune idée », « je vois pas
    du tout »), and nothing else: a sentence that goes on (« je sais pas ce que veut dire
    limite ») is a question, answered as one."""
    flat = _words(text)
    return bool(flat) and _DONT_KNOW.match(flat) is not None


def off_topic(sentence: str) -> bool:
    """The tutor's sentence treats the student's words as beside the question."""
    return _OFF_TOPIC.search(_words(sentence)) is not None


def same_advice(hint: str, given: list[str]) -> str:
    """The hint already given among `given` that `hint` says again ("" when it is new): the
    same words for the most part (keywords of the course, `coherence.keywords`)."""
    mine = coherence.keywords(hint)
    flat = " ".join(coherence.flat(hint).split())
    for before in given:
        if not before.strip():
            continue
        if " ".join(coherence.flat(before).split()) == flat:
            return before
        theirs = coherence.keywords(before)
        if mine and theirs and coherence.overlap(mine, theirs) >= SAME_HINT:
            return before
    return ""


def count_before(answers: list[dict], step: str) -> int:
    """The « je sais pas » already said at the question of `step` (the answers the API kept)."""
    return sum(1 for a in answers if a.get("step") == step and dont_know(str(a.get("text", ""))))


def hints_given(answers: list[dict], step: str) -> list[str]:
    """The relances already said at the question of `step` (to never say one again)."""
    return [str(a["relance"]) for a in answers if a.get("step") == step and a.get("relance")]


def unused_hint(hints: list[str], given: list[str]) -> str:
    """The first hint of the question that says nothing already given ("" when none)."""
    return next((h for h in hints if h.strip() and not same_advice(h, given)), "")


NOTE_FIRST = (
    "L'élève dit qu'il ne sait pas : c'est sa réponse à la question (verdict `faux`, jamais "
    "`hors_sujet`, jamais « ce n'est pas la question »). La relance donne un **indice "
    "nouveau** qui l'aide à démarrer, sans la réponse."
)
NOTE_GIVEN = "Indices déjà donnés (n'en redis aucun, pas même reformulé) :\n{lines}"
