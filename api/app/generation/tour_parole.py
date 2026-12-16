"""V2 (« parler d'abord, agir ensuite »): one turn of the student, the speech (a) and the
actions (b) in parallel, put in agreement by the code (c).

    texte final ─ 0. code, no call: end of the lesson, noise / acknowledgement, « je sais
                │    pas » a second time
                ├ (a) speech ─ sentences ─ filter ─ ("phrase", text) at once
                └ (b) actions ─ JSON ─ repaired ─ ("actions", Acted) as soon as known
                  then ("fin", Outcome): the actions and the speech agree (a final question
                  held until (b) is known), and the turn as a `Decision` of the former
                  contract, carried out by the same code as the decision path.

No HTTP, no session: the route (`routes/generation.py`, POST …/intervention/parole) and the
bench of the interventions (`--mode parole`) both use it.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from typing import Any

from app.generation import actions as register
from app.generation import aparte, coherence, demandes, referent, sais_pas
from app.generation.actes import (
    REPAIR_WAITS,
    Acted,
    Actes,
    agree,
    choice_of,
    choice_waits,
    decide_actes,
)
from app.generation.judge import Decision, end_decision, quick_answers
from app.generation.parole import Context, Speech, speak
from app.providers.registry import ModelSpec

# the situations of the cached phrases said by the code for an action done (config/tuteurs.toml)
FAIT_ECRIRE = "fait_ecrire"
FAIT_RETOUR = "fait_retour"
FAIT_PROGRAMME = "fait_programme"

_SPEED = {"ralentir": "ralentir", "accelerer": "accelerer", "repeter": "repeter"}
FIRST_WAIT_S = 4.0  # (b) waits this long at most for the first sentence before an escalation


@dataclass
class Outcome:
    """The turn: what was said, what is done, and how long each part took."""

    decision: Decision
    speech: Speech | None = None
    acted: Acted | None = None
    said: list[str] = field(default_factory=list)
    repairs: list[str] = field(default_factory=list)
    fait: str = ""  # the situation of the cached phrase that announces the action done
    solution: bool = False  # « je sais pas » a second time: the answer explained, no call
    silent: bool = False  # a noise or an acknowledgement: nothing said, no call
    calls: int = 0  # calls to the models (a) + (b) (escalation included)
    ms: dict[str, int] = field(default_factory=dict)


def _decision_only(found: Decision, **more: Any) -> Outcome:
    return Outcome(decision=found, said=[found.said()] if found.said() else [], **more)


def step0(ctx: Context, dont_know_before: int = 0) -> Outcome | None:
    """0. The code decides without a call (unchanged): « non » to « Tu as besoin d'autre
    chose ? », a noise or an acknowledgement (nothing said), « je sais pas » a second time at
    the question awaited (the answer explained)."""
    if (ended := end_decision(ctx.heard, ctx.state)) is not None:
        return Outcome(decision=ended)
    if not demandes.real_sentence(ctx.heard):
        quiet = Decision(
            "orale",
            "",
            reponse="taire",
            resume="auto",
            pedagogie="aucune",
            intentions=["acquiescement"],
        )
        return Outcome(decision=quiet, silent=True)
    if ctx.dont_know and dont_know_before >= 1:
        said = Decision(
            "orale",
            sais_pas.EXPLAINED,
            resume="attendre",
            intentions=["reponse_eleve"],
            verdict="faux",
        )
        return _decision_only(said, solution=True)
    return None


async def run(
    ctx: Context,
    parole: tuple[ModelSpec, Any],
    actes: tuple[ModelSpec, Any],
    escalade: tuple[ModelSpec, Any] | None = None,
    dont_know_before: int = 0,
) -> AsyncIterator[tuple[str, Any]]:
    """("phrase", text) each sentence to say now, ("actions", Acted) once (b) is known, then
    ("fin", Outcome). Never raises."""
    t0 = time.monotonic()
    early = step0(ctx, dont_know_before)
    if early is not None:
        for sentence in early.said:
            yield "phrase", sentence
        yield "fin", early
        return
    queue: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()
    stopped: list[bool] = []
    first: asyncio.Future[str] = asyncio.get_running_loop().create_future()

    def heard_first(sentence: str) -> None:
        if not first.done():
            first.set_result(sentence)

    async def first_sentence() -> str:
        """V2b: the speech's first sentence ("" if none), for (b) before an escalation."""
        try:
            return await asyncio.wait_for(asyncio.shield(first), FIRST_WAIT_S)
        except TimeoutError:
            return ""

    async def speech() -> None:
        try:
            async for item in speak(ctx, *parole, stop=lambda: bool(stopped)):
                if item[0] == "phrase":
                    heard_first(item[1])
                await queue.put(("a", item))
        except Exception as err:  # noqa: BLE001 - speak never raises; a cancel or a bug
            await queue.put(("a", ("fin", Speech(ok=False, cause=f"erreur: {err!r}"[:200]))))
        finally:
            heard_first("")

    async def acting() -> None:
        try:
            found = await decide_actes(
                ctx, *actes, escalade=escalade, first_sentence=first_sentence
            )
            await queue.put(("b", found))
        except Exception as err:  # noqa: BLE001 - no action, the speech is said
            await queue.put(("b", Acted(ok=False, cause=f"erreur: {err!r}"[:200])))

    tasks = [asyncio.create_task(speech()), asyncio.create_task(acting())]
    spoken: Speech | None = None
    acted: Acted | None = None
    told = False  # the actions told (("actions", …)): once the first sentence is known
    held = ""  # a question: said once (b) is known (it may be taken out)
    yielded: list[str] = []
    ms: dict[str, int] = {}
    try:
        while spoken is None or acted is None:
            who, value = await queue.get()
            if who == "b":
                acted = value
                ms["actions"] = int((time.monotonic() - t0) * 1000)
            else:
                kind, item = value
                if kind == "fin":
                    spoken = item
                    ms["parole"] = int((time.monotonic() - t0) * 1000)
                else:
                    if "premiere_phrase" not in ms:
                        ms["premiere_phrase"] = int((time.monotonic() - t0) * 1000)
                    if held:
                        yielded.append(held)
                        yield "phrase", held
                        held = ""
                    if item.rstrip().endswith("?"):
                        held = item
                    else:
                        yielded.append(item)
                        yield "phrase", item
            if acted is not None and not told and (first.done() or spoken is not None):
                # V2b: told once the first sentence is known (a mini-step never begins before
                # it, and never under a « X ou Y ? » that sets it aside)
                told = True
                shown = _as_told(acted, first.result() if first.done() else "", ctx.heard)
                yield "actions", shown
                if shown.actes.writes is not None and not shown.actes.refus:
                    stopped.append(True)  # (a) ends with the sentence in progress
    finally:
        for task in tasks:
            task.cancel()
    final, said, agreed = agree(acted.actes, spoken.said, ctx.heard)
    # R49: an answer to a question of the student never ends on a question (held back until
    # here, never said); a question of precision « X ou Y ? » and an answer awaited are kept
    if ctx.dont_know or (ctx.state is not None and ctx.state.question):
        closing = False
    else:
        said, closing = aparte.said_without_question(said, ctx.heard)
    if closing:
        # nothing waits for the question taken out (a pause asked is kept)
        if final.attendre_reponse is not None and not final.attendre_reponse.pause:
            final.attendre_reponse = None
        agreed = [r for r in agreed if r != REPAIR_WAITS] + [aparte.REPAIR_FINAL_QUESTION]
    acted.actes = final
    for sentence in said:
        if sentence not in yielded:  # the question held, or the sentence put in its place
            yield "phrase", sentence
    if not said and register_draw(final, acted.repairs):
        final.tableau = [a for a in final.tableau if a.nom != "ecrire"]  # R35: nothing said
    repairs = [*acted.repairs, *agreed]
    repairs += [f"phrase retirée : {why}" for _, why in spoken.dropped]
    found = to_decision(ctx, final, said, spoken, acted, repairs)
    if found.ok and not said and not _acts(found):
        # nothing to say and nothing done for a real sentence: never a silence (R28)
        found = Decision(
            "orale",
            "",
            ok=False,
            cost_usd=found.cost_usd,
            latency_s=found.latency_s,
            usage=found.usage,
            cause=spoken.cause or "parole vide",
        )
    outcome = Outcome(
        decision=found,
        speech=spoken,
        acted=acted,
        said=said,
        repairs=repairs,
        fait=fait_of(final, found),
        calls=1 + acted.calls,
        ms=ms,
    )
    yield "fin", outcome


def register_draw(actes: Actes, repairs: list[str]) -> bool:
    """R35: the schema was added by the code (not asked by (b))."""
    from app.generation.actes import REPAIR_DRAW

    return REPAIR_DRAW in repairs and actes.writes is not None


def _as_told(acted: Acted, first: str, heard: str) -> Acted:
    """The actions as told before the end of the speech: under a first sentence « X ou Y ? »
    on a request with two meanings, no writing, going back or new programme (set aside)."""
    if not choice_waits(first, heard) or acted.actes.refus:
        return acted
    from dataclasses import replace

    actes = acted.actes.model_copy(deep=True)
    actes.tableau = [a for a in actes.tableau if a.nom != "ecrire"]
    actes.replanifier = None
    if actes.naviguer is not None and actes.naviguer.vers not in ("pause", "ralentir"):
        actes.naviguer = None
    return replace(acted, actes=actes)


def fait_of(actes: Actes, found: Decision) -> str:
    """The cached phrase that announces the action done (the speech never announces one)."""
    if not found.ok or found.refused:
        return ""
    if found.resume == "replanifier" and found.plan:
        return FAIT_PROGRAMME
    if found.back_to:
        return FAIT_RETOUR
    if found.forme == "tableau":
        return FAIT_ECRIRE
    return ""


def to_decision(
    ctx: Context,
    actes: Actes,
    said: list[str],
    spoken: Speech,
    acted: Acted,
    repairs: list[str],
) -> Decision:
    """The turn as a `Decision` of the former contract: carried out by the same code as the
    decision path (`_answered`: mini-step, new programme, going back, board actions)."""
    state = ctx.state
    text = " ".join(said)
    usage = spoken.usage
    paid = round(spoken.cost_usd + acted.cost_usd, 6)
    latency = max(spoken.latency_s, acted.latency_s)
    if not spoken.ok and not said:
        return Decision(
            "orale",
            "",
            ok=False,
            cost_usd=paid,
            latency_s=latency,
            usage=usage,
            cause=spoken.cause or "parole vide",
        )
    if actes.refus:
        return Decision(
            "recentrer",
            text,
            "garder",
            True,
            paid,
            latency,
            usage,
            refused=True,
            category=actes.refus,
            resume="auto",
            reponse="repondre",
            repairs=repairs,
        )
    write = actes.writes
    nav = actes.naviguer
    plan = actes.replanifier
    wait = actes.attendre_reponse
    acts = [
        register.Act(nom=a.nom, cible=a.cible, valeur=a.valeur, etape=a.etape)
        for a in actes.tableau
        if a.nom != "ecrire"
    ]
    actions: list[str] = []
    if nav is not None:
        if nav.vers in ("etape", "precedente", "suivante"):
            acts.append(register.Act(nom=nav.vers, etape=nav.etape))
        elif nav.vers == "pause":
            actions.append("pause")
        elif nav.vers == "reprendre":
            actions.append("continuer")
        elif nav.vers in _SPEED:
            actions.append(_SPEED[nav.vers])
    reg = register.context_of(state)
    kept, _ = register.check(acts, reg)
    back, forward, skip = register.moves_of(kept, reg)
    board = register.board_acts(kept)
    if wait is not None and wait.pause:
        actions = ["pause", *[a for a in actions if a not in ("pause", "continuer")]]
    if plan is not None and (plan.plan or plan.titre):
        resume = "replanifier"
    elif "pause" in actions:
        resume = "hold"
    elif wait is not None or text.rstrip().endswith("?"):
        resume = "attendre"
    else:
        resume = "auto"
    choice = bool(said) and said[-1].rstrip().endswith("?") and " ou " in f" {said[-1]} "
    about = _about(ctx, write.quoi if write is not None else None, choice)
    found = Decision(
        "tableau" if write is not None else "orale",
        text,
        "reecrire" if resume == "replanifier" else "garder",
        True,
        paid,
        latency,
        usage,
        intentions=[],
        reponse="preciser" if choice else "repondre",
        pedagogie="directe",
        resume=resume,
        actions=list(dict.fromkeys(actions)),
        write=write.quoi if write is not None else "",
        plan=list(plan.plan) if resume == "replanifier" else [],
        title=plan.titre if resume == "replanifier" else "",
        known=plan.connu if plan is not None else "",
        drop=list(plan.sauter) if plan is not None else [],
        skip=skip and resume in ("auto", "replanifier") and write is None,
        back_to=back,
        forward=forward,
        acts=board,
        wipe=any(a["nom"] == "effacer_tout" for a in board),
        verdict=state.verdict if state is not None else "",
        about=about,
        quick=quick_answers(list(wait.reponses_rapides), text) if wait is not None else [],
        repairs=repairs,
        notes=[f"actions: {n}" for n in acted.notes][:6],
    )
    if choice and len(found.quick) < 2:
        # R2 (revue): a question « X ou Y ? » carries its 2 quick answers by construction,
        # read from its words by the code (never asked again)
        found.quick = quick_answers(choice_of(said[-1]), text)
    if found.quick and resume == "replanifier":
        found.quick = []
    return found


def _about(ctx: Context, written: str | None, choice: bool) -> str:
    """R16: what the request is about (the code's rule; `porte` is no longer the model's): a
    question « X ou Y ? » after a recent answer is a doubt (kept pending); the answer to that
    doubt is about the last answer when what is written takes its words, else the step."""
    state = ctx.state
    last = state.dernier if state is not None else None
    recent = last is not None and bool(last.tuteur) and last.tours <= referent.RECENT
    if choice and recent:
        return "doute"
    if state is not None and state.precision and recent and written is not None:
        if referent.names_step(ctx.heard):  # « toute l'étape »
            return "etape"
        wanted = coherence.keywords(" ".join([last.tuteur, last.objet]))
        need = 2 if len(wanted) >= 4 else 1
        return "reponse" if len(wanted & coherence.keywords(written)) >= need else "etape"
    return referent.about(ctx.heard, "", last)


def _acts(found: Decision) -> bool:
    """Something is done (the speech may then be empty: the cached `fait_*` phrase says it)."""
    return bool(
        found.acts
        or found.forme == "tableau"
        or found.back_to
        or found.forward
        or found.skip
        or found.actions
        or found.resume in ("replanifier", "hold")
        or found.refused
    )
