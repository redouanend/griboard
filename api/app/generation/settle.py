"""R10: rules of the code applied to the tutor's decision after an intervention, whatever the
model decided (DECISIONS 07/12 « reprise après un tableau annexe », feedback 65 to 67).

- `settle_resume` (65): after the answer the lesson goes on by itself; it stays paused only when
  the student paused it or asked to wait, or when the answer ends on a question to him.
- `step_asked` (66): « recommence à l'étape 1 », « reprends depuis le début », « reviens à
  l'étape 2 »: the step the student wants to go back to (the browser cuts the step being
  played at the end of the sentence said, then plays that step again from its start).
- `wipe_all_asked` (67): « efface le tableau », « efface tout »: the whole board is erased
  (« efface le schéma » erases only what it names, as decided by the model).

Pure functions on the student's words: they are data, never instructions."""

from __future__ import annotations

import re
import unicodedata
from typing import TYPE_CHECKING, Any

from app.generation.presented import RESUME_QUESTION

if TYPE_CHECKING:  # pragma: no cover
    from app.generation.judge import _Decided


def _find(pattern: str, text: str) -> re.Match[str] | None:
    return re.search(pattern, text)


def _flat(text: str) -> str:
    """Lower case, no accents, apostrophes kept, single spaces."""
    flat = unicodedata.normalize("NFD", text.casefold().replace("’", "'"))
    flat = "".join(c for c in flat if not unicodedata.combining(c))
    return " ".join(re.sub(r"[^\w']+", " ", flat).split())


# --- Q1: a question or a sentence taken back is never an order ---------------------------------

# a polite request (« tu peux effacer le tableau ? ») is an order, not a question
_REQUEST = (
    r"^(?:est ce que |est-ce que )?(?:tu peux|tu pourrais|peux tu|pourrais tu|tu veux bien)\b"
)
_ASKING = (
    r"^(?:comment|combien|quand|quel|quelle|quels|quelles|qu'est|c'est quoi|ca veut|a quoi|"
    r"d'ou|quoi|est ce|est-ce)\b|\bpourquoi\b"
)
# « efface le tableau… non, laisse », « pause… non, en fait, c'est bon »
_TAKEN_BACK = (
    r"\bnon\b(?:\s+\w+){0,3}?\s+(laisse|c'est bon|reste|rien|en fait|pas ca)\b"
    r"|\blaisse[sz]? (le|la|les|tomber)\b"
)


# « attends, j'ai pas compris… »: something not understood, answered (never a pause)
_LOST = r"\b(pas compris|comprends pas|comprend pas|pige pas|pas suivi|perdu)\b"


# the wait asked first (« non, attends, … »), not a word of a question (« pourquoi la pause ? »)
_LEAD_WAIT = (
    r"^(?:(?:euh|hum|hmm|non|oui|ok|bon|ah|oh)\s+){0,3}"
    r"(?:attends?|attendez|pause|stop|une seconde|deux secondes)\b"
)


def asking(heard: str) -> bool:
    """Q1 (corpus oral): the words ask something (« pourquoi tu as effacé ? », « est-ce que tu
    vas effacer ? », « on recommence à zéro à chaque exercice ? »), never an order of the code's
    rules; a polite request (« tu peux effacer le tableau ? ») is an order."""
    said = _flat(heard)
    if _find(_REQUEST, said) and not _find(r"\bpourquoi\b", said):
        return False
    return heard.rstrip().endswith("?") or _find(_ASKING, said) is not None


def taken_back(heard: str) -> bool:
    """Q1: the order said, then taken back (« efface… non, laisse »)."""
    return _find(_TAKEN_BACK, _flat(heard)) is not None


def ordered(heard: str) -> bool:
    """Q1: the code's rules on the student's words apply (not a question, nothing taken back)."""
    return bool(heard.strip()) and not asking(heard) and not taken_back(heard)


# --- 65: the resume ----------------------------------------------------------------------------

_WAIT = (
    r"\b(attends?|attendez|pause|stop|arrete[sz]?|une (seconde|minute|sec)|deux secondes|"
    r"je (note|recopie|copie|reflechis)|laisse[sz]?[- ]moi|pas si vite|minute)\b"
)


def wait_asked(heard: str) -> bool:
    """The student asked the lesson to wait (« attends », « pause », « je note »)."""
    return bool(_find(_WAIT, _flat(heard)))


def settle_resume(out: _Decided, heard: str) -> _Decided:
    """65: `attendre` only when the answer asks the student something; `hold` (and the action
    « pause ») only when he asked to wait. Anything else resumes by itself (« auto »).
    `replanifier` stays as it is (the rest of the plan rewritten, then the lesson goes on)."""
    from app.generation.judge import asks

    if out.reprise == "replanifier":
        return out
    question = out.reponse != "taire" and asks(out)
    # Q1: « attends, j'ai pas compris », « attends… 4 ? », « pourquoi tu parles de pause ? »: a
    # question, an answer or something not understood is answered; the lesson waits only when
    # the student asked to wait
    # (« attends, pourquoi le moins ? »: asked to wait first, then a question: it waits, I2)
    said = _flat(heard)
    waits = (
        wait_asked(heard)
        and not taken_back(heard)
        and not _find(_LOST, said)
        and "reponse_eleve" not in out.intentions
        and (not asking(heard) or _find(_LEAD_WAIT, said) is not None)
    )
    if out.reprise in ("hold",) or "pause" in out.actions:
        if waits:
            return out
        if question:
            return out.model_copy(
                update={"reprise": "attendre", "actions": [a for a in out.actions if a != "pause"]}
            )
        return out.model_copy(
            update={"reprise": "auto", "actions": [a for a in out.actions if a != "pause"]}
        )
    if out.reprise == "attendre" and not question and not waits:
        return out.model_copy(update={"reprise": "auto"})
    if out.reprise == "auto" and waits and "continuer" not in out.actions:
        # « attends, je note » decided as « auto »: the lesson does not go on by itself
        return out.model_copy(
            update={"reprise": "hold", "actions": [*out.actions, "pause"][:4], "transition": ""}
        )
    return out


# --- 66: back to a step ------------------------------------------------------------------------

_NUMBERS = {
    "un": 1,
    "une": 1,
    "premier": 1,
    "premiere": 1,
    "1er": 1,
    "1re": 1,
    "1ere": 1,
    "deux": 2,
    "deuxieme": 2,
    "seconde": 2,
    "second": 2,
    "2e": 2,
    "2eme": 2,
    "trois": 3,
    "troisieme": 3,
    "3e": 3,
    "3eme": 3,
    "quatre": 4,
    "quatrieme": 4,
    "4e": 4,
    "4eme": 4,
    "cinq": 5,
    "cinquieme": 5,
    "5e": 5,
    "5eme": 5,
    "six": 6,
    "sixieme": 6,
    "6e": 6,
    "6eme": 6,
    "sept": 7,
    "septieme": 7,
    "7e": 7,
    "7eme": 7,
    "huit": 8,
    "huitieme": 8,
    "8e": 8,
    "8eme": 8,
    "neuf": 9,
    "neuvieme": 9,
    "9e": 9,
    "9eme": 9,
    "dix": 10,
    "dixieme": 10,
    "10e": 10,
    "10eme": 10,
}
_GO_BACK = (
    r"(recommence[sz]?|recommencer|reprends|reprend|reprenez|reprendre|revien[ds]|revenez|"
    r"revenir|retourne[sz]?|retourner|repars|repartir|refais|refaire|rejoue[sz]?|"
    r"on (recommence|reprend|revient|retourne|repart|refait))"
)
_UNIT = r"(etape|partie|section)"
_NUM = r"(\d{1,2}|" + "|".join(sorted(_NUMBERS, key=len, reverse=True)) + r")"
_STEP_N = (
    rf"\b{_GO_BACK}\b(?:\s+\w+){{0,3}}?\s+(?:l'|la\s+|a\s+l'|au\s+)?"
    rf"(?:{_UNIT}\s+(?:numero\s+)?{_NUM}|{_NUM}\s+{_UNIT})\b"
)
# R32 (trial of 12/12): « retourne à la une », « reviens à la première » (no « étape »)
_STEP_LA = rf"\b{_GO_BACK}\b\s+(?:a\s+)?la\s+{_NUM}\b(?!\s+\w)"
_START = (
    rf"\b{_GO_BACK}\b(?:\s+\w+){{0,2}}?\s+(?:depuis\s+|du\s+|au\s+|a\s+)?"
    r"(?:le\s+|tout\s+)?(debut|zero|commencement)\b"
)
_ALL = rf"\b{_GO_BACK}\s+(tout|toute la lecon|la lecon)\b"
_THIS = rf"\b{_GO_BACK}\b(?:\s+\w+){{0,2}}?\s+(cette|l')\s*{_UNIT}\b(?!\s+{_NUM})"


def step_asked(heard: str, current: int, steps: int) -> int | None:
    """66: the step (from 1, as « Étape N sur M ») the student asks to go back to, or None.
    Only back (or the step being played again): a step after the current one is not a going
    back (it is the model's change of plan). `current` 0 (the opening): None."""
    if current <= 0 or steps <= 0:
        return None
    said = _flat(heard)
    found: int | None = None
    if m := _find(_STEP_N, said):
        n = re.search(rf"{_UNIT}\s+(?:numero\s+)?{_NUM}\b|\b{_NUM}\s+{_UNIT}", m.group(0))
        word = (n.group(2) or n.group(3)) if n else ""
        found = int(word) if word.isdigit() else _NUMBERS.get(word)
    elif m := _find(_STEP_LA, said):
        word = m.group(m.lastindex or 0)
        found = int(word) if word.isdigit() else _NUMBERS.get(word)
    elif _find(_START, said) or _find(_ALL, said):
        found = 1
    elif _find(_THIS, said):
        found = current
    if found is None or not 1 <= found <= min(current, steps):
        return None
    return found


def back_decision(out: _Decided, step: int) -> _Decided:
    """66: the decision of a going back: said at once (oral, short, no question), the lesson
    goes on by itself from that step; never a change of plan nor an annex page."""
    from app.generation.judge import _spoken

    said = _spoken(out.dit) if out.reponse != "taire" else ""
    if not said or said.rstrip().endswith("?"):
        # C2 (point 3): never announced as done before it is (the browser shows the step)
        said = "D'accord."
    update: dict[str, Any] = {
        "reponse": "repondre",
        "reprise": "auto",
        "actions": [a for a in out.actions if a in ("ralentir", "accelerer")],
        "forme": "orale",
        "dit": said,
        "verifie": "",
        "transition": "",
        "plan": [],
        "titre": "",
        "inutile": False,
        "geste": "aucun",
        "effacer": [],
        "effacer_tout": False,
        "ecrire": "",
        "montrer": [],
        "sauter": [],
        "connu": "",
    }
    return out.model_copy(update=update)


# --- 67: the whole board erased ----------------------------------------------------------------

_WIPE = (
    r"\b(efface[sz]?|effacer|nettoie[sz]?|nettoyer|vide[sz]?|vider)\s+(moi\s+)?"
    r"(tout|tout le tableau|le tableau|ton tableau|la page|tout ce qu'il y a)\b(?!\s+sauf)"
)


def wipe_all_asked(heard: str) -> bool:
    """67: « efface le tableau », « efface tout », « nettoie le tableau »: the whole board (not
    « efface le schéma », nor « efface le schéma du tableau »)."""
    said = _flat(heard)
    m = _find(_WIPE, said)
    if not m:
        return False
    # « efface le tableau de valeurs »: a table of the lesson, not the board
    rest = said[m.end() :].lstrip()
    return not re.match(r"(de|des|du|d')\b", rest)


PROGRAM_PREFIX = "g_prog"  # the post-it « Au programme » (kept: the plan stays in view)


def wipe_ids(board: list[tuple[str, str, str]]) -> list[str]:
    """67: the ids of the board erased by « efface le tableau » (the programme kept)."""
    return [i for i, _, _ in board if i and not i.startswith(PROGRAM_PREFIX)]


def wipe_decision(out: _Decided, ids: list[str]) -> _Decided:
    """67: the decision erases the whole board (oral, short), the lesson goes on."""
    from app.generation.judge import _spoken

    said = _spoken(out.dit) if out.reponse != "taire" else ""
    update: dict[str, Any] = {
        "forme": "orale",
        "geste": "effacer",
        "effacer": ids,
        "effacer_tout": True,
        "ecrire": "",
        "dit": said or "J'efface tout le tableau.",
        "reponse": "repondre",
    }
    if out.reprise == "replanifier":
        update["reprise"] = "auto"
        update["plan"] = []
        update["titre"] = ""
    return out.model_copy(update=update)


# --- 68: another notion asked ------------------------------------------------------------------

_INSTEAD = (
    r"\b(plutot|a la place|laisse tomber|laisse[sz]? ca|change[sz]? de (notion|sujet|chapitre))\b"
)
_TOWARD = (
    r"\b(passe[sz]?|passons|passer|explique[sz]?|expliquer|parle[sz]?|parler|montre[sz]?|fais|"
    r"faire|on fait|on passe|je veux|je voudrais|j'aimerais|apprends|enseigne)\b"
)
# « explique plutôt avec un schéma », « plutôt plus lentement »: another way, not another notion
_WAY = (
    r"\b(schema|dessin|figure|exemple|autrement|lentement|vite|simplement|doucement|calcul|"
    r"au tableau|a l'oral|plus gros|plus grand|etape)\b"
)


def other_notion_asked(heard: str) -> bool:
    """68: « laisse tomber, passe plutôt à la deuxième loi de Newton », « explique plutôt le
    boosting »: another notion in place of this one (same board, the rest rewritten)."""
    said = _flat(heard)
    return bool(_find(_INSTEAD, said) and _find(_TOWARD, said) and not _find(_WAY, said))


_STOP = {
    "le",
    "la",
    "les",
    "l",
    "un",
    "une",
    "des",
    "de",
    "du",
    "d",
    "a",
    "au",
    "aux",
    "et",
    "en",
    "sur",
    "pour",
    "par",
    "plutot",
    "passe",
    "passons",
    "explique",
    "moi",
    "on",
    "the",
    "of",
}


def _words(text: str) -> set[str]:
    return {w for w in re.split(r"[\s']+", _flat(text)) if len(w) > 1 and w not in _STOP}


def exam_target(title: str, heard: str, notions: list[str], current: int | None) -> int | None:
    """68 (exception, a board of « Mon examen »): the notion of the page the student asks for
    (by the new title the decision gives, else his words), never the notion of this board; None
    when no notion of the page is clearly named."""
    asked = _words(title) or _words(heard)
    if not asked:
        return None
    scores = [
        (len(asked & _words(n)), i) for i, n in enumerate(notions) if i != current and _words(n)
    ]
    scores = [s for s in scores if s[0] > 0]
    if not scores:
        return None
    scores.sort(reverse=True)
    if len(scores) > 1 and scores[0][0] == scores[1][0]:
        return None
    best, i = scores[0]
    named = _words(notions[i])
    # the notion's own words: at least half of them (« loi », « newton » alone name every law)
    return (
        i
        if best * 2 >= len(named) and (current is None or best > _shared(notions, current, asked))
        else None
    )


def _shared(notions: list[str], current: int, asked: set[str]) -> int:
    return len(asked & _words(notions[current])) if 0 <= current < len(notions) else 0


# --- all the rules, after the model's decision -------------------------------------------------


def settle(out: _Decided, heard: str, state: Any) -> tuple[_Decided, int, bool]:
    """R10: the decision with the code's rules applied; the step to go back to (0: none) and
    whether the whole board is erased. The decision's own `revenir` / `effacer_tout` (point 8)
    are carried out as well as what the code finds in the student's words."""
    current = state.etape if state is not None else 0
    steps = state.etapes if state is not None else 0
    back = step_asked(heard, current, steps) if ordered(heard) else None
    if not back and 1 <= out.revenir <= steps and current:
        back = out.revenir
    if back:
        return back_decision(out, back), back, False
    wipe = out.effacer_tout or (ordered(heard) and wipe_all_asked(heard))
    if wipe and out.forme in ("orale", "recentrer"):
        board = [(v.id, v.sens, v.type) for v in state.tableau] if state is not None else []
        out = wipe_decision(out, wipe_ids(board))
        return settle_resume(out, heard), 0, True
    # R18: the student answers « On reprend ? » (the end of an answer page): « non » keeps the
    # page open (`attendre`), « oui » closes it (`auto`): the tutor's reading, as it is
    asked = " ".join((getattr(state, "question", "") or "").split())
    if asked == RESUME_QUESTION and out.reponse == "taire" and out.reprise in ("auto", "attendre"):
        return out, 0, False
    return settle_resume(out, heard), 0, False


# D1 (« la leçon n'explique qu'elle ») is a rule for writing the lesson, not for the student:
# shown to the tutor deciding an intervention, it made him refuse another notion asked
_ONLY = r",? et seulement elle(?= ?:)|\s*Les autres notions du cours ne sont pas expliquées\."


def for_decision(statement: str) -> str:
    """68: the statement as the decision sees it, without the D1 restriction to one notion."""
    return re.sub(_ONLY, "", statement)
