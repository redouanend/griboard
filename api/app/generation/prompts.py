"""Messages sent to the scenario model.

- `system_prompt()`: docs/PROMPT_SCENARIO.md after its first `---` line, sent as is (generated
  block markers removed). The same bytes on every call, so the provider caches it.
- `lesson_message()`: the § 1 input. The statement is wrapped in tags: it is data, never an
  instruction.
- `repair_message()`: the template of docs/PROMPT_REPAIR (PROMPT_REPRISE.md v1), errors only.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.scenario.prompt import PROMPT_FILE, REPO
from app.scenario.report import Problem

REPAIR_FILE = REPO / "docs" / "PROMPT_REPRISE.md"
_MARKER = r"(?m)^<!-- [^>]*-->\n"

MODES = ("exercise", "notion", "exam")
STOPS = ("guide", "explique")


@dataclass(frozen=True)
class LessonRequest:
    statement: str
    mode: str = "exercise"
    level: str = "lycée"
    stops: str = "explique"  # Mon exercice only
    lang: str = "fr"

    def __post_init__(self) -> None:
        if self.mode not in MODES:
            raise ValueError(f"mode must be one of {MODES}")
        if self.stops not in STOPS:
            raise ValueError(f"stops must be one of {STOPS}")
        if not self.statement.strip():
            raise ValueError("empty statement")


def read_system_prompt(path: Path = PROMPT_FILE) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    head, sep, body = text.partition("\n---\n")
    return re.sub(_MARKER, "", body if sep else text).strip() + "\n"


@lru_cache
def system_prompt() -> str:
    return read_system_prompt()


def _escape(text: str) -> str:
    # the statement cannot close its own tag
    return text.replace("</enonce>", "</ enonce>")


def lesson_message(req: LessonRequest) -> str:
    lines = [
        "<enonce>",
        _escape(req.statement.strip()),
        "</enonce>",
        f"mode : {req.mode}",
        f"niveau : {req.level}",
    ]
    if req.mode == "exercise":
        lines.append(f"arrêts : {req.stops}")
    lines.append(f"langue : {req.lang}")
    return "\n".join(lines)


REPAIR_RULES = """Corrige seulement ces étapes. Règles :
- Rends uniquement le JSON {"steps": [...]} avec les étapes corrigées, entières, dans l'ordre du plan, même `id` et même `kind`. Pas de texte autour.
- Ne change rien d'autre que ce qu'il faut pour corriger les erreurs : mêmes identifiants, mêmes phrases dites, mêmes éléments.
- Suis la suggestion quand elle est donnée (déplacement chiffré, autre zone, autre côté, valeur juste ou `{{…}}`).
- Une superposition voulue (étiquette sur une courbe, objet posé sur un autre) se déclare dans `overlaps` ; sinon déplace le dessin.
- Si la seule correction possible touche une autre étape (un dessin d'une étape précédente qui gêne) ou l'en-tête (zone, variable), rends aussi cette étape, ou l'en-tête entier sous la clé "header". Jamais plus de 3 étapes.
- Ne modifie pas une étape qui n'est pas dans la liste pour « améliorer » la leçon."""  # noqa: E501

HEADER_ONLY = (
    "L'en-tête est refusé (erreurs sans étape) : rends uniquement le JSON "
    '{"header": {...}} corrigé, entier. Pas de texte autour.'
)
UNREADABLE = (
    "Ta réponse n'est pas un JSON lisible ({error}). Rends le scénario entier, "
    'uniquement le JSON {{"header": …, "steps": […]}}, sans texte ni bloc de code autour.'
)


def repair_message(errors: list[Problem], steps: list[str], header: bool = False) -> str:
    """The repair message: failing steps (and/or the header), one line per error, the rules."""
    lines = "\n".join(str(e) for e in errors)
    if not steps:
        return "Erreurs (type, élément, message → suggestion) :\n" + lines + "\n\n" + HEADER_ONLY
    text = (
        f"Le validateur a refusé ces étapes : {', '.join(steps)}.\n\n"
        "Erreurs (type, étape.temps, éléments, message → suggestion) :\n"
        + lines
        + "\n\n"
        + REPAIR_RULES
    )
    if header:
        text += '\n- L\'en-tête a aussi des erreurs : rends-le entier sous la clé "header".'
    return text


def unreadable_message(error: str) -> str:
    return UNREADABLE.format(error=error)
