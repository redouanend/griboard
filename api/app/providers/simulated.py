"""Simulated LLMs (no network, no cost): `--simule` runs of the CLI, tests, load tests.

- `SimulatedLLM` answers a lesson request with the acceptance scenario of the same statement
  (docs/recette/scenarios/NN-*.json, matched on the statement text), or the `cone` example;
  with the cahier prompt (v5, S08h) it answers in cahier: that scenario if it is in cahier,
  else the `probas-cahier` example for a notion and the `reservoir` example otherwise;
  token counts are estimated (3.2 chars per token, system prompt written to the cache on the
  first call then read), latencies are optional (`ttft_s`, `tokens_per_s`).
  Duo mode (S08c), told apart by the system prompt: the architect answers a scene plan made
  from that scenario (`plan_of`), the executor the header + step 1, then the step asked for
  (or the whole scenario for the `bloc` strategy); an escalation gets the step asked for.
- `ScriptedLLM` returns scripted replies in order (tests: invalid draft, repair, ...). AG1: a
  reply may be a list of text pieces and `ToolCall`s (a turn of the agent with its tools).
- AG1: the agent's request (`AGENT_MARK` in the system prompt) gets `app.agent.fake`'s turn.
"""

import asyncio
import copy
import hashlib
import json
import re
import time
from collections.abc import AsyncIterator
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from app.providers.llm import (
    LLMRequest,
    LLMResponse,
    StreamItem,
    ToolCall,
    UploadedFile,
    rough_tokens,
)
from app.providers.registry import Usage

CHUNK = 400  # characters per streamed chunk
CAHIER_MARK = '"layout": "cahier"'  # in the system prompt v5 (cahier), not in v4 (pages)


IMAGE_TOKENS = 1600  # S09: a simulated image (a photo ≈ 1500 x 2000 px is ≈ 3 900 tokens)
READING_MARK = "Tu lis la photo, le scan ou le PDF d'un exercice"  # docs/PROMPT_LECTURE.md
SIMULATED_EXERCISE = (
    "Une voiture roule à $v = 90$ km/h pendant $t = 2$ h. Quelle distance parcourt-elle ?"
)


SIMULATED_FIGURE = (
    "Machine à une adresse : un registre accumulateur ACC relié à l'UAL, un compteur ordinal "
    "CO, un registre d'instruction RI et une mémoire de 256 mots."
)
VIDEO_MARK = "Tu regardes une vidéo de cours envoyée par un élève"  # docs/PROMPT_VIDEO.md
VIDEO_SUMMARY = r"""Titre : La dérivée d'une fonction
Durée lue : 12:00
[00:00] Notion : le nombre dérivé de $f$ en $a$ est la limite du taux d'accroissement.
[03:10] Définition : $f'(a) = \lim_{h \to 0} \frac{f(a+h) - f(a)}{h}$.
[07:45] Exercice 1
Soit $f(x) = x^2$. Calcule $f'(3)$ avec la définition.
[10:20] Correction de l'exercice
$f'(3) = 6$."""
VIDEO_TOKENS_PER_S = 36  # S10: low resolution, 0.15 frame/s (70 tokens) + audio (25 tokens/s)


def reading_reply(message: str) -> str:
    """S09b, a simulated reading: the pages to copy from their image get a fixed statement (the
    images cannot be read here), and the text is cut at each « Exercice N » with markers (the
    first words of each exercise), as the reading prompt asks. S10c: a part that starts with
    « Cours » is a `cours` block."""
    m = re.search(r"<document>\n(.*)\n</document>", message, re.S)
    raw = m.group(1) if m else ""
    pages: list[dict] = []
    texts: list[str] = []
    page = r"^\[page (\d+ : [^\]]*)\]\n?(.*?)(?=^\[page \d+ :|\Z)"
    for head, body in re.findall(page, raw, re.S | re.M):
        number = int(head.split(" ", 1)[0])
        if "image à recopier" in head:
            pages.append({"page": number, "text": SIMULATED_EXERCISE})
            texts.append(SIMULATED_EXERCISE)
        else:
            texts.append(body.strip())
    text = "\n\n".join(t for t in texts if t)
    parts = [p.strip() for p in re.split(r"(?=^Exercice \d+)", text, flags=re.M) if p.strip()]
    if not parts:
        parts = [SIMULATED_EXERCISE]
        pages = pages or [{"page": 1, "text": SIMULATED_EXERCISE}]
    blocks = [
        {  # S10c: a part that starts with « Cours » is a course (it asks nothing)
            "kind": "cours" if p.startswith("Cours") else "exercice",
            "title": (p.splitlines()[0][:40] if len(parts) > 1 else "Exercice lu"),
            "start": " ".join(p.split()[:8]),
            "end": "",
            "data": [],
            "figures": [],
            # S13k2: a « Figure N » the text refers to is never in a simulated document
            "figures_manquantes": sorted(set(re.findall(r"\bFigure \d+", p))),
            "correction": None,
        }
        for p in parts
    ]
    return json.dumps({"pages": pages, "blocks": blocks, "doubt": {"flag": False, "reason": ""}})


def estimate_usage(request: LLMRequest, text: str, cached: bool) -> Usage:
    system = rough_tokens(request.full_system) if request.system else 0
    rest = sum(
        rough_tokens(m.content or json.dumps(list(m.blocks), ensure_ascii=False))
        + IMAGE_TOKENS * len(m.images)
        for m in request.messages
    )
    rest += sum(rough_tokens(json.dumps(t.input_schema)) for t in request.tools)
    rest += sum(  # S10: a video, by its length (20 min when not given)
        VIDEO_TOKENS_PER_S * ((v.end_s or v.start_s + 1200) - v.start_s)
        for m in request.messages
        for v in m.videos
    )
    return Usage(
        input_tokens=rest,
        cache_read_tokens=system if cached else 0,
        cache_write_tokens=0 if cached else system,
        output_tokens=rough_tokens(text),
    )


@dataclass
class _Paced:
    ttft_s: float = 0.0
    tokens_per_s: float = 0.0  # 0: no delay between chunks
    _seen: set[str] = field(default_factory=set)

    def _cached(self, request: LLMRequest) -> bool:
        # caches are per model: the same prompt on another model is written again
        key = hashlib.sha256(f"{request.model}|{request.full_system}".encode()).hexdigest()
        hit = key in self._seen
        self._seen.add(key)
        return hit

    async def _emit(self, request: LLMRequest, text: str) -> AsyncIterator[StreamItem]:
        start = time.monotonic()
        cached = self._cached(request)
        if self.ttft_s:
            await asyncio.sleep(self.ttft_s)
        ttft = time.monotonic() - start
        due = time.monotonic()  # paced on deadlines: sleeps shorter than the clock tick
        for i in range(0, len(text), CHUNK):  # (~15 ms on Windows) do not add up
            chunk = text[i : i + CHUNK]
            if self.tokens_per_s and i:
                due += rough_tokens(chunk) / self.tokens_per_s
                delay = due - time.monotonic()
                if delay > 0:
                    await asyncio.sleep(delay)
            yield chunk
        yield LLMResponse(
            text,
            request.model or "simule",
            estimate_usage(request, text, cached),
            ttft,
            time.monotonic() - start,
            "end_turn",
        )

    async def _emit_items(
        self, request: LLMRequest, items: list[str | ToolCall]
    ) -> AsyncIterator[StreamItem]:
        """AG1: a turn with tools: its text pieces and tool calls in order, then the answer."""
        start = time.monotonic()
        cached = self._cached(request)
        if self.ttft_s:
            await asyncio.sleep(self.ttft_s)
        ttft = time.monotonic() - start
        text = "".join(i for i in items if isinstance(i, str))
        calls = tuple(i for i in items if isinstance(i, ToolCall))
        for item in items:
            if self.tokens_per_s and isinstance(item, str):
                await asyncio.sleep(rough_tokens(item) / self.tokens_per_s)
            yield item
        written = text + "".join(json.dumps(c.args, ensure_ascii=False) for c in calls)
        yield LLMResponse(
            text,
            request.model or "simule",
            estimate_usage(request, written, cached),
            ttft,
            time.monotonic() - start,
            "tool_use" if calls else "end_turn",
            calls,
        )

    async def _complete(self, request: LLMRequest, text: str) -> LLMResponse:
        final = None
        async for item in self._emit(request, text):
            if isinstance(item, LLMResponse):
                final = item
        assert final is not None
        return final


@lru_cache
def _recette_scenarios() -> tuple[tuple[str, Path], ...]:
    from app.scenario import recette

    files = recette.scenario_files(recette.SCENARIOS_DIR)
    return tuple((s.text, files[s.num]) for s in recette.read_statements() if s.num in files)


ARCHITECT_MARK = "Ton rôle ici : l'architecte"  # docs/PROMPT_PLAN.md
EXECUTOR_MARK = "Mode exécutant"  # docs/PROMPT_EXECUTANT.md


def _numbered(text: str) -> dict:
    """The scenario with steps `s1`, `s2`… (the duo imposes these ids)."""
    raw = json.loads(text)
    ids = {s.get("id"): f"s{n}" for n, s in enumerate(raw.get("steps", []), 1)}
    for s in raw.get("steps", []):
        s["id"] = ids[s["id"]]
    for p in raw.get("header", {}).get("plan", []):
        p["id"] = ids.get(p.get("id"), p.get("id"))
    return raw


def _step(raw: dict, num: int, header: bool = False) -> str:
    steps = raw["steps"][num - 1 : num]
    out = {"header": raw["header"], "steps": steps} if header else {"steps": steps}
    return json.dumps(out, ensure_ascii=False)


# I1: the judge of the evaluation bench (api/evaluations): a fixed, plausible grade
EVAL_MARK = "[griboard:banc]"
EVAL_GRADE = {
    "scores": {
        "intention": 4,
        "exactitude": 4,
        "contexte": 4,
        "pedagogie": 4,
        "naturel": 4,
        "reprise": 4,
    },
    "critical_failure": False,
    "reasons": "Note simulée (aucun modèle appelé).",
}
FIL_MARK = "Leçon au fil"  # app/generation/prompts.FIL_START


def mini_step(sid: str, example: bool = False, drawing: bool = False) -> dict:
    """The simulated answer to a student's question (a short `explain` step). R28: an example
    asked writes a calculation with its numbers."""
    text = "Réponse à ta question : on garde la même méthode."
    if example:
        text = "Exemple : f(x) = x², a = 1 ; ((1+h)² − 1)/h = 2 + h, qui tend vers 2."
    out = {
        "id": sid,
        "kind": "explain",
        "beats": [
            {
                "say": "Bonne question ! Reprenons ce point en une ligne.",
                "do": [
                    {
                        "do": "draw",
                        "el": {
                            "type": "text",
                            "id": f"{sid}_t",
                            "text": text,
                        },
                    }
                ],
            }
        ],
    }
    if drawing:  # R35: an answer that explains draws a figure
        figure = copy.deepcopy(PAD_FIGURE) | {"id": f"{sid}_f"}
        for item in figure["items"]:
            item["id"] = f"{sid}_{item['id']}"
        out["beats"][0]["do"].append({"do": "draw", "el": figure})
    return out


def other_step(sid: str, tried: str) -> dict:
    """S13b, the simulated « Autrement »: two beats and a worked example with numbers; the
    approach is the first one not taken yet."""
    left = [
        a for a in ("exemple_chiffre", "schema", "analogie", "petites_etapes") if a not in tried
    ]
    approach = left[0] if left else "petites_etapes"
    return {
        "approche": approach,
        "step": {
            "id": sid,
            "kind": "explain",
            "beats": [
                {
                    "say": "Reprenons cette idée autrement, avec un exemple tout simple.",
                    "do": [
                        {
                            "do": "draw",
                            "el": {
                                "type": "text",
                                "id": f"{sid}_a",
                                "text": "Par exemple : 2 + 3 = 5.",
                            },
                        }
                    ],
                },
                {"say": "Tu vois, c'est la même idée avec de petits nombres.", "do": []},
            ],
        },
    }


PAD_SAY = "Prenons un instant pour relire ce qui est au tableau et voir d'où vient chaque ligne."
# Q4: two beats never say the same (refused by the code): the padding varies
PAD_SAYS = (
    PAD_SAY,
    "Regardons maintenant comment ces lignes s'enchaînent, une par une.",
    "Gardons cette idée en tête : elle va servir juste après.",
    "Vérifions que chaque morceau est bien à sa place avant d'aller plus loin.",
    "On peut maintenant passer à la suite, pas à pas.",
)


def _pads(beats: list, count: int) -> list[dict]:
    """`count` padding beats whose sentences are not said yet by `beats`."""
    said = {b.get("say") for b in beats if isinstance(b, dict)}
    free = [p for p in PAD_SAYS if p not in said]
    return [{"say": free[k % len(free)] if free else f"{PAD_SAY} ({k})"} for k in range(count)]


# R2: the kind of each step of a rewritten plan, as asked (a repair message does not say it)
REWRITTEN_KINDS: dict[str, str] = {}


# R7: the kind of each step asked (and the genre of the question before it), for its repairs
ASKED: dict[str, tuple[str, str | None]] = {}


def _previous_genre(message: str) -> str | None:
    m = re.search(r"La question précédente était `(\w+)`", message)
    return m.group(1) if m else None


def _as_explain(step: dict) -> dict:
    """A question step turned into an explanation (its question dropped)."""
    return {k: v for k, v in step.items() if k != "question"} | {"kind": "explain"}


SHORT_QUESTIONS = {
    "qcm": {
        "ask": "Laquelle de ces trois idées résume l'étape ?",
        "answer": {"type": "choice", "index": 0},
        "choices": ["La première", "La deuxième", "La troisième"],
    },
    "calcul": {"ask": "Combien font 3 fois 4 ?", "answer": {"type": "number", "value": 12}},
    "predire": {
        "ask": "À ton avis, la valeur va-t-elle monter ou descendre ?",
        "answer": {"type": "choice", "index": 0},
        "choices": ["Monter", "Descendre"],
    },
    "completer": {
        "ask": "Complète le mot manquant du tableau.",
        "answer": {"type": "text", "criteria": ["variance"]},
    },
    "methode": {  # Q4
        "ask": "À ton avis, on fait quoi d'abord ?",
        "answer": {"type": "choice", "index": 0},
        "choices": ["On isole l'inconnue", "On développe tout", "On essaie des valeurs"],
    },
}
# Q10: a solution sentence per genre (never the same opening more than twice in a lesson)
SOLUTION_SAYS = {
    "predire": "La figure le confirme : on garde cette prédiction pour la suite.",
    "calcul": "Ce résultat est juste, et il resservira juste après.",
    "qcm": "Cette option est la bonne ; on s'en sert pour la suite.",
    "completer": "Le mot manquant complète la phrase : on le retient.",
    "methode": "Cette démarche guide tout le calcul qui suit.",
}
# Q4: the markers of the next-step message that ask a question of method, a final result
METHOD_MARK = "**question de méthode** du plan"
FINAL_MARK = "finit la sous-question"


def _with_short_question(step: dict, before: str | None, want: str | None = None) -> dict:
    """R7: a step of « Je participe » with a short question (its own when it fits the rule,
    else a simulated one of a genre other than `before`; Q4: `want`, the genre the plan
    declares)."""
    from app.generation.questions import NO_REPEAT, question_problems
    from app.scenario.models import GENRES, Question

    own = step.get("question")
    if own:
        try:
            q = Question.model_validate(own)
            if not question_problems(q, before) and (want is None or q.genre == want):
                return step | {"kind": "question"}
        except ValueError:
            pass
    genre = want or next(
        g for g in GENRES if g != "methode" and (g != before or g not in NO_REPEAT)
    )
    question = copy.deepcopy(SHORT_QUESTIONS[genre]) | {
        "genre": genre,
        "hints": ["Relis la dernière ligne du tableau."],
        "solution": [{"say": SOLUTION_SAYS[genre]}],
    }
    return step | {"kind": "question", "question": question}


def _long_enough(raw: dict) -> dict:
    """S08o: a lesson « au fil » is refused under the shortest plan and a step of the plan under
    3 beats (solution included): the simulated lesson is padded with spoken beats and
    `explain` steps at the end, so that `--simule` runs stay valid."""
    from app.generation.prompts import MIN_BEATS, MIN_PLAN

    header, steps = raw["header"], raw["steps"]
    for s in steps:
        _pad(s)
    need = MIN_PLAN.get(header.get("mode"), MIN_PLAN["exercise"])
    for k in range(1, need - len(header["plan"]) + 1):
        sid = f"suite{k}"
        title = "Pour aller plus loin"
        header["plan"].append({"id": sid, "title": title, "kind": "explain", "dur": 40})
        steps.append({"id": sid, "kind": "explain", "beats": _pads([], MIN_BEATS)})
    _two_figures(raw)
    _situation(raw)
    _method_declared(raw)
    return raw


def _method_declared(raw: dict) -> None:
    """Q4: a simulated exercise declares its question of method on its first step that asks
    (step 2): the code adds nothing to its plan (the simulated lessons keep their steps)."""
    header = raw["header"]
    plan = header.get("plan") or []
    if header.get("mode") != "exercise" or any(p.get("genre") == "methode" for p in plan):
        return
    for item in plan[1:-1]:
        if "retenir" not in str(item.get("title", "")).casefold():
            item["genre"] = "methode"
            return


PAD_FIGURE = {
    "type": "figure",
    "id": "f_pad",
    "w": 320,
    "h": 220,
    "items": [
        {"type": "circle", "id": "pad_c", "cx": 160, "cy": 110, "r": 70, "color": "#34495E"},
        {"type": "line", "id": "pad_l", "x1": 40, "y1": 200, "x2": 280, "y2": 200},
    ],
}


def _pad_figure(sid: str) -> dict:
    """Q7: a small figure of its own (ids of the step) for a step asked to draw a schema."""
    tag = re.sub(r"[^a-z0-9]", "", sid.lower())
    fig = copy.deepcopy(PAD_FIGURE) | {"id": f"f_pad{tag}"}
    for item in fig["items"]:
        item["id"] = f"{item['id']}{tag}"
    return fig


def _two_figures(raw: dict) -> None:
    """S13z2: a simulated cahier lesson with fewer than 2 figures gets a small one in its last
    step (kept after Q3, which dropped the count: the simulated lessons stay the same)."""
    header, steps = raw["header"], raw["steps"]
    drawn = json.dumps(steps).count('"type": "figure"')
    if header.get("layout") != "cahier" or drawn >= 2 or not steps:
        return
    beat = steps[-1]["beats"][0]
    beat["do"] = [*beat.get("do", []), {"do": "draw", "el": copy.deepcopy(PAD_FIGURE)}]


def _boxed(step: dict) -> dict:
    """Q4: a simulated final step boxes its last text or formula (one written if none)."""
    from app.generation.structure import boxed_result

    step = copy.deepcopy(step)
    done = boxed_result(step)
    if done is not None:
        return done
    sid = step["id"]
    beat = {
        "say": "Voici le résultat de cette question, encadré.",
        "do": [
            {"do": "draw", "el": {"type": "text", "id": f"{sid}_res", "text": "Résultat : 12"}},
            {"do": "box", "id": f"{sid}_res"},
        ],
    }
    step["beats"] = [*step.get("beats", []), beat]
    return step


def _with_retenir(step: dict) -> dict:
    """Q9: a simulated last step of an exercise ends with « À retenir » (the general method)."""
    from app.generation.rappels import writes_retenir

    if writes_retenir(step):
        return step
    step = copy.deepcopy(step)
    sid = step["id"]
    text = "**À retenir** : relier les grandeurs, dériver par rapport au temps, remplacer."
    beat = {
        "say": "À retenir, la méthode : relier les grandeurs, dériver par rapport au temps, "
        "puis remplacer à l'instant voulu.",
        "do": [{"do": "draw", "el": {"type": "text", "id": f"{sid}_ret", "text": text}}],
    }
    step["beats"] = [*step.get("beats", []), beat]
    return step


# Q6: the quantities asked and not boxed (the note of the last step, or the refusal)
_rx_sim = re.compile  # patterns only
UNKNOWNS_MARK = _rx_sim(r"(?:l'énoncé demande encore|the statement asks for) (.+?)(?: :|, with)")


def _unknowns_boxed(step: dict, names: list[str]) -> dict:
    """Q6: a simulated last step boxes « <quantity> = 1 » for each quantity asked."""
    step = copy.deepcopy(step)
    acts = []
    for k, name in enumerate(n.strip() for n in names if n.strip()):
        el_id = f"{step['id']}_q{k}"
        acts += [
            {"do": "draw", "el": {"type": "text", "id": el_id, "text": f"{name} = 1"}},
            {"do": "box", "id": el_id},
        ]
    if acts:
        beat = {"say": "Voici chaque résultat demandé, encadré.", "do": acts}
        step["beats"] = [*step.get("beats", []), beat]
    return step


def _situation(raw: dict) -> None:
    """Q4: a simulated exercise draws a figure at step 1 (its situation)."""
    header, steps = raw["header"], raw["steps"]
    if header.get("layout") != "cahier" or header.get("mode") != "exercise" or not steps:
        return
    first = steps[0]
    if '"type": "figure"' in json.dumps(first) or '"type": "table"' in json.dumps(first):
        return
    beat = first["beats"][0]
    fig = copy.deepcopy(PAD_FIGURE) | {"id": "f_sit"}
    fig["items"] = [dict(i, id=f"sit_{i['id']}") for i in fig["items"]]
    beat["do"] = [*beat.get("do", []), {"do": "draw", "el": fig}]


def _pad(step: dict) -> dict:
    """A step padded with spoken beats up to MIN_BEATS, its solution included."""
    from app.generation.prompts import MIN_BEATS

    solution = (step.get("question") or {}).get("solution") or []
    missing = MIN_BEATS - len(step["beats"]) - len(solution)
    step["beats"] = step["beats"] + _pads(step["beats"], max(missing, 0))
    return step


# S10b: the simulated Files API: files stored, then deleted (the tests check both)
FILES: dict[str, UploadedFile] = {}
DELETED: list[str] = []


@dataclass
class SimulatedLLM(_Paced):
    name: str = "simule"

    async def upload_file(self, path: Path, mime_type: str, display_name: str) -> UploadedFile:
        digest = hashlib.sha256(str(path).encode()).hexdigest()[:12]
        name = f"files/simule-{digest}-{len(FILES)}"
        FILES[name] = UploadedFile(name, f"https://simule.test/{name}", mime_type, "ACTIVE")
        return UploadedFile(name, FILES[name].uri, mime_type, "PROCESSING")

    async def file_state(self, name: str) -> UploadedFile:
        return FILES[name]

    async def delete_file(self, name: str) -> None:
        FILES.pop(name, None)
        DELETED.append(name)

    @staticmethod
    def scenario_text(first: str, cahier: bool = False) -> str:
        from app.scenario.prompt import EXAMPLES_DIR

        for statement, path in _recette_scenarios():
            if statement and statement in first:
                text = path.read_text(encoding="utf-8")
                if not cahier or '"cahier"' in text:
                    return text
                break
        if cahier:
            name = "probas-cahier" if "mode : notion" in first else "reservoir"
            return (EXAMPLES_DIR / f"{name}.json").read_text(encoding="utf-8")
        return (EXAMPLES_DIR / "cone.json").read_text(encoding="utf-8")

    def reply_for(self, request: LLMRequest) -> str:
        first = request.messages[0].content if request.messages else ""
        last = request.messages[-1].content if request.messages else ""
        system = request.system or ""
        from app.generation.judge import INTERVENE_MARK, JUDGE_MARK, simulated_reply

        if JUDGE_MARK in system or INTERVENE_MARK in system:  # S12-S13: judged, intervention
            return simulated_reply(system, last)
        from app.generation.actes import ACTES_MARK, simulated_actes
        from app.generation.parole import PAROLE_MARK, simulated_parole

        if PAROLE_MARK in system:  # V2 (a): the speech, free text
            return simulated_parole(last)
        if ACTES_MARK in system:  # V2 (b): the actions, a small JSON
            return simulated_actes(last)
        if EVAL_MARK in system:  # I1: the bench's judge
            return json.dumps(EVAL_GRADE, ensure_ascii=False)
        from app.generation.hook import HOOK_MARK, simulated_hook

        if HOOK_MARK in system:  # S13s: the hook on the subject
            return simulated_hook(last)
        from app.safety.content import CHECK_MARK, simulated_verdict

        if CHECK_MARK in system:  # S13k: the check of the request
            return simulated_verdict(last)
        if VIDEO_MARK in system:
            return VIDEO_SUMMARY
        if READING_MARK in system:
            return reading_reply(first)
        from app.entree.reading import FIGURE_MARK

        if FIGURE_MARK in system:  # S13k2: a figure sent after the reading
            return json.dumps({"figures": [SIMULATED_FIGURE], "doubt": {"flag": False}})
        from app.entree.notions import NOTIONS_MARK, simulated_notions

        if NOTIONS_MARK in system:  # R3: the notions of a course, for the end card
            return simulated_notions()
        from app.entree.exam import CHAPTER_MARK, EXAM_MARK, simulated_chapter, simulated_course

        if EXAM_MARK in system:  # E1: the notions of a course for the page « Mon examen »
            return simulated_course()
        if CHAPTER_MARK in system:  # E1: the notions of a chapter, without a course
            return simulated_chapter()
        from app.entree.notion_find import FIND_MARK, simulated_find

        if FIND_MARK in system:  # R9: a notion found in the titles of a course
            return simulated_find()
        from app.generation.recap import RECAP_MARK, simulated_recap

        if RECAP_MARK in system:  # A3: the recap of a finished lesson
            return simulated_recap()
        if ARCHITECT_MARK in system or EXECUTOR_MARK in system:
            return self._duo(system, first, last, len(request.messages))
        from app.generation.prompts import PLAN_NOTION_MARK

        if PLAN_NOTION_MARK in first:  # Q7: the plan of a notion alone (its header)
            raw = _long_enough(json.loads(self.scenario_text(first, cahier=CAHIER_MARK in system)))
            return json.dumps({"header": raw["header"]}, ensure_ascii=False)
        if FIL_MARK in first:
            return self._fil(first, last, len(request.messages), CAHIER_MARK in system)
        if len(request.messages) > 1:
            return json.dumps({"steps": []})  # a repair: the simulated drafts are valid
        return self.scenario_text(first, cahier=CAHIER_MARK in system)

    def _fil(self, first: str, last: str, count: int, cahier: bool) -> str:
        """Lesson « au fil » (S08k): header + step 1, then the step asked for (as an
        `explain` in the « exposé » mode), a mini-step for a question; a repair gets the same
        step again."""
        raw = _long_enough(json.loads(self.scenario_text(first, cahier=cahier)))
        if count == 1:
            from app.generation.questions import FIL_MOCK_PLAN

            first_step = raw["steps"][0]
            if FIL_MOCK_PLAN in first:  # E2: the mock exam asks from its first step
                first_step = _with_short_question(first_step, None)
            elif first_step.get("question"):  # R7: the introduction never asks (the code's plan)
                first_step = _as_explain(first_step)
            return json.dumps({"header": raw["header"], "steps": [first_step]}, ensure_ascii=False)
        from app.generation.prompts import REPRISE_MARK

        if REPRISE_MARK in last and "« Je ne sais pas »" in last:  # R45: nothing to quote
            return json.dumps(
                {
                    "reprise": [
                        {"say": "On repart du début : on regarde d'abord ce qu'on cherche."},
                        {"say": "Regardons-la sous un autre angle, avec une image simple."},
                    ]
                },
                ensure_ascii=False,
            )
        if REPRISE_MARK in last:  # Q5: the take-up alone, quoting the student's answer
            said = re.search(r'réponse "([^"]{0,200})"', last)
            given = said.group(1) if said else "ça"
            return json.dumps(
                {
                    "reprise": [
                        {"say": f"Tu as répondu {given} C'est une erreur fréquente."},
                        {"say": "Regardons-la sous un autre angle, avec une image simple."},
                    ]
                },
                ensure_ascii=False,
            )
        if "refusé l'en-tête de ta réponse" in last:  # C5: the header alone
            return json.dumps({"header": raw["header"]}, ensure_ascii=False)
        part = re.search(r"refusé l'étape (\S+), seulement dans ([^\n]*)\.", last)
        if part:  # C5: the faulty beats only, as written in the example
            known = next((s for s in raw["steps"] if s["id"] == part.group(1)), None)
            # Q4: a step the code added to the plan: never another step's beats
            step = known or {"id": part.group(1), "kind": "explain", "beats": _pads([], 1)}
            step = _pad(copy.deepcopy(step))
            beats = {
                i: step["beats"][int(i)]
                for i in re.findall(r"beats\[(\d+)\]", part.group(2))
                if int(i) < len(step["beats"])
            }
            return json.dumps({"beats": beats}, ensure_ascii=False)
        m = re.search(r"mini-étape\*\* `(q\d+)`", last)
        if m and "**autrement**" in last:  # S13b
            tried = re.search(r"Approches déjà prises[^:]*: ([^.]*)\.", last)
            return json.dumps(
                other_step(m.group(1), tried.group(1) if tried else ""), ensure_ascii=False
            )
        m = m or re.search(r"mini-étape `(q\d+)`", last)
        if m:
            example = "exemple chiffré complet" in last  # R28
            drawing = "dessine au moins un schéma" in last or "draw at least one figure" in last
            return json.dumps({"step": mini_step(m.group(1), example, drawing)}, ensure_ascii=False)
        m = re.search(r"écris l'étape `([^`]+)`", last) or re.search(
            r"refusé l'étape (\S+)\.", last
        )
        sid = m.group(1) if m else raw["steps"][0]["id"]
        if sid.startswith("q"):
            return json.dumps({"step": mini_step(sid)}, ensure_ascii=False)
        step = next((s for s in raw["steps"] if s["id"] == sid), None)
        if step is None:  # R2: a step of a plan the student rewrote (new ids)
            kind = re.search(rf"`{re.escape(sid)}` du plan \([^`]*`(\w+)`\)", last)
            if kind:
                REWRITTEN_KINDS[sid] = kind.group(1)
            asked = next((s for s in raw["steps"] if s.get("question")), None)
            step = {"id": sid, "kind": "explain", "beats": [{"say": PAD_SAY}]}
            if REWRITTEN_KINDS.get(sid) == "question" and asked is not None:
                question = copy.deepcopy(asked["question"])
                for beat in question.get("solution") or []:
                    beat["do"] = []  # nothing of the copied step is on the board
                step = step | {"kind": "question", "question": question}
            if "en dessine une" in last or "too_few_figures" in last:
                step["beats"] = [{"say": PAD_SAY, "do": [{"do": "draw", "el": PAD_FIGURE}]}]
        asked_kind = re.search(rf"`{re.escape(sid)}` du plan \([^`]*`(\w+)`\)", last)
        if asked_kind:  # R7: the kind the code set in the plan, kept for a repair
            ASKED[sid] = (asked_kind.group(1), _previous_genre(last))
        want, before = ASKED.get(sid, (None, None))
        if "Mode : exposé" in last and step.get("kind") == "question":
            step = {k: v for k, v in step.items() if k != "question"} | {"kind": "explain"}
        elif want == "explain" and step.get("question"):
            step = _as_explain(step)
        elif want == "question":
            step = _with_short_question(step, before, "methode" if METHOD_MARK in last else None)
        if "schema_missing" in last:  # Q7: a schema asked in a notion's step: one is drawn
            step = copy.deepcopy(step)
            beats = step.setdefault("beats", [{"say": PAD_SAY}])
            beats[0] = {
                **beats[0],
                "do": [
                    *(beats[0].get("do") or []),
                    {"do": "draw", "el": _pad_figure(str(step.get("id")))},
                ],
            }
        if FINAL_MARK in last:  # Q4: the result of the sub-question boxed
            step = _boxed(step)
        asked = UNKNOWNS_MARK.search(last)
        if asked:  # Q6: the quantities asked, each boxed « grandeur = valeur »
            step = _unknowns_boxed(step, asked.group(1).split(", "))
        from app.generation.rappels import RETENIR_MARK

        if RETENIR_MARK in last or "retenir_missing" in last:  # Q9: the method to keep
            step = _with_retenir(step)
        return json.dumps({"step": _pad(step)}, ensure_ascii=False)

    def _duo(self, system: str, first: str, last: str, count: int) -> str:
        from app.generation.plan import plan_of

        raw = _numbered(self.scenario_text(first))
        if ARCHITECT_MARK in system:
            if count == 1:
                return plan_of(raw)
            m = re.search(r"l'étape `s(\d+)`", last)  # an escalation
            return _step(raw, int(m.group(1)) if m else 1, header="avec l'en-tête" in last)
        if "Écris le scénario entier" in last:
            return json.dumps(raw, ensure_ascii=False)
        if "Écris maintenant l'en-tête" in last:
            return _step(raw, 1, header=True)
        m = re.search(r"Écris l'étape (\d+)", last)
        if m:
            return _step(raw, int(m.group(1)))
        m = re.search(r"refusé ces étapes : s(\d+)", last)  # a repair: the same step
        return _step(raw, int(m.group(1)) if m else 1)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        return await self._complete(request, self.reply_for(request))

    def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        from app.agent.prompt import AGENT_MARK

        if AGENT_MARK in (request.system or ""):  # AG1: a turn of the agent, with its tools
            from app.agent.fake import simulated_turn

            return self._emit_items(request, simulated_turn(request))
        return self._emit(request, self.reply_for(request))


@dataclass
class ScriptedLLM(_Paced):
    replies: list = field(default_factory=list)  # str, or (AG1) a list of str and ToolCall
    name: str = "scripted"
    requests: list[LLMRequest] = field(default_factory=list)

    def _next(self, request: LLMRequest):
        self.requests.append(request)
        if not self.replies:
            raise AssertionError("ScriptedLLM: no reply left")
        return self.replies.pop(0)

    async def complete(self, request: LLMRequest) -> LLMResponse:
        reply = self._next(request)
        if isinstance(reply, list):
            final = None
            async for item in self._emit_items(request, reply):
                if isinstance(item, LLMResponse):
                    final = item
            assert final is not None
            return final
        return await self._complete(request, reply)

    def stream(self, request: LLMRequest) -> AsyncIterator[StreamItem]:
        reply = self._next(request)
        if isinstance(reply, list):
            return self._emit_items(request, reply)
        return self._emit(request, reply)
