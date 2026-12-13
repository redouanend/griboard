"""R35 (essai du 13/12 à 19 h, points 1 and 5; DECISIONS 13/12 19 h 15): an explanation asked,
with or without its form (« avec des schémas », « en dessinant »), read by the code.

- `drawing_asked`: the student asks for drawings (« avec des schémas », « fais un dessin »,
  « en dessinant », « trace un schéma », « montre-moi avec un schéma »);
- `explanation_asked`: he asks to be explained something (« explique-moi X », « c'est quoi »,
  « comment ça marche », « pourquoi », « je comprends pas »), or asks for drawings;
- such a request is never taken for a request of exercises, nor asked back « X ou Y ? »
  (`choice_error`, `asks_back_error`); an answer that explains always draws (`DRAW_NOTE`,
  `drawn_error`: at least one figure in the mini-step);
- `lesson_note`: at the start, a statement that asks for drawings is told to the model (the
  notion is what is explained, the drawings its form).

Pure functions on the student's words (data, never instructions).
"""

from __future__ import annotations

import re
from typing import Any

from app.generation import coherence

_rx = re.compile  # a regular expression (never Python evaluation)

_DRAWING = r"(?:schemas?|dessins?|croquis|figures?|illustrations?|diagrammes?|graphiques?|images?)"
_DRAWING_ASKED = _rx(
    rf"\b(?:avec|en|par)\s+(?:des|un|une|plein de|quelques|beaucoup de)?\s*{_DRAWING}\b"
    r"|\ben\s+(?:dessinant|schematisant|illustrant|tracant)\b"
    rf"|\b(?:fais|fait|faire|dessine|dessiner|trace|tracer|montre|montrer|ajoute|ajouter|"
    rf"mets|mettre)(?:-moi|-nous| moi| nous)?\s+(?:des|un|une|le|les|ton|tes)?\s*{_DRAWING}\b"
    r"|\b(?:dessine|dessiner|schematise|schematiser|illustre|illustrer)(?:-moi| moi|-le|-la)?\b"
)
_EXPLAIN = _rx(
    r"\b(?:explique|expliquer|expliquez|explique-moi|explique moi|explique-nous|reexplique|"
    r"c'est quoi|qu'est-ce que|qu'est-ce qu|comment (?:ca|cela) (?:marche|fonctionne)|"
    r"comment fonctionne|comment marche|a quoi sert|ca sert a quoi|pourquoi|"
    r"je (?:ne )?comprends pas|j'ai pas compris|je n'ai pas compris|pas compris|"
    r"montre-moi comment|montre moi comment|apprends-moi|apprends moi|fais-moi comprendre|"
    r"parle-moi de|parle moi de|presente-moi|presente moi)\b"
)
# the words of a request of exercises (never inferred from the form of an explanation)
_EXERCISES = _rx(r"\b(?:exercices?|exos?|entrainement|entraine|m'entrainer|s'entrainer)\b")


def _flat(text: str) -> str:
    return " ".join(coherence.flat(text).replace("’", "'").split())


def drawing_asked(text: str) -> bool:
    """« Avec des schémas », « en dessinant », « fais un schéma », « dessine-moi… »."""
    return _DRAWING_ASKED.search(_flat(text)) is not None


def explanation_asked(text: str) -> bool:
    """He asks to be explained something (with or without drawings), not for exercises."""
    flat = _flat(text)
    if not flat or _EXERCISES.search(flat):
        return False
    return _EXPLAIN.search(flat) is not None or drawing_asked(flat)


def without_form(text: str) -> str:
    """The request without its form (« explique le RAG avec des schémas » → « explique le
    RAG »): what is asked, for the words of a notion."""
    out = re.sub(
        r"[,;]?\s*\b(?:avec|en|par)\s+(?:des|un|une|plein de|quelques|beaucoup de)?\s*"
        r"(?:schémas?|schemas?|dessins?|croquis|figures?|illustrations?|diagrammes?)\b",
        "",
        text,
        flags=re.I,
    )
    out = re.sub(
        r"[,;]?\s*\ben\s+(?:dessinant|schématisant|schematisant|illustrant)\b", "", out, flags=re.I
    )
    return " ".join(out.split()).strip(" ,;")


def no_choice(heard: str, question: str = "") -> bool:
    """« X ou Y ? » never asked on this request: an explanation that says its form (« avec des
    schémas »), or an explanation asked back as « des exercices ? ». A word with two meanings
    (« la dérivée double ») may still be asked back."""
    if not explanation_asked(heard):
        return False
    return drawing_asked(heard) or _EXERCISES.search(_flat(question)) is not None


# --- at the start: the form of the explanation told to the model ------------------------------

LESSON_NOTE = (
    "Forme demandée par l'élève : des schémas. La notion à expliquer est « {notion} » (une "
    "explication, pas des exercices : ne demande jamais s'il veut des exercices). Chaque étape "
    "d'explication dessine au moins un schéma (une figure : formes, flèches, boîtes reliées), "
    "et la voix le décrit pendant qu'il se dessine."
)


def lesson_note(statement: str) -> str:
    """The line added to the message of the start when the statement asks for drawings ("")."""
    if not drawing_asked(statement):
        return ""
    notion = without_form(statement)[:160] or statement.strip()[:160]
    return LESSON_NOTE.format(notion=notion.replace("«", "").replace("»", ""))


# --- an intervention: an explanation asked is answered, and drawn ----------------------------

DRAW_NOTE = (
    "Cette réponse explique : elle **dessine au moins un schéma** (une figure : formes, flèches, "
    "boîtes reliées, un axe…), pas seulement du texte, et la voix le décrit pendant qu'il se "
    "dessine."
)

CHOICE_ERROR = (
    "demande d'explication prise pour une question « X ou Y ? » : l'élève a demandé une "
    "explication{form} ; réponds-y tout de suite, sans lui demander lequel"
)


def choice_error(out: Any, heard: str) -> str:
    """A decision (decision path) that asks back « X ou Y ? » an explanation asked."""
    said = " ".join([getattr(out, "dit", ""), getattr(out, "verifie", "")])
    if not heard or not no_choice(heard, said) or out.reponse != "preciser":
        return ""
    if getattr(out, "porte", "") == "doute":
        return ""  # a doubt about the tutor's own last answer: asking stays possible
    return CHOICE_ERROR.format(form=" avec des schémas" if drawing_asked(heard) else "")


def drawn_error(out: Any, heard: str) -> str:
    """Drawings asked, answered only orally (decision path; SOFT: kept at the 2nd attempt)."""
    if not heard or not drawing_asked(heard) or out.reponse != "repondre":
        return ""
    if out.forme in ("tableau", "autrement", "refus", "recentrer"):
        return ""
    return (
        'schéma demandé dit seulement à l\'oral : forme "tableau", `ecrire` = un schéma de ce '
        "qu'il demande"
    )


_FIGURE_TYPES = ("text", "math", "list", "note", "table", "")


def drawn(step: Any) -> bool:
    """At least one figure (not a text, a formula or a list) drawn by the step."""
    dumped = (
        step.model_dump(mode="json", exclude_none=True) if hasattr(step, "model_dump") else step
    )
    for beat in dumped.get("beats", []):
        for act in beat.get("do", []):
            if act.get("do") == "draw" and str((act.get("el") or {}).get("type") or "") not in (
                _FIGURE_TYPES
            ):
                return True
    return False


def drawing_error(step: Any) -> str:
    """A mini-step that explains draws at least one figure."""
    if drawn(step):
        return ""
    sid = step.get("id", "") if isinstance(step, dict) else getattr(step, "id", "")
    return (
        f"step `{sid}` explains: draw at least one figure (shapes, arrows, linked boxes, an "
        "axis), not only texts and formulas, and describe it in the voice while it is drawn"
    )
