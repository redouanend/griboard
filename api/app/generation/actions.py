"""C2 (DECISIONS 10/12 14 h 30): the register of the actions the code carries out for the tutor.

One typed list, the tutor's hands, never a list of sentences: the model deciding an
intervention is shown only the actions available in the present state (with what each does,
no wording of the student), picks none, one or several (`tableau` of its decision), and the
code checks each one against that state before anything is done. The browser carries them out
at the end of the sentence said; each one that changes the board is a transaction of its
history (undo / redo, `web/src/lib/lesson/actions.ts`). An action that cannot be done is said
in one sentence (`impossible`), never announced as done.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator

Arg = Literal["", "etape", "cible", "valeur"]


@dataclass(frozen=True)
class Spec:
    nom: str
    effet: str  # what it does, for the model (never a sentence of the student)
    arg: Arg = ""
    valeurs: tuple[str, ...] = ()
    board: bool = False  # changes the board: one transaction of the history
    ready: bool = True  # carried out by the code (False: never shown to the model)


COLORS = ("rouge", "bleu", "vert", "orange", "violet", "noir")
SIZES = ("plus", "moins")

REGISTER: tuple[Spec, ...] = (
    Spec(
        "etape",
        "aller à l'étape N du plan (déjà commencée : rejouée depuis son début, le tableau "
        "comme avant elle ; à venir : les étapes d'avant sont sautées, le plan avance)",
        "etape",
    ),
    Spec("precedente", "revenir au début de l'étape d'avant", board=False),
    Spec("suivante", "finir l'étape en cours à la fin de ta phrase et passer à la suivante"),
    Spec("effacer_tout", "effacer tout ce qui est visible (le programme reste)", board=True),
    Spec("effacer", "effacer l'élément `cible` (un id de <tableau>)", "cible", board=True),
    Spec(
        "annuler",
        "défaire la dernière modification du tableau faite pour l'élève (effacement, taille, "
        "surlignage, couleur)",
        board=True,
    ),
    Spec("retablir", "refaire la dernière modification défaite", board=True),
    Spec(
        "ecriture",
        "écrire plus gros (`valeur` plus) ou plus petit (moins) pour toute la suite de la leçon",
        "valeur",
        SIZES,
        board=True,
    ),
    Spec("surligner", "surligner l'élément `cible` (un id de <tableau>)", "cible", board=True),
    Spec(
        "couleur",
        "changer la couleur de l'élément `cible` (`valeur` : " + ", ".join(COLORS) + ")",
        "cible",
        COLORS,
        board=True,
    ),
    # registered, not carried out yet (C2: noted in ETAT): never shown to the model
    Spec("agrandir", "agrandir l'élément `cible`", "cible", board=True, ready=False),
    Spec("schema", "ajouter un schéma au tableau principal", board=True, ready=False),
    Spec("redessiner", "redessiner le schéma `cible`", "cible", board=True, ready=False),
)
BY_NAME = {s.nom: s for s in REGISTER}
MAX_ACTS = 4


class Act(BaseModel):
    """One action of a decision (lenient: unknown fields dropped, checked by `check`)."""

    nom: str = Field(default="", max_length=20)
    etape: int = Field(default=0, ge=0, le=99)
    cible: str = Field(default="", max_length=60)
    valeur: str = Field(default="", max_length=20)

    @field_validator("nom", "cible", "valeur", mode="before")
    @classmethod
    def _text(cls, value: Any) -> str:
        return str(value or "").strip()[:60]

    @field_validator("etape", mode="before")
    @classmethod
    def _int(cls, value: Any) -> int:
        try:
            return max(0, min(99, int(value or 0)))
        except (TypeError, ValueError):
            return 0


@dataclass
class Context:
    """The state the actions are checked against (what the browser said it shows)."""

    step: int = 0  # the step begun, from 1 (0: unknown)
    steps: int = 0  # steps of the plan
    visible: tuple[str, ...] = ()  # ids on the board
    undo: bool = False  # the history has something to undo
    redo: bool = False  # ... to redo


def context_of(state: Any) -> Context:
    if state is None:
        return Context()
    return Context(
        step=state.etape,
        steps=state.etapes,
        visible=tuple(v.id for v in state.tableau),
        undo=bool(getattr(state, "annulable", False)),
        redo=bool(getattr(state, "retablissable", False)),
    )


def available(ctx: Context) -> list[Spec]:
    """The actions that can be done now (never one that is not carried out)."""
    out: list[Spec] = []
    for s in REGISTER:
        if not s.ready:
            continue
        if s.nom == "etape" and ctx.steps < 2:
            continue
        if s.nom == "precedente" and ctx.step < 2:
            continue
        if s.nom == "suivante" and not (ctx.step and ctx.step < ctx.steps):
            continue
        if s.arg == "cible" and not ctx.visible:
            continue
        if s.nom == "effacer_tout" and not ctx.visible:
            continue
        if s.nom == "annuler" and not ctx.undo:
            continue
        if s.nom == "retablir" and not ctx.redo:
            continue
        out.append(s)
    return out


def block(ctx: Context) -> str:
    """The <actions> block of the intervention message: the available actions only."""
    lines = []
    for s in available(ctx):
        arg = f" (`{s.arg}`)" if s.arg else ""
        lines.append(f"- {s.nom}{arg} : {s.effet}")
    if not lines:
        return ""
    return "<actions>\n" + "\n".join(lines) + "\n</actions>\n"


def check(acts: list[Act], ctx: Context) -> tuple[list[dict], str]:
    """The actions kept (in order, duplicates and contrary ones out) and the sentence said for
    the first one that cannot be done ("" when all can)."""
    names = {s.nom for s in available(ctx)}
    kept: list[dict] = []
    seen: set[tuple] = set()
    impossible = ""
    for a in acts[:MAX_ACTS]:
        spec = BY_NAME.get(a.nom)
        why = ""
        if spec is None or not spec.ready:
            why = "Ça, je ne sais pas encore le faire au tableau."
        elif a.nom not in names:
            why = _unavailable(a.nom, ctx)
        elif spec.arg == "etape" and not 1 <= a.etape <= ctx.steps:
            why = (
                f"Il n'y a pas d'étape {a.etape} dans cette leçon."
                if a.etape
                else ("Je ne sais pas à quelle étape aller.")
            )
        elif spec.arg == "cible" and a.cible not in ctx.visible:
            why = "Je ne trouve pas cet élément au tableau."
        elif spec.valeurs and a.valeur not in spec.valeurs:
            why = (
                "Je n'ai pas cette couleur."
                if spec.nom == "couleur"
                else "Je n'ai pas compris la taille voulue."
            )
        if why:
            impossible = impossible or why
            continue
        item: dict[str, Any] = {"nom": a.nom}
        if spec.arg == "etape":
            item["etape"] = a.etape
        if spec.arg == "cible":
            item["cible"] = a.cible
        if spec.valeurs:
            item["valeur"] = a.valeur
        key = tuple(sorted(item.items()))
        if key in seen:
            continue
        seen.add(key)
        kept.append(item)
    moves = [k for k in kept if k["nom"] in ("etape", "precedente", "suivante")]
    if len(moves) > 1:  # one move of the lesson at most: the first
        kept = [k for k in kept if k not in moves[1:]]
    return kept, impossible


def _unavailable(name: str, ctx: Context) -> str:
    if name == "annuler":
        return "Il n'y a rien à annuler."
    if name == "retablir":
        return "Il n'y a rien à rétablir."
    if name == "precedente":
        return "On est déjà à la première étape."
    if name == "suivante":
        return "C'est déjà la dernière étape."
    if name in ("effacer_tout", "effacer", "surligner", "couleur"):
        return "Le tableau est vide."
    return "Ça, je ne peux pas le faire maintenant."


def legacy(out: Any) -> list[Act]:
    """R10's own fields of a decision (`revenir`, `effacer_tout`, `remettre`, `taille`), read
    as actions of the register (a model may still give them)."""
    acts: list[Act] = []
    if getattr(out, "revenir", 0):
        acts.append(Act(nom="etape", etape=out.revenir))
    if getattr(out, "effacer_tout", False):
        acts.append(Act(nom="effacer_tout"))
    if getattr(out, "remettre", False):
        acts.append(Act(nom="annuler"))
    if getattr(out, "taille", ""):
        acts.append(Act(nom="ecriture", valeur=out.taille))
    return acts


def moves_of(kept: list[dict], ctx: Context) -> tuple[int, int, bool]:
    """(step to go back to, step to go forward to, skip the rest of the step) of the actions."""
    for k in kept:
        if k["nom"] == "precedente":
            return ctx.step - 1, 0, False
        if k["nom"] == "suivante":
            return 0, 0, True
        if k["nom"] == "etape":
            n = k["etape"]
            if ctx.step and n > ctx.step:
                return 0, n, False
            return n, 0, False
    return 0, 0, False


def board_acts(kept: list[dict]) -> list[dict]:
    """The actions the browser carries out on the board (moves of the lesson apart)."""
    return [k for k in kept if BY_NAME[k["nom"]].board]
