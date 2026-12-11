"""Q1: the corpus of understanding (186 sentences said in a lesson, `corpus_oral.json`).

Each sentence goes through the real chain of the lesson: the direct orders first (R19, the
code alone), then the decision of the exchange model (I2, « haiku »), asked again once when the
code refuses it. The result (the action carried out and its argument) is compared with the one
expected. The lesson is the bench's (`banc_interventions`: the derivative, step 2 of 4 begun,
three elements on the board).

- simulated (CI, no cost): the model answers what is expected (an oracle): what is measured is
  the CODE around it: a direct order that fires on a question, a rule of the code that adds an
  action (« attends » → pause, « au début » → back to step 1…), a decision refused;
- real (`uv run python -m app.generation.corpus_oral --reel [--fois 3]`, run by Redouane):
  the exchange model of the configuration decides, each sentence `--fois` times.

The report: the rate of the right order, of the right arguments, the actions taken wrongly on
the traps (target 0), the latency p50 / p95 (end of the sentence → the decision), the cost.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from collections import Counter
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from app.generation import banc_interventions as banc
from app.generation import orders as direct
from app.generation.judge import Decision, decide
from app.generation.presented import PresentationState

CORPUS = Path(__file__).with_name("corpus_oral.json")
STEP = 2  # the step begun in the bench's lesson
NONE = "aucune"
# the direct orders, named as the actions of the corpus
_DIRECT = {"effacer_tableau": "effacer_tout", "effacer_schema": "effacer", "remettre": "annuler"}
_SPOKEN = {"pause", "ralentir", "accelerer", "repeter"}  # actions of the decision (I2)


def load() -> list[dict]:
    return json.loads(CORPUS.read_text(encoding="utf-8"))


def state_for(entry: dict) -> PresentationState:
    """The bench's lesson, with what the sentence needs (`etat`)."""
    etat = entry.get("etat", "")
    over: dict[str, Any] = {}
    if etat == "question":
        over["question"] = banc.QUESTION
    if etat == "annulable":
        over["annulable"] = True
    return banc.base_state(**over)


@dataclass
class Outcome:
    chemin: str  # direct, haiku, sonnet, redemandee, echec
    actions: list[tuple[str, Any]] = field(default_factory=list)
    forme: str = ""
    latency_s: float = 0.0
    cost_usd: float = 0.0

    @property
    def names(self) -> list[str]:
        return sorted({a for a, _ in self.actions}) or [NONE]


def of_order(found: dict) -> list[tuple[str, Any]]:
    """The action of a direct order (as the browser and the API carry it out)."""
    name = found["ordre"]
    if name == "etape":
        return [("etape", int(found.get("etape") or 0) or STEP)]
    if name == "precedente":
        return [("etape", STEP - 1)]
    if name == "redessiner":  # R25: the element named, played again in place
        return [("redessiner", found.get("cible"))]
    if name == "effacer_schema":
        return [("effacer", "s1_fig")]
    if name in ("sous_titres", "plein_ecran"):
        return [(name, found.get("valeur", "oui"))]
    return [(_DIRECT.get(name, name), None)]


def of_decision(found: Decision) -> list[tuple[str, Any]]:
    """The actions a decision carries out (what the browser does at the end of the sentence)."""
    if not found.ok:
        return []
    out: list[tuple[str, Any]] = []
    for a in found.acts:
        name = a.get("nom", "")
        if name in ("etape", "precedente", "suivante"):
            continue  # the moves are read from `back_to` / `forward` / `skip` below
        arg = a.get("cible") or a.get("valeur") or None
        out.append((name, arg))
    if found.wipe and not any(n == "effacer_tout" for n, _ in out):
        out = [x for x in out if x[0] != "effacer"] + [("effacer_tout", None)]
    if found.restore and not any(n == "annuler" for n, _ in out):
        out.append(("annuler", None))
    if found.size and not any(n == "ecriture" for n, _ in out):
        out.append(("ecriture", found.size))
    if found.back_to:
        out.append(("etape", found.back_to))
    elif found.forward:
        out.append(("suivante", None) if found.forward == STEP + 1 else ("etape", found.forward))
    elif found.skip:
        out.append(("suivante", None))
    for a in found.actions:
        if a in _SPOKEN:
            out.append((a, None))
        elif a == "continuer":
            out.append(("reprendre", None))
    if found.resume == "hold" and not any(n == "pause" for n, _ in out):
        out.append(("pause", None))
    return out


def oracle(entry: dict) -> dict:
    """Simulated: the decision a good model gives for this sentence (what is expected)."""
    want = entry["attendu"]
    action, arg = want["action"], want.get("arg")
    text = entry["texte"]
    d: dict[str, Any] = {
        "intentions": ["question_cours"],
        "reponse": "repondre",
        "reprise": "auto",
        "actions": [],
        "forme": want.get("forme", "orale"),
        "pedagogie": "directe",
        "cible": text[:200],
        "dit": f"{text.rstrip(' ?.!…')} : voici l'idée, pas à pas.",
    }
    if entry.get("etat") == "question":
        d |= {"intentions": ["reponse_eleve"], "dit": "Merci, je regarde ta réponse.", "cible": ""}
    if entry["famille"] == "hesitation" and action == NONE:
        d |= {"intentions": ["social"], "reponse": "taire", "dit": "", "cible": ""}
    if want.get("forme") == "tableau":
        d |= {"ecrire": "Le calcul du taux, pas à pas."}
    acts: dict[str, Any] = {
        "effacer_tout": {"tableau": [{"nom": "effacer_tout"}], "dit": "J'efface le tableau."},
        "effacer": {"tableau": [{"nom": "effacer", "cible": arg}], "dit": "J'efface la figure."},
        "annuler": {"tableau": [{"nom": "annuler"}], "dit": "Je remets ce que j'avais effacé."},
        "etape": {"tableau": [{"nom": "etape", "etape": arg}], "dit": f"On reprend l'étape {arg}."},
        "suivante": {
            "tableau": [{"nom": "suivante"}],
            "dit": "On passe à la suite.",
            "inutile": True,
        },
        "ecriture": {"tableau": [{"nom": "ecriture", "valeur": arg}], "dit": "J'écris plus gros."},
        "ralentir": {"actions": ["ralentir"], "dit": "D'accord, je ralentis."},
        "accelerer": {"actions": ["accelerer"], "dit": "D'accord, j'accélère."},
        "repeter": {"actions": ["repeter"], "dit": "Je répète."},
        "pause": {"actions": ["pause"], "reprise": "hold", "dit": "D'accord, j'attends."},
        "reprendre": {"actions": ["continuer"], "dit": "On reprend."},
    }
    if action in acts:
        d |= {"intentions": ["demande_action"], "cible": ""} | acts[action]
    return d


async def chain(entry: dict, spec, llm, real: bool) -> Outcome:
    """The sentence through the lesson's chain: direct order, then the decision."""
    t0 = time.monotonic()
    state = state_for(entry)
    found_order = direct.match(entry["texte"])
    if found_order is not None and state.question:
        found_order = None  # the browser never takes an answer to the step's question as an order
    if found_order is not None and found_order["ordre"] == "etape":
        n = int(found_order.get("etape") or 0)
        if n > STEP:
            found_order = None  # a step not begun: the API sends it to the tutor (« modele »)
    if found_order is not None:
        return Outcome("direct", of_order(found_order), latency_s=time.monotonic() - t0)
    if not real:
        from app.providers.simulated import ScriptedLLM

        reply = json.dumps(oracle(entry), ensure_ascii=False)
        llm = ScriptedLLM(replies=[reply, reply])
    found = await decide(
        entry["texte"],
        statement=banc.STATEMENT,
        plan=banc.PLAN,
        step_title=state.titre,
        sentence=state.dites[-1] if state.dites else "",
        spec=spec,
        llm=llm,
        board=[(v.id, v.sens, v.type) for v in state.tableau],
        state=state,
    )
    paid = found.cost_usd + (found.failed.cost_usd if found.failed else 0.0) if real else 0.0
    if not found.ok:
        path = "echec"
    elif found.failed is not None:
        path = "redemandee"
    else:
        path = "sonnet" if found.forme in ("tableau", "autrement") else "haiku"
    return Outcome(path, of_decision(found), found.forme, time.monotonic() - t0, paid)


@dataclass
class Scored:
    entry: dict
    outcome: Outcome
    order_ok: bool
    args_ok: bool
    wrong_action: bool  # an action on a trap (or on any sentence that expects none)


def score(entry: dict, got: Outcome) -> Scored:
    want = entry["attendu"]
    action = want["action"]
    names = got.names
    benign = [n for n in names if n not in (NONE, "reprendre")]
    if action == NONE:
        order_ok = not benign
        args_ok = order_ok
    else:
        order_ok = action in names and len(benign) <= 1 + (action == "reprendre")
        arg = want.get("arg")
        args_ok = order_ok and (
            arg is None or any(a == action and v == arg for a, v in got.actions)
        )
    if want.get("forme") and got.chemin != "direct":
        order_ok = order_ok and got.forme == want["forme"]
    wrong = action == NONE and bool(benign)
    return Scored(entry, got, order_ok, args_ok, wrong)


def _pct(values: list[float], q: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(q * (len(ordered) - 1))))]


def report(scored: list[Scored], real: bool, times: int) -> tuple[str, dict]:
    """The report (markdown) and its numbers."""
    n = len(scored)
    traps = [s for s in scored if s.entry["famille"] == "piege"]
    lat = [s.outcome.latency_s for s in scored if s.outcome.chemin != "direct"]
    numbers = {
        "phrases": n // max(1, times),
        "essais": n,
        "bon_ordre": sum(s.order_ok for s in scored) / max(1, n),
        "bons_arguments": sum(s.args_ok for s in scored) / max(1, n),
        "pieges": len(traps),
        "actions_a_tort_pieges": sum(s.wrong_action for s in traps),
        "actions_a_tort_total": sum(s.wrong_action for s in scored),
        "latence_p50_s": round(statistics.median(lat), 3) if lat else 0.0,
        "latence_p95_s": round(_pct(lat, 0.95), 3),
        "chemins": dict(Counter(s.outcome.chemin for s in scored)),
        "cout_usd": round(sum(s.outcome.cost_usd for s in scored), 4),
    }
    by = Counter(s.entry["famille"] for s in scored)
    good = Counter(s.entry["famille"] for s in scored if s.order_ok)
    lines = [
        f"# Corpus oral — {'modèle réel' if real else 'simulé'} — {date.today():%d/%m/%Y}",
        "",
        f"- Phrases : {numbers['phrases']} × {times} = {n} essais",
        f"- Bon ordre : **{numbers['bon_ordre']:.1%}** (cible ≥ 95 % sur le corpus réel)",
        f"- Bons arguments : **{numbers['bons_arguments']:.1%}**",
        f"- Actions à tort sur les pièges : **{numbers['actions_a_tort_pieges']}** "
        f"sur {len(traps)} essais (cible 0)",
        f"- Latence de la décision (hors ordres directs) : p50 {numbers['latence_p50_s']:.2f} s, "
        f"p95 {numbers['latence_p95_s']:.2f} s",
        f"- Chemins : {', '.join(f'{k} {v}' for k, v in sorted(numbers['chemins'].items()))}",
        f"- Coût : {numbers['cout_usd']:.4f} $",
        "",
        "| Famille | Essais | Bon ordre |",
        "|---|---|---|",
        *(f"| {f} | {by[f]} | {good[f] / by[f]:.0%} |" for f in sorted(by)),
        "",
        "## Ratés",
        "",
        "| Id | Famille | Phrase | Attendu | Obtenu | Chemin |",
        "|---|---|---|---|---|---|",
    ]
    for s in scored:
        if s.order_ok and s.args_ok:
            continue
        want = s.entry["attendu"]
        got = ", ".join(f"{a}{f' {v}' if v is not None else ''}" for a, v in s.outcome.actions)
        lines.append(
            f"| {s.entry['id']} | {s.entry['famille']} | {s.entry['texte']} | "
            f"{want['action']}{f' {want["arg"]}' if 'arg' in want else ''} | "
            f"{got or NONE} | {s.outcome.chemin} |"
        )
    return "\n".join(lines) + "\n", numbers


async def run(
    real: bool = False, times: int = 1, only: str = "", out=None
) -> tuple[list[Scored], dict]:
    out = out or sys.stdout
    from app.config import get_settings
    from app.providers.llm import get_llm
    from app.providers.registry import get_registry

    settings = get_settings()
    spec = get_registry(settings).get(settings.role_echanges)
    llm = None
    if real:
        override = settings.llm_provider.strip().lower()
        llm = get_llm(
            provider=spec.provider
            if override in ("registre", "simule", "simulated", "")
            else override
        )
    scored: list[Scored] = []
    for entry in load():
        if only and only not in entry["id"] and only != entry["famille"]:
            continue
        for _ in range(times):
            s = score(entry, await chain(entry, spec, llm, real))
            scored.append(s)
            if not (s.order_ok and s.args_ok) or real:
                mark = "OK " if s.order_ok and s.args_ok else "RATÉ"
                print(
                    f"{mark} {entry['id']} {entry['famille']:10} {s.outcome.chemin:10} "
                    f"{','.join(s.outcome.names):24} | {entry['texte']}",
                    file=out,
                )
    text, numbers = report(scored, real, times)
    print(text.split("\n## Ratés")[0], file=out)
    return scored, numbers | {"rapport": text}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Corpus oral (compréhension des paroles)")
    parser.add_argument("--reel", action="store_true", help="avec le vrai modèle (payant)")
    parser.add_argument("--fois", type=int, default=0, help="essais par phrase (3 avec --reel)")
    parser.add_argument("--cas", default="", help="un id (c001) ou une famille (piege)")
    parser.add_argument("--rapport", default="", help="fichier du rapport (var/ par défaut)")
    args = parser.parse_args(argv)
    times = args.fois or (3 if args.reel else 1)
    default = Path("var") / f"corpus_oral_{'reel' if args.reel else 'simule'}.md"
    path = Path(args.rapport) if args.rapport else default
    _, numbers = asyncio.run(run(args.reel, times, args.cas))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(numbers["rapport"], encoding="utf-8")
    print(f"Rapport : {path}")
    return 0 if numbers["actions_a_tort_pieges"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
