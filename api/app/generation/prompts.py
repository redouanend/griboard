"""Messages sent to the scenario model.

- `system_prompt()`: docs/PROMPT_SCENARIO.md after its first `---` line, sent as is (generated
  block markers removed). The same bytes on every call, so the provider caches it.
- `lesson_message()`: the § 1 input. The statement is wrapped in tags: it is data, never an
  instruction.
- `repair_message()`: the template of docs/PROMPT_REPAIR (PROMPT_REPRISE.md v1), errors only.
- Duo mode (S08c): `architect_prompt()` = scenario prompt + docs/PROMPT_PLAN.md,
  `executor_prompt()` = scenario prompt + docs/PROMPT_EXECUTANT.md (each file after its first
  `---` line); the messages that give the executor the plan section by section, its repairs
  (with the plan of the step) and the escalation of one step to the architect.
"""

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from app.scenario.prompt import PROMPT_FILE, REPO
from app.scenario.report import Problem

REPAIR_FILE = REPO / "docs" / "PROMPT_REPRISE.md"
PLAN_FILE = REPO / "docs" / "PROMPT_PLAN.md"
EXECUTOR_FILE = REPO / "docs" / "PROMPT_EXECUTANT.md"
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


def read_addition(path: Path) -> str:
    """An addition to the scenario prompt: the file after its first `---` line."""
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    head, sep, body = text.partition("\n---\n")
    return (body if sep else text).strip() + "\n"


def combined_prompt(addition: Path, base: Path = PROMPT_FILE) -> str:
    return read_system_prompt(base) + "\n---\n\n" + read_addition(addition)


@lru_cache
def architect_prompt() -> str:
    return combined_prompt(PLAN_FILE)


@lru_cache
def executor_prompt() -> str:
    return combined_prompt(EXECUTOR_FILE)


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
- Suis la suggestion quand elle est donnée (déplacement chiffré dans la figure, autre côté, valeur juste ou `{{…}}`).
- Le cahier range les blocs : ne donne jamais de position hors d'une figure. Un dessin qui ne tient pas : **agrandis la figure** (`w`, `h`, au plus 600 × 560, ou `"large": true` jusqu'à 1552 de large). Une formule trop large pour la colonne : **coupe-la** en deux `math` l'un sous l'autre.
- Une superposition voulue (étiquette sur une courbe, objet posé sur un autre) se déclare dans `overlaps` ; sinon déplace le dessin.
- Si la seule correction possible touche une autre étape (un dessin d'une étape précédente qui gêne) ou l'en-tête (variable, définition), rends aussi cette étape, ou l'en-tête entier sous la clé "header". Jamais plus de 3 étapes.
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


CONTINUE = (
    "Le flux s'est arrêté après l'étape {last}. Écris la suite de la leçon : les étapes "
    "{missing}, dans l'ordre du plan, qui continuent exactement les étapes déjà écrites "
    "({done}) : mêmes éléments, mêmes variables, mêmes figures.\n"
    'Rends le JSON {{"header": …, "steps": […]}} : l\'en-tête recopié tel quel, puis seulement '
    "ces étapes, entières. Ne réécris pas les étapes déjà écrites. Pas de texte autour."
)


def continue_message(done: list[str], missing: list[str]) -> str:
    """S08j: « Réessayer la suite » after a lesson stopped early: write only the missing steps."""
    return CONTINUE.format(last=done[-1], missing=", ".join(missing), done=", ".join(done))


def unreadable_message(error: str) -> str:
    return UNREADABLE.format(error=error)


# --- duo mode (S08c) -----------------------------------------------------------------------


def _plan(text: str) -> str:
    return "<plan>\n" + text.strip().replace("</plan>", "</ plan>") + "\n</plan>"


def executor_first_message(req: LessonRequest, header: str, step: str) -> str:
    """Strategy `etapes`: the input, the plan header and step 1."""
    return (
        lesson_message(req)
        + "\n\nPlan de scène (il arrive étape par étape ; voici l'en-tête et l'étape 1) :\n"
        + _plan(header + "\n" + step)
        + "\n\nÉcris maintenant l'en-tête du scénario et l'étape 1 (id `s1`), uniquement le "
        'JSON {"header": {...}, "steps": [{...}]}. Dans `header.plan`, mets seulement '
        "l'étape s1 : le code ajoute les étapes suivantes à mesure qu'elles arrivent. "
        "Déclare dès l'en-tête toutes les données, variables et symboles du plan."
    )


def executor_step_message(
    num: int, step: str, final: str = "", removed: list[str] | None = None
) -> str:
    """Strategy `etapes`: the plan of step `num` (and the final state for the last one)."""
    text = f"Étape suivante du plan :\n{_plan(step)}"
    if final:
        text += f"\n\nC'est la dernière étape ; état final voulu :\n{_plan(final)}"
    if removed:
        ids = ", ".join(f"`{r}`" for r in removed)
        text += (
            f"\n\nNote : l'étape {ids} a été retirée (impossible à valider) ; ses éléments "
            "n'existent pas au tableau."
        )
    return (
        text + f"\n\nÉcris l'étape {num} (id `s{num}`), uniquement le JSON "
        '{"steps": [{...}]} avec cette seule étape.'
    )


def executor_block_message(req: LessonRequest, plan: str) -> str:
    """Strategy `bloc`: the input and the whole plan."""
    return (
        lesson_message(req)
        + "\n\nPlan de scène :\n"
        + _plan(plan)
        + "\n\nÉcris le scénario entier, uniquement le JSON "
        '{"header": {...}, "steps": [...]}. Les étapes ont pour id `s1`, `s2`… dans l\'ordre '
        "du plan."
    )


def executor_repair_message(errors: list[Problem], step_id: str, step_plan: str) -> str:
    """A repair of one step by the executor, with the plan of that step."""
    return (
        repair_message(errors, [step_id])
        + "\n\nPlan de cette étape (à suivre pour le fond) :\n"
        + _plan(step_plan)
    )


def executor_header_repair_message(errors: list[Problem]) -> str:
    return repair_message(errors, [])


def escalation_message(
    step_id: str,
    step_plan: str,
    errors: list[Problem],
    context: str,
    refused: str,
    with_header: bool = False,
) -> str:
    """The architect writes one step itself, after the executor's failed repairs."""
    lines = "\n".join(str(e) for e in errors)
    shape = (
        '{"header": {...}, "steps": [{...}]} avec l\'en-tête et cette seule étape'
        if with_header
        else '{"steps": [{...}]} avec cette seule étape'
    )
    return (
        f"L'exécutant n'a pas réussi à écrire l'étape `{step_id}` de ton plan, même après ses "
        "reprises. Exceptionnellement, écris toi-même son JSON (section 2 du prompt du "
        "scénario), en suivant ton plan pour le fond et les sections 4 et 5 pour la place. "
        f"Rends uniquement le JSON {shape} (id `{step_id}`). Pas de texte autour.\n\n"
        f"Plan de l'étape :\n{_plan(step_plan)}\n\n"
        f"Scénario déjà validé (en-tête et étapes précédentes) :\n{context}\n\n"
        f"Dernier essai refusé :\n{refused}\n\n"
        f"Erreurs (type, étape.temps, éléments, message → suggestion) :\n{lines}"
    )
