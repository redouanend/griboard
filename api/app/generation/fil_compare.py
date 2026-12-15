"""`cli comparer --fil` (S08k2): lessons « au fil » played by a simulated student.

For each model and statement, the lesson is played like the player does it: the start (header
and step 1), then, as each step starts playing, the step after it (one step ahead). The
student is scripted:
- 1st question step (and from the 3rd on, R7): a right answer (the prepared step is kept);
- 2nd question step: a wrong answer, then « Je ne sais pas » and the solution (Q5, R45: the
  prepared step is kept, a take-up written at its head);
- 3rd step of the plan: a question (« J'ai une question »: a mini-step is inserted).
Measured: cost, calls, delay of each call and the wait it would give (call longer than the
step being played), validity, steps thrown away, lesson length (plan durations of the steps
played). The forced format follows `format_force` (S08m: off); `--format-force` /
`--sans-format-force` choose it, `--alterner-format` alternates (S08l compares the two).
Files: `<out>/<slug>-fil[-sans-format]/NN-<name>.json` (the lesson as played), `fil.json`
(figures), every call in `<out>/journal.jsonl`, `<out>/SYNTHESE-FIL.md`.
S11c, `--voix <name>`: each step written is also said, as in the player (`LessonVoice`: every
step answer, solutions included), within the same budget; audio in `<out>/voix-cache`, voice
calls in `<out>/voix-journal.jsonl`; per lesson: minutes of speech, characters, voice cost,
text cost and total cost per minute of lesson (audio + pause after each beat played).
"""

import asyncio
import json
import random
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
from app.generation.judge import Decision, Judgement, decide, expected_text, judge
from app.generation.loop import LLMFor
from app.providers.registry import ModelSpec, Registry
from app.scenario import recette
from app.scenario.pace import WORDS_PER_S, lesson_min, lesson_words, pace_warnings, target_label
from app.scenario.pace import target as pace_target
from app.scenario.pace import target_words as pace_words
from app.scenario.symbol_labels import label_warnings
from app.voice.journal import TtsJsonlJournal
from app.voice.lesson import LessonVoice
from app.voice.tutors import get_tutors, hello_text, start_texts, wait_text

STUDENT_QUESTION = "Pourquoi fait-on cette étape ?"
# S13: the simulated student intervenes once per lesson: a question that needs a calculation
# (even lessons), or one off the topic (odd lessons)
STUDENT_CALC = "Tu peux me montrer comment on fait le calcul ?"
STUDENT_OFF = "Au fait, tu as vu le match de foot hier ?"
# S12: the simulated student answers the questions in a sentence (judged by the code when it
# can, else by the exchange model): the expected answer, then a wrong one
STUDENT_RIGHT = "Je pense que c'est {expected}."
STUDENT_WRONG = "Je dirais que ça ne change rien."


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
    # S13i: the real wait between two steps, as the player asks: the step after step 1 when
    # step 1 starts, the others ≈ AHEAD_S (15 s) before the end of the step playing
    between_s: list[float] = field(default_factory=list)
    minutes: float = 0.0
    forced: bool = True
    voice_min: float = 0.0  # S08l: estimated from the voice (app.scenario.pace)
    aimed: str = ""  # S11d: target of the plan, e.g. "court 1.5-3"
    words_said: int = 0  # S11f: words of the steps of the plan (solutions included)
    words_aimed: str = ""  # S11f: e.g. "260-510"
    warnings: list[str] = field(default_factory=list)  # length out of the targets
    # S08m: question steps whose solution was not shown (the player gives them no room);
    # the recette prepares the lesson with it (`fil.sans_solution`), like the player
    sans_solution: list[str] = field(default_factory=list)
    # S11c, `--voix`: the lesson said for real
    voice: str = ""
    speech_min: float = 0.0  # audio of the beats played
    voice_chars: int = 0
    voice_cost_usd: float = 0.0
    said_min: float = 0.0  # lesson length with the voice: audio + pause after each beat played
    # S11g2: the start on the board: delay before the header, before step 1 (written, and said
    # when there is a voice), length of the spoken start (« Bonjour », « Aujourd'hui… », « Au
    # programme… », with a pause after each), silence left before step 1
    header_s: float = 0.0
    step1_s: float = 0.0
    start_said_s: float = 0.0
    silence_s: float = 0.0
    # S12: answers judged (code or exchange model): how many by the model, their cost, delay
    judged: int = 0
    judged_model: int = 0
    judge_cost_usd: float = 0.0
    judge_s: list[float] = field(default_factory=list)
    verdicts: list[str] = field(default_factory=list)
    # S13: the intervention: what was asked, the form chosen, its delay and cost, next step kept
    asked: str = ""
    forme: str = ""
    intervene_s: float = 0.0
    intervene_cost_usd: float = 0.0
    suite: str = ""

    @property
    def total_usd(self) -> float:
        return self.cost_usd + self.voice_cost_usd + self.judge_cost_usd + self.intervene_cost_usd

    @property
    def per_minute(self) -> float:
        return self.total_usd / self.said_min if self.said_min else 0.0


def _aimed(header) -> str:
    """S11d: the length the plan aims at, e.g. « court 1.5-3 »."""
    if header is None:
        return ""
    lo, hi = pace_target(header)
    return f"{target_label(header)} {lo:g}-{hi:g}"


def hidden_solutions(steps: list[Any], events: list[Event]) -> list[str]:
    """The question steps played without « Voir la solution » (same rule as the prompt)."""
    shown = {e.step for e in events if e.kind == "solution"}
    return [s.id for s in steps if s.question is not None and s.id not in shown]


def _dump(model: Any) -> dict:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


async def play_lesson(
    generator: FilGenerator,
    session: FilSession,
    *,
    speed: float = 1.0,
    voice: LessonVoice | None = None,
    pause_s: float = 0.6,
    step_pause_s: float = 1.2,
    exchange: tuple[ModelSpec, Any] | None = None,
    intervention: str = STUDENT_CALC,
) -> FilFigures:
    """Plays a lesson with the simulated student; `speed`: the player's speed (waits);
    `voice` (S11c): every step answer is said, as by the lesson route (S11g2: with the spoken
    start, the beats of step 1 said as they come)."""
    t0 = time.monotonic()
    status, reason, first = "valide", "", 0.0
    header_s = 0.0
    ready: asyncio.Task | None = None
    # S11h: « Bonjour ! » then the sentence of the default tutor while the lesson is written
    tutor = get_tutors().get(None)
    wait = wait_text(tutor, random.Random(session.id)) if tutor else ""
    opening = [hello_text(None), *([wait] if wait else [])]
    texts: list[str] = list(opening)
    if voice is not None:
        voice.start(opening[0], opening[1:])
        generator.on_beat = voice.warm

    async def said_at(step_id: str) -> float:
        await voice.step_voice(step_id)
        return time.monotonic() - t0

    async for ev in generator.start(session):
        if ev["type"] == "header":
            header_s = time.monotonic() - t0
            head = ev["header"]
            start = start_texts(head["title"], [p["title"] for p in head["plan"]])
            texts += start
            if voice is not None:
                voice.announce(start)
        if voice is not None and ev["type"] == "step":
            voice.prepare(ev["step"])
            ready = asyncio.create_task(said_at(ev["step"]["id"]))
        if ev["type"] == "end":
            status = ev["status"]
            reason = ev.get("reason", "")
            first = ev.get("first_step_s", time.monotonic() - t0)
    step1_s = await ready if ready is not None else first
    start_said = await spoken_start(voice, texts, pause_s, len(opening))
    hello_s = await spoken_start(voice, opening, pause_s, len(opening))
    await generator.drain()
    delays: list[float] = []
    waits: list[float] = []
    between: list[float] = []
    events: list[Event] = []
    questions = 0
    after = session.steps[0].id if session.steps else ""
    judged: list[Judgement] = []
    intervened: Decision | None = None

    async def judged_answer(step, right: bool) -> Event:
        """S12: the student's sentence, judged (`exchange`: the model of ROLE_ECHANGES)."""
        text = (
            STUDENT_RIGHT.format(expected=expected_text(step.question)) if right else STUDENT_WRONG
        )
        if exchange is None:
            return Event(step.id, "reponse", text, right)
        spec, llm = exchange
        found = await judge(
            step.question,
            text,
            statement=session.request.statement,
            spec=spec,
            llm=llm,
            tone=generator.tone,
        )
        judged.append(found)
        if found.by == "modele":
            await generator.journal.add(
                CallRecord(
                    lesson=session.id,
                    role="echanges",
                    model=spec.name,
                    model_id=spec.id,
                    attempt="jugement",
                    step=step.id,
                    input_tokens=found.usage.input_tokens,
                    cache_read_tokens=found.usage.cache_read_tokens,
                    cache_write_tokens=found.usage.cache_write_tokens,
                    output_tokens=found.usage.output_tokens,
                    thinking_tokens=found.usage.thinking_tokens,
                    cost_usd=found.cost_usd,
                    ttft_s=round(found.latency_s, 3),
                    total_s=round(found.latency_s, 3),
                    outcome="valide" if found.verdict else "echec",
                )
            )
        return Event(step.id, "reponse", text, found.verdict == "juste", found.verdict)

    first_id = session.steps[0].id if session.steps else ""

    async def timed(coro, playing: str) -> dict:
        t = time.monotonic()
        out = await coro
        if voice is not None and isinstance(out, dict) and out.get("type") == "step":
            voice.prepare(out["step"])
        d = time.monotonic() - t
        delays.append(round(d, 3))
        item = next((p for p in session.header.plan if p.id == playing), None)
        dur = (item.dur if item else 0.0) / speed
        waits.append(round(max(0.0, d - dur), 3))
        between.append(between_wait(d, dur, first=playing == first_id))
        return out

    played = 0
    while status == "valide" and after:
        played += 1
        out = await timed(generator.next_step(session, after, events), after)
        step = session.steps[-1]
        if step.question is not None:
            questions += 1
            if questions != 2:  # R7: a question per step: the others answered right
                events.append(await judged_answer(step, True))
            else:
                events += [
                    await judged_answer(step, False),
                    Event(step.id, "ne_sais_pas"),
                    Event(step.id, "solution"),
                ]
            out = await timed(generator.next_step(session, after, events), after)
        if played == 3 and out.get("type") == "step" and exchange is not None:
            # S13: an intervention, as by the route: the exchange model chooses the form
            spec, llm = exchange
            plan_titles = [p.title for p in session.header.plan]
            title = next((p.title for p in session.header.plan if p.id == after), "")
            decision = await decide(
                intervention,
                statement=session.request.statement,
                plan=plan_titles,
                step_title=title,
                sentence="",
                spec=spec,
                llm=llm,
                tone=generator.tone,
            )
            intervened = decision
            if decision.forme != "tableau":
                events.append(Event(after, "intervention", intervention, reply=decision.dit))
                if decision.suite == "reecrire":  # the prepared step, written again
                    await generator.drop_prepared(session, after)
                    out = await timed(generator.next_step(session, after, events), after)
            else:
                asked = await timed(
                    generator.ask(
                        session,
                        after,
                        intervention,
                        events,
                        keep=decision.suite == "garder",
                        hint=decision.dit,
                    ),
                    after,
                )
                events.append(Event(after, "intervention", intervention, reply=decision.dit))
                if asked.get("type") != "step":
                    status, reason = "echec", asked.get("reason", "")
                    break
                after = asked["step"]["id"]
                continue
        if played == 3 and out.get("type") == "step" and exchange is None:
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
    said = await said_figures(voice, session.steps, events, pause_s, step_pause_s) if voice else {}
    plan = {p.id: p.dur for p in session.header.plan} if session.header else {}
    header = session.header
    wps = voice.spec.words_per_s if voice else WORDS_PER_S  # S11f: the speed of the voice
    estimate = lesson_min(header, session.steps, wps, programme=True) if header else 0.0
    warnings = pace_warnings(header, session.steps, wps) if header and status == "valide" else []
    warnings += [w for st in session.steps for w in label_warnings(st)]  # R3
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
        between_s=between,
        minutes=round(sum(plan.get(s.id, 0.0) for s in session.steps) / 60, 2),
        forced=generator.spec.forced,
        voice_min=round(estimate, 2),
        aimed=_aimed(header),
        words_said=lesson_words(header, session.steps) if header else 0,
        words_aimed="-".join(str(n) for n in pace_words(header)) if header else "",
        warnings=warnings,
        sans_solution=hidden_solutions(session.steps, events),
        header_s=round(header_s, 3),
        step1_s=round(step1_s, 3),
        start_said_s=round(start_said, 2),
        silence_s=round(start_silence(header_s, step1_s, hello_s, start_said - hello_s), 2),
        judged=len(judged),
        judged_model=sum(1 for j in judged if j.by == "modele"),
        judge_cost_usd=round(sum(j.cost_usd for j in judged), 6),
        judge_s=[round(j.latency_s, 3) for j in judged if j.by == "modele"],
        verdicts=[f"{j.verdict or 'non_juge'}:{j.by}" for j in judged],
        asked=intervention if intervened else "",
        forme=(intervened.forme if intervened.ok else "echec") if intervened else "",
        intervene_s=round(intervened.latency_s, 3) if intervened else 0.0,
        intervene_cost_usd=intervened.cost_usd if intervened else 0.0,
        suite=intervened.suite if intervened else "",
        **said,
    )


AHEAD_S = 15.0  # web/src/lib/lesson/ahead.ts: the next step asked ≈ 15 s before the end


def between_wait(call_s: float, step_s: float, *, first: bool, ahead_s: float = AHEAD_S) -> float:
    """S13i: the wait before the next step: the call minus the time it had. The step after
    step 1 is asked as soon as step 1 starts (the whole step); the others when ≈ `ahead_s`
    are left (all of a shorter step)."""
    lead = step_s if first else min(step_s, ahead_s)
    return round(max(0.0, call_s - lead), 3)


def median(xs: list[float]) -> float:
    s = sorted(xs)
    if not s:
        return 0.0
    m = len(s) // 2
    return s[m] if len(s) % 2 else (s[m - 1] + s[m]) / 2


def start_silence(header_s: float, step1_s: float, hello_s: float, plan_s: float) -> float:
    """S11g2: seconds the student waits in silence before step 1. The player says « Bonjour »
    at once, the programme once the header came (after the greeting), then step 1 once it is
    written and said."""
    plan_start = max(hello_s, header_s)
    step1_start = max(plan_start + plan_s, step1_s)
    return max(0.0, step1_start - hello_s - plan_s)


async def spoken_start(
    voice: LessonVoice | None, texts: list[str], pause_s: float, opening: int = 1
) -> float:
    """S11g2: length of the spoken start (the audio, or the words at the speed without voice),
    a pause after each text; S11h: the `opening` first texts are the greeting (`_debut`)."""
    if voice is None:
        return sum(len(t.split()) / WORDS_PER_S + pause_s for t in texts)
    total = 0.0
    for part, n in (("_debut", min(opening, len(texts))), ("_plan", len(texts) - opening)):
        if n <= 0:
            continue
        found = await voice.step_voice(part)
        beats = (found or {}).get("beats", [])[:n]
        total += sum((b or {}).get("duration", 0.0) + pause_s for b in beats)
    return total


async def said_figures(
    voice: LessonVoice,
    steps: list[Any],
    events: list[Event],
    pause_s: float,
    step_pause_s: float = 1.2,
) -> dict:
    """S11c: speech and lesson length of the beats played (solutions only when shown), and
    what the whole voice of the lesson cost (steps thrown away included, as in the player)."""
    await voice.drain()
    shown = {e.step for e in events if e.kind == "solution"}
    speech = 0.0
    beats = 0
    said_steps = 0
    for step in steps:
        found = await voice.step_voice(step.id)
        if not found:
            continue
        said_steps += 1
        played = found["beats"] + (found["solution"] if step.id in shown else [])
        for beat in played:
            if beat:
                speech += beat["duration"]
                beats += 1
    return {
        "voice": voice.spec.name,
        "speech_min": round(speech / 60, 2),
        "voice_chars": voice.chars,
        "voice_cost_usd": round(voice.cost_usd, 6),
        "said_min": round((speech + beats * pause_s + said_steps * step_pause_s) / 60, 2),
    }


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
        " | durée voix (min) | visée (min) | mots dits | mots visés | format forcé"
        " | attente entre étapes méd / max (s) | attente 1→2 (s) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    start = [
        "",
        "## Démarrage (S11g2)",
        "",
        "| modèle | énoncé | en-tête (s) | étape 1 prête (s) | démarrage parlé (s) | silence (s) |",
        "|---|---|---|---|---|---|",
    ]
    silences = [f.silence_s for _, f in rows if f.status == "valide"]
    for name, f in rows:
        mean = sum(f.delays_s) / len(f.delays_s) if f.delays_s else 0.0
        out.append(
            f"| {name} | {f.num:02d} | {f.status} | {f.steps - f.minis} (+{f.minis} q)"
            f" | {f.discarded}"
            f" | {f.calls} | {f.repairs} | {f.escalations} | {f.cost_usd:.4f}"
            f" | {f.first_step_s:.2f} | {mean:.2f} | {max(f.waits_s, default=0.0):.2f}"
            f" | {f.minutes:.1f} | {f.voice_min:.1f} | {f.aimed or '-'}"
            f" | {f.words_said} | {f.words_aimed or '-'}"
            f" | {'oui' if f.forced else 'non'}"
            f" | {median(f.between_s):.1f} / {max(f.between_s, default=0.0):.1f}"
            f" | {f.between_s[0] if f.between_s else 0.0:.1f} |"
        )
    for name, f in rows:
        start.append(
            f"| {name} | {f.num:02d} | {f.header_s:.1f} | {f.step1_s:.1f}"
            f" | {f.start_said_s:.1f} | {f.silence_s:.1f} |"
        )
    if silences:
        start += ["", f"Silence moyen avant l'étape 1 : {sum(silences) / len(silences):.1f} s."]
    out += start
    judged = [(name, f) for name, f in rows if f.judged]
    if judged:
        out += [
            "",
            "## Jugements (S12)",
            "",
            "Élève : phrase avec la réponse attendue à la 1re question, phrase fausse à la 2e.",
            "",
            "| modèle | énoncé | jugements | par le modèle | $ jugements | délai moyen (s)"
            " | délai max (s) | verdicts |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for name, f in judged:
            mean = sum(f.judge_s) / len(f.judge_s) if f.judge_s else 0.0
            out.append(
                f"| {name} | {f.num:02d} | {f.judged} | {f.judged_model}"
                f" | {f.judge_cost_usd:.5f} | {mean:.2f} | {max(f.judge_s, default=0.0):.2f}"
                f" | {', '.join(f.verdicts)} |"
            )
    intervened = [(name, f) for name, f in rows if f.forme]
    if intervened:
        out += [
            "",
            "## Interventions (S13)",
            "",
            "Élève : une intervention par leçon après la 3e étape (un calcul demandé aux énoncés "
            "pairs, une question hors sujet aux impairs).",
            "",
            "| modèle | énoncé | intervention | forme | délai (s) | $ | suite |",
            "|---|---|---|---|---|---|---|",
        ]
        for name, f in intervened:
            kind = "calcul" if f.asked == STUDENT_CALC else "hors sujet"
            out.append(
                f"| {name} | {f.num:02d} | {kind} | {f.forme} | {f.intervene_s:.2f}"
                f" | {f.intervene_cost_usd:.5f} | {f.suite} |"
            )
    said = [(name, f) for name, f in rows if f.voice]
    if said:
        out += [
            "",
            "## Leçons dites (S11c, `--voix`)",
            "",
            "| modèle | énoncé | voix | parole (min) | caractères | $ voix | $ texte | $ total"
            " | durée dite (min) | $ / min de leçon |",
            "|---|---|---|---|---|---|---|---|---|---|",
        ]
        for name, f in said:
            out.append(
                f"| {name} | {f.num:02d} | {f.voice} | {f.speech_min:.2f} | {f.voice_chars}"
                f" | {f.voice_cost_usd:.4f} | {f.cost_usd:.4f} | {f.total_usd:.4f}"
                f" | {f.said_min:.2f} | {f.per_minute:.4f} |"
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
    voice_for: Callable[[str], LessonVoice] | None = None,
    pause_s: float = 0.6,
    step_pause_s: float = 1.2,
    exchange: str = "haiku",
) -> tuple[list[tuple[str, FilFigures]], bool]:
    """Plays every (model, statement); stops before a new lesson once the budget is spent.

    `forced`: None follows `format_force` in modeles.toml (S08m: off), True / False forces it.
    `alternate` (S08l): the statements alternate between the forced format (1st, 3rd...) and
    no forced format (2nd, 4th...), in the order given, each in its own folder.
    `voice_for(lesson id)` (S11c, `--voix`): the voice that says each lesson; its cost counts
    in the budget."""
    statements = {s.num: s for s in recette.read_statements()}
    journal = JsonlJournal(out / "journal.jsonl")
    spent = sum(r.cost_usd for r in journal.records)
    if voice_for is not None:
        spent += TtsJsonlJournal(out / "voix-journal.jsonl").spent_usd
    backup = registry.get(fallback) if fallback else None
    # S12: the answers of the simulated student are judged (empty `exchange`: not judged)
    judging = (registry.get(exchange), llm_for(registry.get(exchange))) if exchange else None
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
            voice = voice_for(session.id) if voice_for is not None else None
            figures = await play_lesson(
                generator,
                session,
                voice=voice,
                pause_s=pause_s,
                step_pause_s=step_pause_s,
                exchange=judging,
                intervention=STUDENT_CALC if num % 2 == 0 else STUDENT_OFF,
            )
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
            spent += figures.total_usd
            rows.append((slug, figures))
            voiced = (
                f", voix {figures.voice_cost_usd:.4f} $ ({figures.speech_min:.1f} min)"
                if figures.voice
                else ""
            )
            say(
                f"{slug} {num:02d}: {figures.status}, {figures.steps} étapes, "
                f"{figures.discarded} jetée(s), {figures.cost_usd:.4f} $"
                f"{voiced} (cumul {spent:.4f} $)"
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
