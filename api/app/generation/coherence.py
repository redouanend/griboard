"""O1: the coherence of the tutor's answer to an intervention, checked by the code after the
decision (Redouane, 10/12: the tutor answered beside the question, announced what it did not
do, resumed at the wrong place). Each check returns the cause of a refusal ("" when the answer
holds); a refused decision is asked again once with its cause (`judge._again`). The causes of
SOFT checks (a heuristic on words) are accepted at the second attempt, logged; the others are
refused twice and the lesson waits, as for any invalid decision (I2).

1. Beside the question: `dit` must take up the words of what the student asked (`cible`, the
   question restated by the model, else `compris`, else his words) or of the board element
   designated; « je comprends pas » alone: the words of what was just said or written.
2. Announced, not done: writing, erasing, showing, going back to a step, each announced in
   `dit` (or `transition`), must be carried by the decision as the code executes it.
3. Resume point: the transition names the step resumed (the one begun, or the one gone back
   to), never another; no step absent from the plan; no element of the board that is not there.
4. Verdict: the words of the answer agree with the verdict (the code's, else the model's).
   R11: an answer to a question of the student never opens with « Non » (taken out by the
   code, `without_no`); « non » stays for a false statement or a wrong answer.
5. Repetition: an answer already given in the recent exchanges is not said again (unless the
   student asks to repeat).
6. R16, the referent (`referent`): a request about the tutor's last answer (`porte`
   « reponse ») writes that answer: a board decision takes up its keywords (SOFT), never goes
   back to a step nor rewrites the plan; a clarifying question (`porte` « doute ») only asks,
   names the two choices, is asked once, and only about a recent answer.
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from typing import TYPE_CHECKING

from app.generation.presented import PresentationState

_rx = re.compile  # a regular expression (never Python evaluation)

if TYPE_CHECKING:  # pragma: no cover
    from app.generation.judge import _Decided

# beside the question, an answer said again: a heuristic on words, accepted at the 2nd attempt
SOFT = (
    "réponse à côté",
    "redit une réponse",
    "tableau sans les mots de la dernière réponse",
    "« autrement » réexplique l'étape",
    "question de précision sans ses 2 réponses rapides",  # R28 (retour 9)
    "exemple demandé dit seulement à l'oral",  # R28 (retour 1)
    "schéma demandé dit seulement à l'oral",  # R35 (point 1)
    "demande d'explication prise pour une question",  # R35 (point 1)
)

# words that carry no subject (questions, verbs of asking, fillers)
_EMPTY = set(
    """
    les des une est que qui quoi pas mon ton son mes tes ses aux par sur pour dans avec fait
    faire cette ces cet elle ils nous vous moi toi lui leur mais donc car comment pourquoi quand
    quel quelle quels quelles dit dire veut veux peux peut pouvez sais savoir comprends
    comprend comprendre compris explique expliquer expliques explication redis redire repete
    repeter encore alors bien tres trop plus moins tout tous toute toutes chose truc machin
    ici voila voir vois regarde aussi meme juste vraiment rien quelque comme etre avoir suis
    sont etait ont avait cela ceci celle celui ceux sais pense crois parce part fois deja
    ouais merci bon bah ben euh hein okay daccord accord oui non peu beaucoup partie etape
    passe passer suite continue continuer attends attendre exemple autre autrement donne
    donner montre montrer veux voudrais toujours aimerais faut falloir cest quest jai pourrais
    """.split()
)


def flat(text: str) -> str:
    """Lower case, no accents, straight apostrophes, single spaces."""
    out = unicodedata.normalize("NFD", text.casefold().replace("’", "'"))
    out = "".join(c for c in out if not unicodedata.combining(c))
    return " ".join(out.split())


def _stem(word: str) -> str:
    return word[:5] if len(word) > 5 else word


def keywords(text: str) -> set[str]:
    """The words that carry a subject (stems: « dérivée » and « dériver » meet)."""
    words = re.sub(r"[^\w']|_", " ", flat(text)).replace("'", " ").split()
    return {
        _stem(w) for w in words if (len(w) >= 4 or w.isdigit() or w in _SYMBOLS) and w not in _EMPTY
    }


# one letter that names a variable (« h », « x »), never an elided article or pronoun
_SYMBOLS = set("bfghkpruvwxz")


_ASKING = {"question_cours", "incomprehension", "objection", "pas_clair"}


def beside(out: _Decided, state: PresentationState | None, heard: str) -> str:
    """1. The answer does not take up what was asked (an oral answer to a question)."""
    if out.forme != "orale" or out.reponse not in ("repondre", "escalader"):
        return ""
    if not _ASKING & set(out.intentions) or "reponse_eleve" in out.intentions:
        return ""
    said = keywords(" ".join([out.dit, out.verifie]))
    if len(said) < 3:  # a short answer (« parce qu'il s'élargit ») is never beside
        return ""
    asked = keywords(out.cible) | keywords(out.compris or heard)
    named = _sens(state, out.montrer)
    target = asked | keywords(named)
    if not asked and state is not None:
        # « je comprends pas », « c'est quoi ça ? »: what was just said or written
        last = state.dites[-2:] if state.dites else []
        target |= keywords(
            " ".join([*last, _sens(state, [state.en_cours, state.fini]), state.titre])
        )
    if not target or said & target:
        return ""
    what = (out.cible or out.compris or heard).strip()[:80]
    return f"réponse à côté de la question : `dit` ne traite pas « {what} » (réponds-y d'abord)"


def _sens(state: PresentationState | None, ids: Iterable[str]) -> str:
    if state is None:
        return ""
    wanted = {i for i in ids if i}
    return " ".join(v.sens for v in state.tableau if v.id in wanted)


# 2. what `dit` announces doing (normalised text, see `flat`)
_WRITE = _rx(
    r"\bj'ecris\b|\bje (?:te |vous )?(?:l'|les |le |la )?(?:ecris|note|dessine|trace|rajoute)\b"
    r"|\bje vais (?:te |vous )?(?:l'|les |le |la )?(?:ecrire|noter|dessiner|tracer)\b"
    r"|\bje l'ajoute\b|\bje (?:te )?fais un schema\b"
)
_ERASE = _rx(
    r"\bj'efface\b|\bje (?:l'|les |te l')?efface\b|\bje vais (?:l'|les |tout )?effacer\b"
    r"|\bj'enleve\b|\bje (?:l'|les )?(?:enleve|retire)\b"
)
_SHOW = _rx(
    r"\bje (?:te |vous )?(?:le |la |les |l')?(?:montre|surligne|entoure|pointe)\b"
    r"|\bregarde (?:ici|la,|la\b|au tableau|sur le tableau|ce que j'ai)"
)
_BACK = _rx(
    r"\b(?:je reviens|on revient|revenons|on retourne|je retourne|on recommence|je recommence"
    r"|on reprend|je reprends|reprenons) (?:a |au |depuis |)(?:l'etape|la partie|le debut|debut)"
    r"(?: (\d+))?"
)
_STEP = _rx(r"\betape (\d+)\b")
_NEXT_STEP = _rx(
    r"\b(?:l'etape suivante|la prochaine etape|on passe a l'etape|passons a l'etape)\b"
)
_BOARD_REF = _rx(
    r"\b(?:comme (?:c'est |je l'ai |on l'a |)(?:ecrit|note|marque)|(?:ecrit|note) au tableau"
    r"|regarde (?:le|au|sur le) tableau|ce qui est (?:ecrit|au tableau))"
)


def announced(
    out: _Decided,
    state: PresentationState | None,
    *,
    back: int = 0,
    forward: int = 0,
    acts: list[dict] | None = None,
    wipe: bool = False,
) -> str:
    """2 and 3. Each announcement carried by what the code executes; the resume point right."""
    names = {a.get("nom") for a in acts or []}
    said = flat(out.dit)
    # Q1: « j'écris plus gros » is the size of the writing (`ecriture`), nothing to write
    resized = "ecriture" in names or bool(out.taille)
    written = out.forme in ("tableau", "autrement") or out.ecrire.strip() or resized
    if _WRITE.search(said) and not written:
        return (
            "écriture annoncée sans rien d'écrit : forme « tableau » avec `ecrire`, "
            "ou ne l'annonce pas"
        )
    erased = out.effacer or wipe or out.remettre or names & {"effacer", "effacer_tout", "annuler"}
    if _ERASE.search(said) and not erased:
        return (
            "effacement annoncé sans élément effacé : porte-le dans `tableau`, ou ne l'annonce pas"
        )
    shown = out.montrer or names & {"surligner", "couleur"} or out.forme in ("tableau", "autrement")
    if _SHOW.search(said) and not shown:
        return "élément montré sans `montrer` : donne son id de <tableau>, ou ne l'annonce pas"
    have = {v.id for v in state.tableau} if state is not None else None
    if have is not None and (gone := [i for i in out.montrer if i not in have]):
        return f"montrer un élément absent du tableau : {gone[0][:40]}"
    total = state.etapes if state is not None else 0
    at = state.etape if state is not None else 0
    for text, where in ((said, "dit"), (flat(out.transition), "transition")):
        for n in (int(x) for x in _STEP.findall(text)):
            if total and not 1 <= n <= total:
                return f"étape {n} absente du plan ({total} étapes) dans `{where}`"
    for text in (said, flat(out.transition)):
        m = _BACK.search(text)
        if m is None:
            continue
        n = int(m.group(1)) if m.group(1) else (1 if "debut" in m.group(0) else 0)
        moved = back or forward
        if n and moved and n != moved:
            return f"retour annoncé à l'étape {n}, exécuté à l'étape {moved}"
        if not moved and n and n != at:
            return (
                f"retour annoncé à l'étape {n} sans retour exécuté "
                f"(la leçon reprend à l'étape {at})"
            )
    transition = flat(out.transition)
    resumed = back or forward or at
    for n in (int(x) for x in _STEP.findall(transition)):
        if resumed and n != resumed:
            return f"reprise annoncée à l'étape {n}, la leçon reprend à l'étape {resumed}"
    if _NEXT_STEP.search(transition) and not (out.inutile or forward):
        return "reprise annoncée à l'étape suivante alors que l'étape en cours continue"
    if state is not None and at and not state.tableau and _BOARD_REF.search(said):
        return "renvoi au tableau alors que rien n'y est écrit"
    return ""


_YES = _rx(
    r"^(?:oui|exact|exactement|bravo|tres bien|parfait|bonne reponse"
    r"|c'est (?:bien )?(?:juste|ca|correct|exact))\b"
)
_NO = _rx(
    r"^(?:non\b|pas (?:tout a fait|exactement|vraiment|encore)|ce n'est pas|c'est faux"
    r"|pas tout|presque|attention)"
)


def verdict_words(out: _Decided, known: str) -> str:
    """4. The first words agree with the verdict (the code's, else the model's)."""
    verdict = known or out.verdict
    if not verdict or (not known and "reponse_eleve" not in out.intentions):
        return ""
    first = flat(out.dit)
    if verdict == "juste" and _NO.search(first) and not first.startswith("presque"):
        return "réponse juste dite fausse : le début de `dit` contredit le verdict juste"
    if verdict == "faux" and _YES.search(first):
        return "réponse fausse dite juste : le début de `dit` contredit le verdict faux"
    return ""


# R11 (essai du 10/12 18 h 28, point 73): « Non » opens only the answer to a false statement
_LEADING_NO = _rx(r"^\s*non(?!\s+seulement)\b\s*[,.!:;…–—-]*\s*", re.I)
_INTERROGATIVE = _rx(
    r"^(?:pourquoi|comment|combien|quand|quel|quelle|quels|quelles|qu'est|c'est quoi|ca veut"
    r"|est-ce|est ce|a quoi|d'ou|ou |que |qui |quoi|explique|tu peux|peux-tu|on peut)"
)


def asks(out: _Decided, heard: str) -> bool:
    """The student asked a question (not an answer judged, nor an objection)."""
    if "objection" in out.intentions or "reponse_eleve" in out.intentions:
        return False
    return "question_cours" in out.intentions or _question_words(heard)


def _question_words(heard: str) -> bool:
    """The words heard read as a question (a « ? », or an interrogative opening)."""
    return heard.rstrip().endswith("?") or _INTERROGATIVE.search(flat(heard)) is not None


def without_no(out: _Decided, heard: str, known: str = "") -> str | None:
    """R11: `dit` without its leading « Non » when it answers a question of the student (a
    question is never answered « non » : « non » is kept for a false statement or a wrong
    answer); None when nothing changes."""
    if (known or out.verdict) == "faux" or not asks(out, heard):
        return None
    m = _LEADING_NO.match(out.dit or "")
    if m is None:
        return None
    rest = out.dit[m.end() :]
    return rest[:1].upper() + rest[1:] if rest else None


def overlap(a: set[str], b: set[str]) -> float:
    return len(a & b) / max(1, min(len(a), len(b)))


def repeated(out: _Decided, state: PresentationState | None, heard: str) -> str:
    """5. An answer of the recent exchanges said again."""
    if state is None or not state.echanges or "repeter" in out.actions:
        return ""
    if re.search(r"\b(repete|redis|redire|encore une fois|tu peux repeter)", flat(heard)):
        return ""
    mine = keywords(out.dit)
    if len(mine) < 6:
        return ""
    for turn in state.echanges:
        theirs = keywords(turn.tuteur)
        if len(theirs) >= 6 and overlap(mine, theirs) >= 0.8:
            return "redit une réponse déjà donnée dans les échanges récents : prends un autre angle"
    return ""


def check(
    out: _Decided,
    state: PresentationState | None,
    heard: str,
    *,
    back: int = 0,
    forward: int = 0,
    acts: list[dict] | None = None,
    wipe: bool = False,
) -> str:
    """The first cause found ("" when coherent)."""
    if out.forme == "refus" or out.reponse == "taire":
        return ""
    known = state.verdict if state is not None else ""
    return (
        announced(out, state, back=back, forward=forward, acts=acts, wipe=wipe)
        or verdict_words(out, known)
        or beside(out, state, heard)
        or repeated(out, state, heard)
    )


def soft(cause: str) -> bool:
    return any(cause.startswith(s) for s in SOFT)


def early_ok(first: str, state: PresentationState | None, heard: str = "") -> bool:
    """The first sentence may be said before the decision is whole: nothing in it the checks
    could refuse later (an announcement, a step, a verdict word against the code's). R11: never
    a « Non » said early to a question (the code takes it out of the decision)."""
    said = flat(first)
    if heard and _LEADING_NO.match(first) and _question_words(heard):
        return False
    if any(p.search(said) for p in (_WRITE, _ERASE, _SHOW, _BACK, _STEP, _BOARD_REF)):
        return False
    known = state.verdict if state is not None else ""
    if known == "faux" and _YES.search(said):
        return False
    return not (known == "juste" and _NO.search(said))


def referent(
    out: _Decided,
    state: PresentationState | None,
    about: str,
    *,
    recent: bool,
    back: int = 0,
    forward: int = 0,
    acts: list[dict] | None = None,
) -> str:
    """6. R16: what refers to the last answer of the tutor (`about`: « reponse », « etape »,
    « doute » or "" ; `recent`: that answer is at most 2 tours old)."""
    if out.forme in ("refus", "recentrer") or out.reponse == "taire":
        return ""
    last = state.dernier if state is not None else None
    if about == "doute":
        if state is not None and state.precision:
            return (
                "question de précision déjà posée : ne la repose pas, sa demande porte sur ta "
                "dernière réponse (`porte` « reponse »)"
            )
        if not recent or last is None:
            return (
                "question de précision sans réponse récente : la demande porte sur l'étape "
                "(`porte` « etape »)"
            )
        moved = back or forward or out.reprise == "replanifier" or out.inutile
        if out.forme != "orale" or acts or moved or out.ecrire.strip() or out.effacer:
            return "question de précision avec une action : pose seulement la question"
        said = flat(out.dit)
        if not said.rstrip().endswith("?") or " ou " not in f" {said} ":
            return (
                "question de précision qui ne nomme pas les deux choix (« … l'explication sur "
                "X, ou toute l'étape ? »)"
            )
        if out.reprise not in ("attendre", "hold"):
            return f"question de précision avec la reprise {out.reprise}"
        return ""
    if about != "reponse":
        return ""
    if not recent or last is None:
        return (
            "la dernière réponse date de plus de 2 tours : la demande sans objet porte sur "
            "l'étape en cours (`porte` « etape »)"
        )
    if back or forward or out.reprise == "replanifier":
        return (
            "retour à une étape ou plan réécrit alors que la demande porte sur ta dernière "
            "réponse : écris cette réponse, sans revenir au début de l'étape"
        )
    if out.forme == "autrement":
        return (
            "« autrement » réexplique l'étape : ta dernière réponse se réexplique à l'oral "
            "autrement, ou au tableau (forme « tableau »)"
        )
    if out.forme == "tableau":
        wanted = keywords(" ".join([last.tuteur, last.objet]))
        have = keywords(" ".join([out.ecrire, out.dit]))
        need = 2 if len(wanted) >= 4 else 1
        if wanted and len(wanted & have) < need:
            what = (last.objet or last.tuteur)[:80]
            return (
                "tableau sans les mots de la dernière réponse : `ecrire` reprend l'explication "
                f"que tu viens de donner (« {what} »), pas l'étape"
            )
    return ""
