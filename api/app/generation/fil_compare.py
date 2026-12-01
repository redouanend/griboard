"""`cli comparer --fil` (S08k2): lessons « au fil » played by a simulated student.

For each model and statement, the lesson is played like the player does it: the start (header
and step 1), then, as each step starts playing, the step after it (one step ahead). The
student is scripted:
- 1st question step: a right answer (the prepared step is kept);
- 2nd question step: a wrong answer, then « Je ne sais pas » and the solution (the prepared
  step is thrown away and written again);
- 3rd step of the plan: a question (« J'ai une question »: a mini-step is inserted).
Measured: cost, calls, delay of each call and the wait it would give (call longer than the
step being played), validity, steps thrown away, lesson length (plan durations of the steps
played). The forced format follows `format_force` (S08m: off); `--format-force` /
`--sans-format-force` choose it, `--alterner-format` alternates (S08l compares the two).
Files: `<out>/<slug>-fil[-sans-format]/NN-<name>.json` (the lesson as played), `fil.json`
(figures), every call in `<out>/journal.jsonl`, `<out>/SYNTHESE-FIL.md`.
"""

import json
import re
import time
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, field, replace
from pathlib import Path
from typing import Any

from app.generation.compare import file_name, lesson_request, targets
from app.generation.fil import Event, FilGenerator, FilSession
from app.generation.journal import CallRecord, JsonlJournal
from app.generation.loop import LLMFor
from app.providers.registry import Registry
from app.scenario import recette
from app.scenario.pace import lesson_min, pace_warnings

STUDENT_QUESTION = "Pourquoi fait-on cette étape ?"


@dataclass
class FilFigures:
    num: int
    file: str
    status: str  # valide | echec
    reason: str
    steps: int
    minis: int
    discarded: int
    calls: int
    repairs: int
    escalations: int
    cost_usd: float
    first_step_s: float
    delays_s: list[float] = field(default_factory=list)  # each step call
    waits_s: list[float] = field(default_factory=list)  # call longer than the step playing
    minutes: float = 0.0
    forced: bool = True
    voice_min: float = 0.0  # S08l: estimated from the voice (app.scenario.pace)
    warnings: list[str] = field(default_factory=list)  # length out of the targets
    # S08m: question steps whose solution was not shown (the player gives them no room);
    # the recette prepares the lesson with it (`fil.sans_solution`), like the player
    sans_solution: list[str] = field(default_factory=list)


def hidden_solutions(steps: list[Any], events: list[Event]) -> list[str]:
    """The question steps played without « Voir la solution » (same rule as the prompt)."""
    shown = {e.step for e in events if e.kind == "solution"}
    return [s.id for s in steps if s.question is not None and s.id not in shown]


def _dump(model: Any) -> dict:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


async def play_lesson(
    generator: FilGenerator, session: FilSession, *, speed: float = 1.0
) -> FilFigures:
    """Plays a lesson with the simulated student; `speed`: the player's speed (waits)."""
    t0 = time.monotonic()
    status, reason, first = "valide", "", 0.0
    async for ev in generator.start(session):
        if ev["type"] == "end":
            status = ev["status"]
            reason = ev.get("reason", "")
            first = ev.get("first_step_s", time.monotonic() - t0)
    await generator.drain()
    delays: list[float] = []
    waits: list[float] = []
    events: list[Event] = []
    questions = 0
    after = session.steps[0].id if session.steps else ""

    async def timed(coro, playing: str) -> dict:
        t = time.monotonic()
        out = await coro
        d = time.monotonic() - t
        delays.append(round(d, 3))
        item = next((p for p in session.header.plan if p.id == playing), None)
        dur = (item.dur if item else 0.0) / speed
        waits.append(round(max(0.0, d - dur), 3))
        return out

    played = 0
    while status == "valide" and after:
        played += 1
        out = await timed(generator.next_step(session, after, events), after)
        step = session.steps[-1]
        if step.question is not None:
            questions += 1
            if questions == 1:
                events.append(Event(step.id, "reponse", "la bonne réponse", True))
            else:
                events += [
                    Event(step.id, "reponse", "une réponse fausse", False),
                    Event(step.id, "ne_sais_pas"),
                    Event(step.id, "solution"),
                ]
            out = await timed(generator.next_step(session, after, events), after)
        if played == 3 and out.get("type") == "step":
            asked = await timed(generator.ask(session, after, STUDENT_QUESTION, events), after)
            events.append(Event(after, "question", STUDENT_QUESTION))
            if asked.get("type") != "step":
                status, reason = "echec", asked.get("reason", "")
                break
            after = asked["step"]["id"]
            continue
        if out.get("type") == "end":
            break
        if out.get("type") != "step":
            status, reason = "echec", out.get("reason", "")
            break
        after = out["step"]["id"]
        # the step written becomes the one playing at the next turn (committed then)
    records = generator.records
    plan = {p.id: p.dur for p in session.header.plan} if session.header else {}
    header = session.header
    voice = lesson_min(header, session.steps) if header else 0.0
    warnings = pace_warnings(header, session.steps) if header and status == "valide" else []
    return FilFigures(
        num=0,
        file="",
        status=status,
        reason=reason,
        steps=len(session.steps),
        minis=session.minis,
        discarded=session.discarded,
        calls=len(records),
        repairs=sum(1 for r in records if ":reprise_" in r.attempt),
        escalations=sum(1 for r in records if r.attempt.endswith(":escalade")),
        cost_usd=round(sum(r.cost_usd for r in records), 6),
        first_step_s=round(first, 3),
        delays_s=delays,
        waits_s=waits,
        minutes=round(sum(plan.get(s.id, 0.0) for s in session.steps) / 60, 2),
        forced=generator.spec.forced,
        voice_min=round(voice, 2),
        warnings=warnings,
        sans_solution=hidden_solutions(session.steps, events),
    )


def frequent_errors(records: list[CallRecord], top: int = 10) -> list[tuple[str, int]]:
    """The most frequent validation messages (S08m), numbers replaced by « # » so that the
    same problem at another place counts once."""
    counts = Counter(re.sub(r"-?\d+(?:\.\d+)?", "#", m) for r in records for m in r.error_messages)
    return counts.most_common(top)


def render(rows: list[tuple[str, FilFigures]], errors: list[tuple[str, int]] = ()) -> str:
    out = [
        "# Leçons au fil, élève simulé (S08k2, S08l)",
        "",
        "Élève : juste à la 1re question, faux puis « Je ne sais pas » à la 2e, question à la"
        " 3e étape.",
        "",
        "| modèle | énoncé | statut | étapes | jetées | appels | reprises | escalades | $ |"
        " 1re étape (s) | délai moyen (s) | attente max (s) | durée plan (min)"
        " | durée voix (min) | format forcé |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    for name, f in rows:
        mean = sum(f.delays_s) / len(f.delays_s) if f.delays_s else 0.0
        out.append(
            f"| {name} | {f.num:02d} | {f.status} | {f.steps - f.minis} (+{f.minis} q)"
            f" | {f.discarded}"
            f" | {f.calls} | {f.repairs} | {f.escalations} | {f.cost_usd:.4f}"
            f" | {f.first_step_s:.2f} | {mean:.2f} | {max(f.waits_s, default=0.0):.2f}"
            f" | {f.minutes:.1f} | {f.voice_min:.1f} | {'oui' if f.forced else 'non'} |"
        )
    notes = [(name, f) for name, f in rows if f.warnings]
    if notes:
        out += ["", "## Avertissements de longueur", ""]
        out += [f"- {name} {f.num:02d} : {' ; '.join(f.warnings)}" for name, f in notes]
    if errors:
        out += ["", "## Erreurs les plus fréquentes (journal, nombres remplacés par #)", ""]
        out += ["| fois | message |", "|---|---|"]
        out += [f"| {n} | {m.replace('|', '\\|')} |" for m, n in errors]
    return "\n".join(out) + "\n"


async def compare_fil(
    registry: Registry,
    names: list[str],
    nums: list[int],
    out: Path,
    *,
    budget_usd: float,
    llm_for: LLMFor,
    forced: bool | None = None,
    alternate: bool = False,
    max_repairs: int = 2,
    fallback: str = "",
    say: Callable[[str], Any] = print,
) -> tuple[list[tuple[str, FilFigures]], bool]:
    """Plays every (model, statement); stops before a new lesson once the budget is spent.

    `forced`: None follows `format_force` in modeles.toml (S08m: off), True / False forces it.
    `alternate` (S08l): the statements alternate between the forced format (1st, 3rd...) and
    no forced format (2nd, 4th...), in the order given, each in its own folder."""
    statements = {s.num: s for s in recette.read_statements()}
    journal = JsonlJournal(out / "journal.jsonl")
    spent = sum(r.cost_usd for r in journal.records)
    backup = registry.get(fallback) if fallback else None
    rows: list[tuple[str, FilFigures]] = []
    complete = True
    for target in targets(registry, names):
        for k, num in enumerate(nums):
            base = target.chain[0]
            with_format = (k % 2 == 0) if alternate else (base.forced if forced is None else forced)
            spec = replace(base, forced=with_format)
            slug = f"{target.slug}-fil" + ("" if with_format else "-sans-format")
            folder = out / slug
            folder.mkdir(parents=True, exist_ok=True)
            state_file = folder / "fil.json"
            state = (
                json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}
            )
            if str(num) in state:
                rows.append((slug, FilFigures(**state[str(num)])))
                continue
            if num not in statements:
                say(f"{slug} {num:02d}: énoncé absent de ENONCES.md")
                continue
            if spent >= budget_usd:
                complete = False
                say(f"arrêt : budget atteint ({spent:.4f} $ / {budget_usd:.2f} $)")
                break
            generator = FilGenerator(
                spec,
                backup if backup is not None and backup.name != spec.name else None,
                llm_for=llm_for,
                journal=journal,
                max_repairs=max_repairs,
            )
            session = FilSession(lesson_request(statements[num]))
            session.id = f"{slug}-{num:02d}"
            figures = await play_lesson(generator, session)
            figures.num, figures.file = num, file_name(num)
            if session.header is not None:
                lesson = {
                    "header": _dump(session.header),
                    "steps": [_dump(s) for s in session.steps],
                }
                (folder / figures.file).write_text(
                    json.dumps(lesson, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
                )
            state[str(num)] = asdict(figures)
            state_file.write_text(json.dumps(state, indent=1), encoding="utf-8", newline="\n")
            spent += figures.cost_usd
            rows.append((slug, figures))
            say(
                f"{slug} {num:02d}: {figures.status}, {figures.steps} étapes, "
                f"{figures.discarded} jetée(s), {figures.cost_usd:.4f} $ (cumul {spent:.4f} $)"
            )
    write_synthesis(out)
    return rows, complete


def write_synthesis(out: Path) -> None:
    """SYNTHESE-FIL.md: every model played « au fil » in this folder (this run or earlier)."""
    every = [
        (p.parent.name, FilFigures(**v))
        for p in sorted(out.glob("*/fil.json"))
        for _, v in sorted(
            json.loads(p.read_text(encoding="utf-8")).items(), key=lambda kv: int(kv[0])
        )
    ]
    errors = frequent_errors(JsonlJournal.read(out / "journal.jsonl"))
    (out / "SYNTHESE-FIL.md").write_text(render(every, errors), encoding="utf-8", newline="\n")
