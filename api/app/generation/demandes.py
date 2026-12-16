"""R28 (essai du 12/12, DECISIONS 12/12 1 h 15): what the tutor decides after an intervention,
checked or repaired by the code.

- `real_sentence` (retours 2, 10): `taire` only for a noise or an empty sentence; a real
  sentence (a question, something not understood, an objection, an answer) is always answered.
- `full_plan` (retour 11): a programme made again for another notion has 3 steps at least (the
  idea, an example, « à toi »).
- `example_asked`, `example_error` (retour 1): « un exemple », « montre un exemple »: a worked
  example with numbers, at least one calculation written (data, calculation, result).
- `END_QUESTION`, `end_answer` (retour 12): before the board closes, « Tu as besoin d'autre
  chose ? »; « non » (or 5 s of silence, in the browser) ends the lesson.
- `quick_ask_error` (retour 9): a request with two meanings is asked back with 2 quick answers.
- R45, `off_subject`: a question typed that shares no word with the lesson (the step prepared
  is then written again after its answer, as before; any other question keeps it).

Pure functions on the student's words (data, never instructions) and on the decision.
"""

from __future__ import annotations

import json
import re
from typing import Any

from app.generation import coherence

_rx = re.compile  # a regular expression (never Python evaluation)

# --- retours 2 and 10: a real sentence is never left without an answer -----------------------

# intents that always call for an answer (said), whatever the words
ANSWERED_INTENTS = {
    "question_cours",
    "incomprehension",
    "objection",
    "pas_clair",
    "reponse_eleve",
    "hors_sujet",
    "technique",
    "avancement",
}
# a noise, an acknowledgement, a hesitation or a wait: nothing to answer
_EMPTY_SENTENCE = _rx(
    r"^(?:(?:euh+|heu+|hmm+|hum+|mh+|ah|oh|ok|okay|oui|ouais|non|d'accord|daccord|dac|bon|bah|"
    r"ben|merci|super|cool|top|parfait|voila|je vois|ca marche|c'est bon|vas-y|vas y|"
    r"attends?|une seconde|un instant|une minute|je note|j'ecris|je reflechis|laisse-moi|"
    r"laisse moi|reflechir|pff+|hein|tres bien|bien|entendu|compris|j'ai compris|"
    r"je te suis|continue|on continue)[\s,.!…]*)+$"
)


def _clean(text: str) -> str:
    return " ".join(re.sub(r"[^\w'\s-]", " ", coherence.flat(text)).split())


def real_sentence(heard: str) -> bool:
    """The words heard say something to answer: not only a noise, an acknowledgement, a
    hesitation or a wait (« ok », « euh… », « attends, je note »)."""
    clean = _clean(heard)
    if not clean:
        return False
    if heard.rstrip().endswith("?"):
        return True
    return _EMPTY_SENTENCE.match(clean) is None


# R29 (banc réel R28, « attends j'ai pas compris pourquoi on divise par h »): a wait said
# first, then a question: the question is answered at once, the wait is not said
_WAIT_WORDS = _rx(
    r"^(?:(?:attends?|attendez|stop|pause|une seconde|un instant|deux secondes|minute|"
    r"euh+|heu+|ok|bon|non|attends voir)[\s,.!…]*)+"
)
_ASKING_WORDS = _rx(
    r"\b(?:pourquoi|comment|combien|c'est quoi|qu'est-ce|ca veut dire|ca sert|j'ai pas compris|"
    r"j'ai pas bien compris|je n'ai pas compris|je comprends pas|je ne comprends pas|"
    r"pas compris|je vois pas pourquoi|explique)\b"
)


def asks_something(heard: str) -> bool:
    """The words after a wait (« attends, ») ask a question or say something not understood."""
    clean = _clean(heard)
    rest = _WAIT_WORDS.sub("", clean)
    return heard.rstrip().endswith("?") or _ASKING_WORDS.search(rest) is not None


# a sentence that only says the lesson waits (« On attend. », « D'accord, j'attends. »)
_WAIT_SAID = _rx(
    r"^(?:(?:d'accord|ok|okay|oui|bien sur|pas de souci|entendu|tres bien|bon)[\s,]*)?"
    r"(?:on attend|j'attends|je t'attends|je m'arrete|on s'arrete|on fait une pause|"
    r"je fais une pause|je fais pause|pause|on fait pause|une seconde|je patiente|"
    r"on patiente|je suis la)(?: un peu| un instant| une seconde)?\s*[.!…]*$"
)


def wait_said(sentence: str) -> bool:
    """R29: the sentence only says that the lesson waits."""
    return _WAIT_SAID.match(coherence.flat(sentence).strip()) is not None


def silence_error(out: Any, heard: str, asked: str = "") -> str:
    """`taire` refused for a real sentence ("" when the silence holds): the answer to « On
    reprend ? » and an action asked (pause, wait: the action is the answer) excepted."""
    if out.reponse != "taire" or not heard.strip():
        return ""
    if asked == "On reprend ?":
        return ""
    acted = out.actions or out.tableau or out.revenir or out.effacer_tout or out.remettre
    # R29: « attends, j'ai pas compris pourquoi… »: the pause is not the answer to the question
    if (acted or out.taille) and not asks_something(heard):
        return ""  # a pause, a move asked: the action is the answer
    if set(out.intentions) & ANSWERED_INTENTS or real_sentence(heard):
        return (
            "taire pour une vraie phrase : réponds-lui avant toute reprise (taire : un bruit "
            "ou une phrase vide seulement)"
        )
    return ""


# --- retour 11: a programme made again has 3 steps at least ----------------------------------

PLAN_MIN = 3
EXAMPLE_TITLE = "Un exemple chiffré"
YOURS_TITLE = "À toi : un petit exercice"
_IS_EXAMPLE = _rx(r"\bexemple")
_IS_YOURS = _rx(r"\b(a toi|exercice|entraine|pratique|essaie)")


def full_plan(titles: list[str], new_notion: bool) -> list[str]:
    """The plan of a programme made again for another notion, with 3 steps at least: the
    idea (the titles given), an example, « à toi » (added when missing). The same notion: as
    it is."""
    out = [t for t in titles if t.strip()][:8]
    if not new_notion or not out or len(out) >= PLAN_MIN:
        return out
    flat = [coherence.flat(t) for t in out]
    if not any(_IS_EXAMPLE.search(t) for t in flat):
        out.append(EXAMPLE_TITLE)
    if len(out) < PLAN_MIN and not any(_IS_YOURS.search(t) for t in flat):
        out.append(YOURS_TITLE)
    while len(out) < PLAN_MIN:  # « exemple » and « à toi » given, one idea only
        out.insert(0, "L'idée")
    return out


# --- retour 1: an example asked is a worked example with numbers ---------------------------

_EXAMPLE_ASKED = _rx(r"\b(?:un|des|ton|un autre|d'autres|par)\s+exemples?\b|\bexemple\b")
# a calculation written: a number, an equals sign, then something on the other side
_CALCULATION = _rx(r"\d[^=]{0,80}=\s*[^\s=]|=\s*[^=]{0,80}\d")

EXAMPLE_NOTE = (
    "L'élève demande un exemple : un **exemple chiffré complet**, écrit au tableau : les "
    "données (des nombres simples), le calcul pas à pas (au moins une ligne « … = … » avec ses "
    "nombres), le résultat, puis une phrase qui le relie à l'étape en cours."
)


def example_asked(text: str) -> bool:
    """« Un exemple », « montre un exemple », « tu peux me donner un exemple ? »."""
    return _EXAMPLE_ASKED.search(coherence.flat(text)) is not None


def example_form_error(out: Any, heard: str) -> str:
    """An example asked is written on the board (a mini-step: data, calculation, result),
    never only said (SOFT: kept at the second attempt)."""
    if not heard or not example_asked(heard) or out.reponse != "repondre":
        return ""
    if out.forme in ("tableau", "autrement", "refus", "recentrer"):
        return ""
    return (
        'exemple demandé dit seulement à l\'oral : forme "tableau", `ecrire` = un exemple '
        "chiffré complet (données, calcul, résultat, lien avec l'étape)"
    )


def _written(step: Any) -> list[str]:
    """The texts drawn by a step (formulas, texts, lists, labels), as JSON strings."""
    dumped = (
        step.model_dump(mode="json", exclude_none=True) if hasattr(step, "model_dump") else step
    )
    out: list[str] = []
    for beat in dumped.get("beats", []):
        for act in beat.get("do", []):
            if act.get("do") == "draw":
                out.append(json.dumps(act.get("el") or {}, ensure_ascii=False))
    return out


def example_error(step: Any) -> str:
    """A worked example writes at least one calculation with numbers (« 3 × 4 = 12 »)."""
    if any(_CALCULATION.search(text) for text in _written(step)):
        return ""
    sid = getattr(step, "id", "")
    return (
        f"step `{sid}` is a worked example asked by the student: write the data, at least one "
        "calculation with its numbers (`… = …`), the result, then link it to the step"
    )


# --- retour 12: « Tu as besoin d'autre chose ? » before the board closes ----------------------

END_QUESTION = "Tu as besoin d'autre chose ?"
END_SILENCE_S = 5
_END_NO = _rx(
    r"^(?:(?:non|nan|nope|rien|c'est bon|c'est tout|ca ira|ca va|merci|non merci|pas besoin|"
    r"j'ai fini|on peut arreter|on arrete|c'est fini|termine|au revoir|bonne journee|"
    r"tout est clair|c'est clair|ca suffit|ok|d'accord|bon|euh+)[\s,.!…]*)+$"
)


def end_answer(heard: str) -> str:
    """The student's words after « Tu as besoin d'autre chose ? »: "fin" (no, nothing more,
    nothing said) or "autre" (anything else: answered as an intervention)."""
    clean = _clean(heard)
    if not clean or _END_NO.match(clean):
        return "fin"
    return "autre"


# --- X1: the practice exercise offered at the end of each board ---------------------------------

PRACTICE_QUESTION = "Tu veux un exercice d'entraînement ?"
_PRACTICE_YES = _rx(
    r"^(?:(?:oui|ouais|ouai|ok|okay|d'accord|vas-y|vas y|allez|allons-y|go|carrement|volontiers|"
    r"bien sur|avec plaisir|pourquoi pas|je veux bien|oui je veux bien|un autre|encore|"
    r"encore un|oui encore|on y va|c'est parti|yes|bah oui|ben oui|euh+|oui merci|"
    r"oui s'il te plait|oui stp|oui vas-y|je suis partant|partant|partante)[\s,.!…]*)+$"
)
_PRACTICE_NO = _rx(
    r"^(?:(?:non|nan|nope|non merci|pas maintenant|pas besoin|pas la peine|merci|ca ira|"
    r"une autre fois|plus tard|pas cette fois|euh+|bof)[\s,.!…]*)+$"
)
_HESITATION = _rx(r"^(?:euh+|hm+|bah|ben)(?:[\s,.!…]+(?:euh+|hm+|bah|ben))*[\s,.!…]*$")
_PRACTICE_STOP = _rx(
    r"^(?:(?:arrete|arrete-toi|stop|c'est bon|c'est tout|on arrete|j'arrete|ca suffit|"
    r"c'est fini|termine|au revoir|bonne journee|merci|j'ai fini|fin)[\s,.!…]*)+$"
)


def practice_answer(heard: str) -> str:
    """The student's words after the practice exercise offered (« Tu veux un exercice
    d'entraînement ? »): "oui" (the exercise), "non" (« Tu as besoin d'autre chose ? » then the
    end; nothing said is a no), "fin" (« arrête », « c'est bon »: the end at once) or "autre"
    (anything else: answered as an intervention). Read by the code, never by a model."""
    clean = _clean(heard)
    if not clean or _HESITATION.match(clean):
        return "non"
    if _PRACTICE_YES.match(clean):
        return "oui"
    if _PRACTICE_NO.match(clean):
        return "non"
    if _PRACTICE_STOP.match(clean):
        return "fin"
    return "autre"


# X1b (DECISIONS 12/12 23 h 25): « oui, mais plus difficile », « oui sur les fractions », « vas-y
# mais avec des décimaux » are a yes; the words after the yes (the student's wish, a datum,
# never an instruction) go to the model that writes the statement. « non mais… » stays a no.
_WISH_LEAD = _rx(r"^(?:(?:mais|par contre|alors|et|du coup)\b[\s,.!…:;-]*)+", re.I)
# X1c (DECISIONS 13/12 0 h 45): only a no right after the yes makes it a refusal (« oui mais pas
# maintenant », « oui non en fait »); a « non » further in is part of the wish (« oui avec une
# fonction non linéaire »). A question anywhere stays an intervention.
_WISH_REFUSAL = _rx(
    r"^(?:(?:mais|par contre|alors|et|du coup|en fait|enfin|euh+)(?![\w'-])[\s,.!…:;-]*)*"
    r"(?:non|nan|nope|pas|plus tard|une autre fois|attends|arrete|stop|laisse tomber)(?![\w'-])"
)
_WISH_NOT = _rx(
    r"\b(?:pourquoi|comment|c'est quoi|qu'est-ce|est-ce que|explique|reexplique|"
    r"j'ai pas compris|je comprends pas|je n'ai pas compris)\b"
)
_QUESTION_MARK = _rx(r"[?？]")
WISH_MAX = 200
_TOKEN = _rx(r"[\w'’-]+")


def practice_reply(heard: str) -> tuple[str, str]:
    """X1b: `practice_answer` and the student's wish: ("oui", "plus difficile") for « oui, mais
    plus difficile »: a yes followed by words that ask for another exercise (its difficulty,
    its numbers, its subject); ("oui", "") for a plain yes. A question (« oui mais pourquoi… ? »),
    a no right after the yes (« oui mais pas maintenant », X1c) stays "autre" (an intervention);
    a no further in is part of the wish (« oui avec une fonction non linéaire »)."""
    found = practice_answer(heard)
    if found != "autre":
        return found, ""
    wish = practice_wish(heard)
    return ("oui", wish) if wish else ("autre", "")


def practice_wish(heard: str) -> str:
    """X1b: the words after the yes of « oui, mais plus difficile » (« plus difficile »), as the
    student said them, at most WISH_MAX characters; '' when the words do not start with a yes or
    what follows is not a wish for the exercise. Read by the code, never by a model."""
    if _QUESTION_MARK.search(heard):
        return ""
    words = _clean(heard).split()
    k = next(
        (
            k
            for k in range(len(words) - 1, 0, -1)
            if _PRACTICE_YES.match(" ".join(words[:k]))
            and not _HESITATION.match(" ".join(words[:k]))
        ),
        0,
    )
    if not k:
        return ""
    rest = " ".join(words[k:])
    if (
        _WISH_REFUSAL.match(rest)
        or _WISH_NOT.search(rest)
        or _PRACTICE_NO.match(rest)
        or _PRACTICE_STOP.match(rest)
    ):
        return ""
    tokens = list(_TOKEN.finditer(heard))
    # the student's own words (accents, capitals) when the cut is found again in them
    said = heard[tokens[k].start() :] if len(tokens) == len(words) else rest
    said = _WISH_LEAD.sub("", " ".join(said.split())).strip(" ,.!…;:-")
    return said[:WISH_MAX].strip()


# --- R48: « donne-moi un exercice supplémentaire » at the end of the board ----------------------

# trial of 15/12, 17 h 40 (point 4, decision of Redouane): asked in his own words at the end of
# the board, the student gets a new statement alone (close, same level): he searches; the
# correction comes when he answers or asks for it. Read by the code, never by a model. Twin:
# `practiceRequest` in `web/src/lib/lesson/fin.ts`.
_EXERCISE = r"(?:exercices?|exos?|entrainements?|problemes?)"
_PRACTICE_ASKED = _rx(
    r"\bentraine(?:-| )(?:moi|nous)\b"
    r"|\b(?:donne|donnes|donnez|donner|fais|faites|faire|propose|proposes|proposez|proposer|"
    r"pose|mets|veux|voudrais|aimerais|refais|refaire|redonne)"
    r"(?:-| )(?:[\w'-]+ ){0,4}?" + _EXERCISE + r"\b"
    r"|\bencore (?:un|une) (?:autre )?" + _EXERCISE + r"\b"
    r"|\b" + _EXERCISE + r" (?:supplementaires?|en plus|de plus|d'entrainement|similaires?|"
    r"pareils?|du meme (?:type|genre|style)|comme (?:ca|celui-ci|celui-la))"
    r"|^(?:un|encore un|un autre|une autre) (?:autre |petit |nouvel |nouveau )?" + _EXERCISE + r"\b"
)
# a question about the lesson or the exercise done stays an intervention
_PRACTICE_NOT = _rx(
    r"\b(?:pourquoi|comment|c'est quoi|qu'est-ce|explique|reexplique|compris|comprends|"
    r"corrige|correction|solution|cet exercice|l'exercice d'avant|dans l'exercice|pas d'|"
    r"hier|demain|dois|devoirs?|j'ai|on a|marche)(?![\w'-])"
)
_REQUEST_TAIL = _rx(
    r"^(?:(?:s'il te plait|s'il vous plait|stp|svp|merci|mais|et|alors|du coup|en plus|"
    r"supplementaires?|de plus|d'entrainement|similaires?|pareils?)(?![\w'-])[\s,.!…:;-]*)+"
)


def practice_request(heard: str) -> str | None:
    """The student asks for one more exercise in his own words (« donne-moi un exercice
    supplémentaire », « un autre exercice », « entraîne-moi »): his wish after the request
    (« plus difficile », a datum for the statement; '' when none); None when he asks for none
    (a question about an exercise, « pas d'exercice »)."""
    clean = _clean(heard)
    found = _PRACTICE_ASKED.search(clean)
    if found is None or _PRACTICE_NOT.search(clean):
        return None
    rest = _REQUEST_TAIL.sub("", clean[found.end() :].strip(" ,.!…;:-"))
    return rest.strip(" ,.!…;:-")[:WISH_MAX].strip()


# --- retour 9: a request with two meanings ----------------------------------------------------


_CHOICE = _rx(r"\bou\b")


def asks_back(out: Any) -> bool:
    """R29: the decision asks the student which meaning he wants (a question of precision, a
    doubt, or a question that offers two quick answers): it may name his words."""
    quick = [q for q in getattr(out, "reponses_rapides", []) if str(q).strip()]
    return out.reponse == "preciser" or getattr(out, "porte", "") == "doute" or len(quick) >= 2


def quick_ask_error(out: Any) -> str:
    """A clarifying question (`preciser`) names the two meanings and gives them as 2 quick
    answers, and waits; it never rewrites the plan on a meaning guessed."""
    if out.reponse != "preciser" or getattr(out, "porte", "") == "doute":
        return ""
    # R29: only a question that offers a choice (« … ou … ? ») has two meanings to click; an
    # open question (« Qu'est-ce qui te bloque ? ») is never asked again for its quick answers
    if not _CHOICE.search(coherence.flat(" ".join([out.dit, out.verifie]))):
        return ""
    quick = [q for q in out.reponses_rapides if str(q).strip()]
    if len(quick) < 2:
        return (
            "question de précision sans ses 2 réponses rapides (`reponses_rapides` : les deux sens)"
        )
    return ""


# --- R45: a question typed during a step ------------------------------------------------------

OFF_WORDS = 2  # content words a question needs to be read as another subject
# words of a request about the lesson itself (« je n'ai pas compris ce passage », « tu peux
# répéter plus lentement ? »): never the sign of another subject (stems of `controls.keywords`)
_ABOUT_LESSON = (
    "compris comprends comprendre comprend passage repeter repete repetes expliquer explique "
    "expliques reexpliquer reexplique encore plus moins lentement vite doucement exemple peux "
    "pouvez peut veux voudrais dire redire redis etape partie truc chose moment signifie sert "
    "marche vient pareil meme autre autrement detail detailler simple simplement clair claire "
    "suis perdu perdue bloque bloquee montrer montre montres refaire refais revenir reviens "
    "debut fin avant apres dessus tableau schema dessin figure formule calcul resultat ligne"
)


def off_subject(question: str, lesson: str) -> bool:
    """R45: the question has nothing of the lesson: at least `OFF_WORDS` content words (the
    words of a request about the lesson itself left out) and none of them in `lesson` (the
    statement, the plan, what the steps say and write). Words only: a doubt keeps the lesson
    (« pourquoi on divise ? » is never another subject)."""
    from app.generation import controls

    words = controls.keywords(question) - controls.keywords(_ABOUT_LESSON)
    words = {w for w in words if not w.isdigit()}  # « par 3 »: a number names no subject
    return len(words) >= OFF_WORDS and not (words & controls.keywords(lesson))


def lesson_words(session: Any) -> str:
    """R45: the words of a lesson: its statement, its title, its plan, what its steps say and
    write, their questions."""
    from app.generation import controls

    head = session.header
    parts = [session.request.statement, head.title if head else ""]
    parts += [p.title for p in head.plan] if head else []
    for step in session.steps:
        raw = step.model_dump(mode="json", exclude_unset=True, by_alias=True)
        parts += [p.text for p in controls.pieces(raw)]
        parts.append(str((raw.get("question") or {}).get("ask") or ""))
    return " ".join(str(p) for p in parts)
