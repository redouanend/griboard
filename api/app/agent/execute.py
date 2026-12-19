"""AG1: the agent's tools carried out, in the order the model called them, on the lesson's
state (`FilSession`, `FilGenerator`). Each call gives the browser its effect (`effet`, read by
the lesson screen with what it already knows how to do: board acts, a new plan, a step gone
back to, a mini-step) and the agent a one-line result for its next turn (« fait »,
« impossible : … »). The changes of plan reuse `FilGenerator.replan` / `skip_rest`, always with
the step being played cut at once (`skip=True`): never « after the step »."""

from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from app.agent import tools as T
from app.generation import actions as register
from app.generation.prompts import is_mini
from app.providers.llm import ToolCall
from app.scenario.titres import programme_lines

# starts the mini-step that writes `quoi` now (the step being played cut at its beat); False
# when it could not start
StartMini = Callable[[str, str, str], bool]


@dataclass
class Outcome:
    """What the tools of one turn did, for the end of the turn (`fin`)."""

    plan: dict | None = None  # a new plan (`replan` / `skip_rest`), with its cut step
    back: str | None = None  # the id of the step played again from its start
    mini: bool = False  # a mini-step is being written (`ecrire`)
    acts: list[dict] = field(default_factory=list)  # board acts of the register, checked
    resume: str = "auto"  # auto, attendre, hold, replanifier (the browser's `reprise`)
    actions: list[str] = field(default_factory=list)  # pause, ralentir, accelerer
    question: str = ""  # asked by `attendre_eleve`
    quick: list[str] = field(default_factory=list)
    refused: bool = False
    category: str = ""
    impossible: str = ""  # the first sentence of a tool that could not be done
    results: list[dict] = field(default_factory=list)  # {"nom", "resultat"} in order


@dataclass
class Done:
    """One call carried out: the line sent to the browser and the agent's one-line result."""

    name: str
    args: dict
    effect: dict
    result: str

    def line(self) -> dict:
        return {"type": "outil", "nom": self.name, "args": self.args, "effet": self.effect}


class Executor:
    def __init__(
        self,
        session: Any,
        generator: Any,
        after: str,
        beat: int | None,
        context: register.Context,
        playing: bool,
        start_mini: StartMini,
        late: Callable[[], bool] = lambda: False,
    ) -> None:
        self.session = session
        self.generator = generator
        self.after = after
        self.beat = beat
        self.context = context
        self.playing = playing
        self.start_mini = start_mini
        self.late = late
        self.out = Outcome()
        self.calls = 0
        self.said: list[str] = []  # the sentences said before the call (the mini-step's hint)
        self.replanned = False  # one change of plan per turn

    async def run(self, call: ToolCall) -> Done:
        self.calls += 1
        parsed = T.parse(call)
        if self.calls > T.MAX_CALLS:
            done = Done(parsed.name, {}, {}, "impossible : trop d'outils dans ce tour")
        elif parsed.args is None:
            done = Done(parsed.name, {}, {}, f"impossible : {parsed.why}")
        elif self.late():  # C3: the student spoke again: nothing more is done
            done = Done(parsed.name, {}, {}, "interrompu : l'élève a reparlé")
        else:
            args = parsed.args.model_dump()
            handler: Callable[[Any], Awaitable[tuple[dict, str]]] = getattr(self, f"_{parsed.name}")
            effect, result = await handler(parsed.args)
            done = Done(parsed.name, args, effect, result)
        self.out.results.append({"nom": done.name, "resultat": done.result})
        return done

    # --- board --------------------------------------------------------------------------------

    def _impossible(self, why: str) -> tuple[dict, str]:
        self.out.impossible = self.out.impossible or why
        return {}, f"impossible : {why}"

    def _acts(self, acts: list[register.Act]) -> tuple[dict, str]:
        kept, why = register.check(acts, self.context)
        board = register.board_acts(kept)
        if not board:
            return self._impossible(why or "rien à faire au tableau")
        self.out.acts += board
        return {"tableau": board}, "fait"

    async def _effacer(self, args: T.Effacer) -> tuple[dict, str]:
        if args.tout:
            return self._acts([register.Act(nom="effacer_tout")])
        if not args.cible:
            return self._impossible("quoi effacer ?")
        return self._acts([register.Act(nom="effacer", cible=args.cible)])

    async def _surligner(self, args: T.Surligner) -> tuple[dict, str]:
        acts = [register.Act(nom="surligner", cible=args.cible)]
        if args.couleur:
            acts.append(register.Act(nom="couleur", cible=args.cible, valeur=args.couleur))
        return self._acts(acts)

    async def _ecrire(self, args: T.Ecrire) -> tuple[dict, str]:
        if self.out.mini:
            return self._impossible("une écriture est déjà en cours")
        if not self.playing:
            return self._impossible("aucune étape n'est en cours")
        if not self.start_mini(args.quoi, args.genre, " ".join(self.said)):
            return self._impossible("le tableau n'a pas pu commencer")
        self.out.mini = True
        return {"ecrire": {"quoi": args.quoi, "genre": args.genre}}, "écriture commencée"

    # --- programme ------------------------------------------------------------------------------

    def _main(self) -> list:
        header = self.session.header
        return programme_lines(header.plan) if header is not None else []

    def _current(self) -> str:
        """The programme's step being played (a mini-step: the step it belongs to)."""
        return self.session.origin.get(self.after, self.after)

    async def _programme_aller(self, args: T.ProgrammeAller) -> tuple[dict, str]:
        main = self._main()
        if not 1 <= args.etape <= len(main):
            return self._impossible(f"il n'y a pas d'étape {args.etape}")
        if self.replanned:
            return self._impossible("le programme a déjà changé dans ce tour")
        target = main[args.etape - 1]
        reached = any(s.id == target.id for s in self.session.steps)
        if reached or target.id == self._current():
            # played already (or being played): played again from its start, at once
            self.out.back = target.id
            self.out.resume = "auto"
            return {"revenir": target.id}, f"étape {args.etape} rejouée depuis son début"
        if not self.playing:
            return self._impossible("aucune étape n'est en cours")
        titles = [p.title for p in main[args.etape - 1 :]]
        before = self.generator.remaining(self.session, self.after)
        plan = await self.generator.replan(
            self.session, self.after, titles, cut=self.beat, skip=True
        )
        if plan is None:
            return self._impossible("le programme n'a pas pu changer")
        plan["saut"] = {"de": self.after, "avant": before, "apres": titles}
        self._replanned(plan)
        return {"plan": True}, f"on va à l'étape {args.etape}"

    async def _programme_refaire(self, args: T.ProgrammeRefaire) -> tuple[dict, str]:
        if self.replanned:
            return self._impossible("le programme a déjà changé dans ce tour")
        if self.session.header is None or not self.after:
            return self._impossible("la leçon n'a pas encore commencé")
        plan = await self.generator.replan(
            self.session,
            self.after,
            args.etapes,
            args.titre,
            cut=self.beat if self.playing else None,
            skip=True,  # AG1: the step being played always stops at once
        )
        if plan is None:
            return self._impossible("le programme n'a pas pu changer")
        effect: dict = {"plan": True}
        if not args.garder_tableau and self.context.visible:
            effect |= self._acts([register.Act(nom="effacer_tout")])[0]
        self._replanned(plan)
        return effect, "nouveau programme : " + " ; ".join(args.etapes)

    def _replanned(self, plan: dict) -> None:
        self.replanned = True
        self.out.plan = plan
        self.out.resume = "replanifier"

    # --- rhythm ---------------------------------------------------------------------------------

    async def _attendre_eleve(self, args: T.AttendreEleve) -> tuple[dict, str]:
        question = args.question.strip()
        if not question.endswith("?"):
            question = question.rstrip(".!… ") + " ?"
        self.out.question = question
        self.out.quick = list(args.reponses_rapides)
        if self.out.resume != "replanifier":
            self.out.resume = "attendre"
        effect = {"attendre": question, "reponses_rapides": self.out.quick}
        return effect, "en attente de la réponse de l'élève"

    async def _reprendre(self, args: T.Reprendre) -> tuple[dict, str]:
        if args.ou == "debut_etape":
            current = self._current()
            if not current or is_mini(current):
                return self._impossible("aucune étape à reprendre")
            self.out.back = current
            self.out.resume = "auto"
            return {"revenir": current}, "l'étape reprend depuis son début"
        if args.ou == "etape_suivante":
            if self.replanned:
                return self._impossible("le programme a déjà changé dans ce tour")
            plan = await self.generator.skip_rest(self.session, self.after, self.beat)
            if plan is None:
                return self._impossible("pas d'étape suivante à prendre maintenant")
            self._replanned(plan)
            return {"plan": True}, "on passe à l'étape suivante"
        if self.out.resume not in ("replanifier",):
            self.out.resume = "auto"
        return {"reprendre": args.ou}, "la leçon reprend là où elle était"

    async def _pause(self, args: T.Pause) -> tuple[dict, str]:
        if "pause" not in self.out.actions:
            self.out.actions.append("pause")
        self.out.resume = "hold"
        return {"pause": True}, "leçon en pause"

    async def _vitesse(self, args: T.Vitesse) -> tuple[dict, str]:
        step = {"plus_lent": "ralentir", "plus_vite": "accelerer"}.get(args.valeur)
        if step and step not in self.out.actions:
            self.out.actions.append(step)
        return {"vitesse": args.valeur}, "vitesse changée" if step else "vitesse normale"

    async def _refuser(self, args: T.Refuser) -> tuple[dict, str]:
        self.out.refused = True
        self.out.category = args.categorie
        return {"refus": True}, "demande refusée"
