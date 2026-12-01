"""Comparison of models on the acceptance statements (`cli comparer`, session S08b).

For each model (or cascade) and each statement: one generation (`Generator`), the scenario
written as `<out>/<slug>/NN-<name>.json` (same names as docs/recette/scenarios), its figures
in `<out>/<slug>/etat.json`, every call in `<out>/journal.jsonl`. Then a RAPPORT.md per model
(validation table of the recette + generation figures) and `<out>/SYNTHESE.md`.

Budget guard: an estimate before each call, a clean stop before the budget is exceeded
(`BudgetExceeded`), the real cost read back from the journal. An interrupted comparison
resumes without redoing what is in `etat.json`.

Duo mode (S08c): a duo of the registry (`duo`, `duo-opus`) is compared like a model; its scene
plan is kept next to the scenario (`NN-<nom>.plan.md`), its costs are split between the
architect and the executor, and the plan delays are noted.
"""

import json
import re
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from app.generation.budget import Budget, BudgetExceeded
from app.generation.duo import DuoGenerator, DuoResult
from app.generation.journal import JsonlJournal
from app.generation.loop import GenerationResult, Generator, LLMFor
from app.generation.prompts import LessonRequest
from app.providers.registry import DuoSpec, ModelSpec, Registry
from app.scenario import recette

MODES = {"mon exercice": "exercise", "une notion": "notion", "mon examen": "exam"}
GUIDE = {3, 12}  # statements written in `guide` mode in the recette (DECISIONS, after S07)
_LEVEL = r"\(([^()]{1,20})\)\s*$"


@dataclass
class LessonFigures:
    num: int
    file: str
    status: str
    valid_first_draft: bool
    repairs: int
    escalated: bool
    escalation_reason: str
    removed_steps: list[str]
    stopped_after: str
    cost_usd: float
    minutes: float
    input_tokens: int
    cache_read_tokens: int
    cache_write_tokens: int
    output_tokens: int
    first_step_s: float
    total_s: float
    model: str
    # duo mode (absent from the etat.json of earlier runs)
    architect_cost_usd: float = 0.0
    executor_cost_usd: float = 0.0
    plan_first_step_s: float = 0.0  # section « ÉTAPE 1 » of the plan complete
    plan_s: float = 0.0  # whole plan received
    escalations: list[str] = field(default_factory=list)


@dataclass
class Target:
    name: str
    chain: list[ModelSpec]
    duo: DuoSpec | None = None

    @property
    def slug(self) -> str:
        return re.sub(r"[^a-z0-9-]+", "-", self.name.lower()).strip("-")


def targets(registry: Registry, names: list[str]) -> list[Target]:
    return [
        Target(n, [registry.get(m) for m in registry.chain(n)], registry.duos.get(n)) for n in names
    ]


def lesson_request(statement: recette.Statement) -> LessonRequest:
    m = re.search(_LEVEL, statement.text)
    level = m.group(1) if m else "lycée"
    mode = MODES.get(statement.mode.strip().lower(), "exercise")
    stops = "guide" if statement.num in GUIDE else "explique"
    return LessonRequest(statement.text, mode, level, stops)


def file_name(num: int) -> str:
    files = recette.scenario_files(recette.SCENARIOS_DIR)
    return files[num].name if num in files else f"{num:02d}-enonce.json"


def figures(num: int, file: str, result: GenerationResult) -> LessonFigures:
    usage = result.usage
    duo = result if isinstance(result, DuoResult) else None
    return LessonFigures(
        num=num,
        file=file,
        status=result.status,
        valid_first_draft=result.valid_first_draft,
        repairs=result.repairs,
        escalated=result.escalated,
        escalation_reason=result.escalation_reason,
        removed_steps=result.removed_steps,
        stopped_after=result.stopped_after,
        cost_usd=round(result.cost_usd, 6),
        minutes=round(result.minutes, 3),
        input_tokens=usage.input_tokens,
        cache_read_tokens=usage.cache_read_tokens,
        cache_write_tokens=usage.cache_write_tokens,
        output_tokens=usage.output_tokens,
        first_step_s=result.first_step_s,
        total_s=result.total_s,
        model=result.model,
        architect_cost_usd=round(duo.architect_cost_usd, 6) if duo else 0.0,
        executor_cost_usd=round(duo.executor_cost_usd, 6) if duo else 0.0,
        plan_first_step_s=duo.plan_first_step_s if duo else 0.0,
        plan_s=duo.plan_s if duo else 0.0,
        escalations=list(duo.escalations) if duo else [],
    )


def read_state(folder: Path) -> dict[int, LessonFigures]:
    path = folder / "etat.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    return {int(k): LessonFigures(**v) for k, v in raw.items()}


def write_state(folder: Path, state: dict[int, LessonFigures]) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    data = {f"{k:02d}": asdict(v) for k, v in sorted(state.items())}
    (folder / "etat.json").write_text(
        json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
    )


@dataclass
class Summary:
    target: str
    lessons: int = 0
    valid_first: int = 0
    valid: int = 0
    partial: int = 0
    failed: int = 0
    repairs: int = 0
    escalated: int = 0
    cost_usd: float = 0.0
    minutes: float = 0.0
    input_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    first_step_s: list[float] = field(default_factory=list)
    total_s: list[float] = field(default_factory=list)

    @staticmethod
    def of(target: str, state: dict[int, LessonFigures]) -> "Summary":
        s = Summary(target)
        for f in state.values():
            s.lessons += 1
            s.valid_first += f.valid_first_draft
            s.valid += f.status == "valide"
            s.partial += f.status == "partiel"
            s.failed += f.status == "echec"
            s.repairs += f.repairs
            s.escalated += f.escalated
            s.cost_usd += f.cost_usd
            s.minutes += f.minutes
            s.input_tokens += f.input_tokens
            s.cache_read_tokens += f.cache_read_tokens
            s.cache_write_tokens += f.cache_write_tokens
            s.output_tokens += f.output_tokens
            if f.first_step_s:
                s.first_step_s.append(f.first_step_s)
            s.total_s.append(f.total_s)
        return s

    def row(self) -> str:
        n = self.lessons or 1

        def pct(k: int) -> str:
            return f"{100 * k / n:.0f} %"

        def mean(xs: list[float]) -> str:
            return f"{sum(xs) / len(xs):.1f}" if xs else "–"

        per_min = f"{self.cost_usd / self.minutes:.4f}" if self.minutes else "–"
        kept = self.valid + self.partial  # lessons with a scenario kept (and a duration)
        mean_min = f"{self.minutes / kept:.1f}" if kept and self.minutes else "–"
        return (
            f"| {self.target} | {self.lessons} | {pct(self.valid_first)} | {pct(self.valid)} "
            f"| {self.partial} / {self.failed} | {self.repairs / n:.2f} | {pct(self.escalated)} "
            f"| {self.input_tokens // n} / {self.cache_read_tokens // n} / "
            f"{self.cache_write_tokens // n} / {self.output_tokens // n} "
            f"| {self.cost_usd / n:.4f} | {mean_min} | {per_min} | {mean(self.first_step_s)} "
            f"| {mean(self.total_s)} |"
        )


# S08h: the mean lesson length (minutes of lesson, estimated without the voice) and the cost
# per minute of lesson (all the money spent, failures included, over the minutes kept)
SUMMARY_HEAD = (
    "| Modèle | Leçons | Valides au 1er jet | Valides après reprises | Partielles / échecs "
    "| Reprises moy. | Escalades | Jetons moy. (entrée / cache lu / cache écrit / sortie) "
    "| $ / leçon | Leçon moy. (min) | $ / min de leçon | 1re étape (s) "
    "| Écriture totale (s) |\n"
    "|---|---|---|---|---|---|---|---|---|---|---|---|---|"
)


def render_summary(summaries: list[Summary], spent: float, budget: float) -> str:
    lines = [
        "# Comparaison des modèles — synthèse",
        "",
        f"_Coût réel cumulé : **{spent:.4f} $** sur un budget de {budget:.2f} $. "
        "Durée d'une leçon : estimée sans voix (rythme du lecteur). Qualité : notée dans le "
        "chat sur les captures (`scripts/recette.ps1 -Dossier …`)._",
        "",
        SUMMARY_HEAD,
        *[s.row() for s in summaries],
        "",
    ]
    return "\n".join(lines)


def render_model_report(folder: Path, target: Target, state: dict[int, LessonFigures]) -> str:
    captures = recette.REPO / "web" / "e2e" / "captures" / target.slug
    out = folder / "RAPPORT.md"
    rows = recette.run(folder, captures)
    text = recette.render_report(rows, folder, captures, out)
    chain = " → ".join(f"{m.name} (`{m.id}`)" for m in target.chain)
    if target.duo is not None:
        a, e = target.chain
        chain = (
            f"architecte {a.name} (`{a.id}`, effort {a.effort or '–'}), exécutant {e.name} "
            f"(`{e.id}`, effort {e.effort or '–'}), stratégie `{target.duo.strategy}`"
        )
    lines = [
        "",
        f"## Génération — {target.name}",
        "",
        f"Modèles : {chain}.",
        "",
        "| # | Fichier | Issue | 1er jet valide | Reprises | Escalade | Retirées / arrêt "
        "| $ | min | $ / min | 1re étape (s) | Total (s) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for f in sorted(state.values(), key=lambda f: f.num):
        per_min = f"{f.cost_usd / f.minutes:.4f}" if f.minutes else "–"
        cut = ", ".join(f.removed_steps) + (
            f" ; arrêt après {f.stopped_after}" if f.stopped_after else ""
        )
        esc = f"oui ({f.escalation_reason})" if f.escalated else "non"
        lines.append(
            f"| {f.num} | {f.file} | {f.status} | {'oui' if f.valid_first_draft else 'non'} "
            f"| {f.repairs} | {esc} | {cut or '–'} | {f.cost_usd:.4f} | {f.minutes:.2f} "
            f"| {per_min} | {f.first_step_s:.1f} | {f.total_s:.1f} |"
        )
    if target.duo is not None:
        lines += [
            "",
            "Duo : coût par rôle et délais du plan (le plan est gardé dans `NN-<nom>.plan.md`).",
            "",
            "| # | $ architecte (plan + escalades) | $ exécutant | Plan : étape 1 prête (s) "
            "| Plan entier (s) | 1re étape à l'écran (s) | Escalades |",
            "|---|---|---|---|---|---|---|",
        ]
        for f in sorted(state.values(), key=lambda f: f.num):
            esc = "<br>".join(f.escalations) or "–"
            lines.append(
                f"| {f.num} | {f.architect_cost_usd:.4f} | {f.executor_cost_usd:.4f} "
                f"| {f.plan_first_step_s:.1f} | {f.plan_s:.1f} | {f.first_step_s:.1f} | {esc} |"
            )
    return text.rstrip() + "\n" + "\n".join(lines) + "\n"


def write_reports(
    out: Path, chosen: list[Target], spent: float, budget_usd: float
) -> list[Summary]:
    summaries = []
    for target in chosen:
        folder = out / target.slug
        state = read_state(folder)
        if state:
            (folder / "RAPPORT.md").write_text(
                render_model_report(folder, target, state), encoding="utf-8", newline="\n"
            )
            summaries.append(Summary.of(target.name, state))
    # S08h: the models of earlier runs in the same folder stay in the synthesis
    done = {t.slug for t in chosen}
    if out.is_dir():
        for folder in sorted(p for p in out.iterdir() if p.is_dir() and p.name not in done):
            state = read_state(folder)
            if state:
                summaries.append(Summary.of(folder.name, state))
    out.mkdir(parents=True, exist_ok=True)
    (out / "SYNTHESE.md").write_text(
        render_summary(summaries, spent, budget_usd), encoding="utf-8", newline="\n"
    )
    return summaries


def save_lesson(folder: Path, name: str, scenario: dict | None, plan: str = "") -> None:
    folder.mkdir(parents=True, exist_ok=True)
    if plan:
        (folder / name.replace(".json", ".plan.md")).write_text(
            plan, encoding="utf-8", newline="\n"
        )
    if scenario is not None:
        (folder / name).write_text(
            json.dumps(scenario, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
        )


def make_generator(
    target: Target,
    llm_for: LLMFor,
    journal: Any,
    budget: Budget | None,
    max_repairs: int,
    cascade_mode: str,
) -> Generator | DuoGenerator:
    if target.duo is not None:
        architect, executor = target.chain
        return DuoGenerator(
            architect,
            executor,
            llm_for=llm_for,
            journal=journal,
            max_repairs=max_repairs,
            strategy=target.duo.strategy,
            budget=budget,
        )
    mode = cascade_mode if len(target.chain) > 1 else "non"
    return Generator(
        target.chain,
        llm_for=llm_for,
        journal=journal,
        max_repairs=max_repairs,
        cascade_mode=mode,
        budget=budget,
    )


async def compare(
    registry: Registry,
    names: list[str],
    nums: list[int],
    out: Path,
    *,
    budget_usd: float,
    llm_for: LLMFor,
    max_repairs: int = 2,
    cascade_mode: str = "reprises",
    say: Callable[[str], Any] = print,
) -> tuple[list[Summary], bool]:
    """Run the comparison; returns the summaries and whether it went to the end."""
    statements = {s.num: s for s in recette.read_statements()}
    journal = JsonlJournal(out / "journal.jsonl")
    budget = Budget(budget_usd, spent_usd=sum(r.cost_usd for r in journal.records))
    say(f"déjà dépensé : {budget.spent_usd:.4f} $ / {budget_usd:.2f} $")
    complete = True
    chosen = targets(registry, names)
    try:
        for target in chosen:
            folder = out / target.slug
            state = read_state(folder)
            for num in nums:
                if num in state:
                    continue  # done in an earlier run
                if num not in statements:
                    say(f"{target.name} {num:02d}: énoncé absent de ENONCES.md")
                    continue
                generator = make_generator(
                    target, llm_for, journal, budget, max_repairs, cascade_mode
                )
                name = file_name(num)
                result = await generator.run(
                    lesson_request(statements[num]), lesson=f"{target.slug}-{num:02d}"
                )
                plan = result.plan if isinstance(result, DuoResult) else ""
                save_lesson(folder, name, result.scenario, plan)
                state[num] = figures(num, name, result)
                write_state(folder, state)
                say(
                    f"{target.name} {num:02d}: {result.status}, {result.repairs} reprise(s), "
                    f"{result.cost_usd:.4f} $ (cumul {budget.spent_usd:.4f} $)"
                )
    except BudgetExceeded as err:
        complete = False
        say(f"arrêt avant dépassement : {err}")
    return write_reports(out, chosen, budget.spent_usd, budget_usd), complete
