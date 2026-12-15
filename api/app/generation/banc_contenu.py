"""Q2: the content bench. Whole lessons on many subjects and levels, written to be read.

Each statement of a Markdown table (`| id | domaine | niveau | mode | énoncé |`, default
`docs/recette/contenu/ENONCES-Q2.md`) is written « au fil » by the production path (the model
of ROLE_SCENARIO, ROLE_ESCALADE behind it, ROLE_FIGURE for a redrawn figure, the default
tutor's tone, mode « Je participe »): the start (plan and step 1), then each step of the plan in
turn, with their questions, hints and solutions. No voice, no mini-step and no student who errs:
every question is answered right, the lesson is read from start to end.

Out (`--sortie`, default `docs/recette/contenu/q2-<date>/`):
- `<id>.md`: the statement, the level, the plan, then for each step what the tutor says, what
  is written on the board (formulas in LaTeX, a figure described in one line), the question
  with its expected answer, hints and solution; at the end the refusals and repairs of the
  checks, the escalations, the planned length and the cost;
- `SYNTHESE.md`: one line per lesson (steps, length, refusals, cost);
- `etat.json`: the figures of each lesson done (the run resumes after the last one).
The calls are only kept in memory: no `journal.jsonl` is ever written. No new lesson starts
once the budget would be exceeded (cost spent + the estimate of one lesson).

Without `--reel` the models are simulated (tests, CI): no call, no cost.
`uv run python -m app.scenario.cli contenu --enonces docs/recette/contenu/ENONCES-Q2.md
[--reel] [--budget 2] [--seulement maths-lycee,svt] [--dossier q3-2026-12-13]`
(Q3: `--dossier`, the name of the folder under `docs/recette/contenu/`, to keep two runs side by
side; each lesson also lists the use of the board signalled by `montrer.py`.)
M1 (the visual bench): each lesson is also written whole as `<id>.scenario.json` (the scenario the
player expects, replayed on the dev page `/dev/banc`), with its visual measures (`visuel.py`) in
its file and in `SYNTHESE.md`; `--modele haiku|sonnet|opus` sets the model of ROLE_SCENARIO and
ROLE_ESCALADE for this bench only (out: `visuel-<modele>-<date>`), and the synthesis then checks
the hand-made examples (`HAND_MADE`) with the same checks.
"""

from __future__ import annotations

import json
import logging
import re
import unicodedata
from collections import Counter
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from app.generation import visuel
from app.generation.compare import MODES
from app.scenario import recette

log = logging.getLogger(__name__)

STATEMENTS_FILE = recette.RECETTE_DIR / "contenu" / "ENONCES-Q2.md"
OUT_ROOT = recette.RECETTE_DIR / "contenu"
# the mean cost of a lesson read on /admin (Haiku au fil, 12/12/2026): shown before a real run
ESTIMATE_USD = 0.05
# M1: the models of the visual bench (`--modele`) and their estimate per lesson (DECISIONS 13/12
# 19 h 20: Haiku ≈ 0,15 $, Sonnet ≈ 1,6 $, Opus ≈ 3,3 $ for the 6 lessons)
MODEL_ESTIMATES = {"haiku": 0.025, "sonnet": 0.27, "opus": 0.55}
SCENARIO_SUFFIX = ".scenario.json"
EXAMPLES_DIR = Path(__file__).parents[1] / "scenario" / "exemples"
# M1 (point 5): the hand-made lessons checked like a generated one (the cone of the prompt's page
# /lecon/cone-cahier, the reservoir; 02-cone.json is the zones layout, checked whole)
HAND_MADE = (
    EXAMPLES_DIR / "cone-cahier.json",
    EXAMPLES_DIR / "reservoir.json",
    recette.SCENARIOS_DIR / "02-cone.json",
)
BUDGET_USD = 2.0
STATE_FILE = "etat.json"
SUMMARY_FILE = "SYNTHESE.md"
_ID = r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)+$"  # « domaine-niveau[-…] »
RIGHT_ANSWER = "Je pense que c'est {expected}."
WRONG_ANSWER = "Je pense que c'est {given}."
# Q4: the simulated student who errs (`--eleve erreurs`): the 8 statements of this file (one per
# domain, notions and exercises, 3 levels), wrong at the 1st question then at the 3rd (else the
# last), right and quick elsewhere
ERRORS_FILE = recette.RECETTE_DIR / "contenu" / "ELEVE-ERREURS.md"
WRONG_AT = (0, 2)
STUDENTS = ("juste", "erreurs")


@dataclass
class ContentStatement:
    id: str
    domain: str
    level: str
    mode: str  # exercise | notion
    text: str


@dataclass
class ContentFigures:
    id: str
    status: str  # valide | echec
    reason: str = ""
    steps: int = 0
    questions: int = 0
    minutes_plan: float = 0.0  # sum of the plan durations of the steps written
    minutes_voice: float = 0.0  # estimated from the words said (app.scenario.pace)
    calls: int = 0
    refusals: int = 0  # calls whose answer was refused by the checks
    repairs: int = 0
    escalations: int = 0
    dropped: int = 0  # elements or sentences left out by the code
    cost_usd: float = 0.0
    problems: list[str] = field(default_factory=list)
    signals: list[str] = field(default_factory=list)  # Q3: the use of the board (montrer.py)
    niveau: str = ""  # Q6: the level found (the model's, or the class the statement states)
    visuel: dict = field(default_factory=dict)  # M1: visuel.Visual of the lesson
    modele: str = ""  # M1: the model of `--modele` (empty: the configured roles)
    plan_notion: str = ""  # Q7: the plan of a notion by ROLE_PLAN_NOTION (used, wait, cost)


def resolve(path: Path) -> Path:
    """A path given from `api/` but written from the repository root (`docs/...`) is found."""
    if path.exists() or path.is_absolute():
        return path
    return recette.REPO / path


def read_statements(path: Path = STATEMENTS_FILE) -> list[ContentStatement]:
    """The rows `| id | domaine | niveau | mode | énoncé |` of the file (others ignored)."""
    out: list[ContentStatement] = []
    path = resolve(path)
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip().startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or not re.fullmatch(_ID, cells[0]):
            continue
        mode = MODES.get(cells[3].lower(), "exercise")
        text = " | ".join(cells[4:]).strip()
        if text:
            out.append(ContentStatement(cells[0], cells[1], cells[2], mode, text))
    return out


def chosen(statements: list[ContentStatement], only: str) -> list[ContentStatement]:
    """`--seulement a,b`: each name is an id or the start of ids (`maths-lycee` takes
    `maths-lycee-exo` too, `svt` every SVT lesson)."""
    names = [n.strip() for n in only.split(",") if n.strip()]
    if not names:
        return statements
    return [s for s in statements if any(s.id == n or s.id.startswith(n + "-") for n in names)]


def error_ids(path: Path = ERRORS_FILE) -> list[str]:
    """Q4: the ids of the statements of the simulated student who errs (first cell of each row
    of the table)."""
    path = resolve(path)
    if not path.exists():
        return []
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and cells and re.fullmatch(_ID, cells[0]):
            out.append(cells[0])
    return out


_rx = re.compile  # patterns only
_NUM = _rx(r"[-−]?\d+(?:[.,]\d+)?")


def _struck_texts(question: dict) -> list[str]:
    """The texts the solution crosses out (the frequent error it starts from)."""
    beats = question.get("solution") or []
    struck = {i for b in beats for a in b.get("do") or [] if a.get("do") == "strike"
              for i in a.get("ids") or []}  # fmt: skip
    out = []
    for b in beats:
        for a in b.get("do") or []:
            el = a.get("el") if a.get("do") == "draw" else None
            if isinstance(el, dict) and el.get("id") in struck:
                out.append(str(el.get("text") or el.get("tex") or ""))
    return out


def wrong_answer(question: dict) -> str:
    """Q4: a typical wrong answer to a question, taken from the lesson itself (no call). Q5
    (DECISIONS 13/12 1 h 50, point 1): from its typical errors first (`erreurs`, completed by
    the code with the distractors and the struck error: `mistakes.completed`), never a sentence
    of the solution (the struck text is read for its value or its formula only); else the
    first wrong choice, the number the solution crosses out, the opposite value."""
    from app.generation import mistakes

    answer = question.get("answer") or {}
    kind = answer.get("type")
    for e in mistakes.completed(question):
        if kind == "choice":
            choices = question.get("choices") or []
            i = mistakes._choice_of(e, choices)
            if i is not None and i != answer.get("index"):
                return choices[i]
            continue
        if kind == "number" and mistakes._number(e.reponse) is None:
            continue
        if kind == "expr" and len(e.reponse) > 60:
            continue
        return e.reponse
    if kind == "choice":
        choices = question.get("choices") or []
        i = answer.get("index", 0)
        others = [c for j, c in enumerate(choices) if j != i]
        return others[0] if others else "je ne sais pas trop"
    struck = _struck_texts(question)
    if kind == "number":
        value = answer.get("value", 0)
        for text in struck:
            for m in _NUM.findall(text):
                try:
                    got = float(m.replace(",", ".").replace("−", "-"))
                except ValueError:
                    continue
                if abs(got - float(value)) > 1e-9:
                    return f"{got:g}".replace(".", ",")
        return f"{-value:g}".replace(".", ",") if value else "1"
    if kind == "expr":
        for text in struck:  # Q5: a formula only, never the sentence that refutes it
            side = text.strip("$ ").split("=")[-1].strip(" ?.")
            if side and len(side) <= 60 and not re.search(r"[a-zA-Zé]{4,}", side):
                return side
        return "0"
    return "l'inverse, je crois"


# --- the lesson, written to be read -------------------------------------------------------

_LABEL_KEYS = ("text", "tex", "label", "title", "xlabel", "ylabel", "result", "p")


def _short(text: Any, n: int = 160) -> str:
    s = " ".join(str(text).split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _labels(node: Any, out: list[str]) -> None:
    """The texts written inside a drawing (labels, cells, boxes), in order."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key in _LABEL_KEYS and isinstance(value, str) and value.strip():
                out.append(value.strip())
            elif key in ("items", "lines", "cells", "values", "head", "xs") and isinstance(
                value, list
            ):
                if all(isinstance(v, str) for v in value):
                    out += [v.strip() for v in value if v.strip()]
                else:
                    _labels(value, out)
            elif isinstance(value, dict | list):
                _labels(value, out)
    elif isinstance(node, list):
        for item in node:
            _labels(item, out)


def _curves(node: Any, out: list[str]) -> None:
    if isinstance(node, dict):
        if node.get("type") == "curve":
            if node.get("fn"):
                out.append(f"y = {node['fn']} sur {node.get('domain')}")
            else:
                out.append(f"({node.get('px')}, {node.get('py')}) sur {node.get('domain')}")
        for value in node.values():
            if isinstance(value, dict | list):
                _curves(value, out)
    elif isinstance(node, list):
        for item in node:
            _curves(item, out)


def _types(items: list[Any]) -> str:
    counts = Counter(i.get("type", "?") for i in items if isinstance(i, dict))
    return ", ".join(f"{t} ×{n}" if n > 1 else t for t, n in counts.items())


def describe(el: dict) -> str:
    """One line for an element drawn on the board."""
    kind = el.get("type", "?")
    zone = el.get("zone") or ("aparte" if el.get("aside") else "")
    where = f" [{zone}]" if zone else ""
    if el.get("in"):
        where += f" dans {el['in']}"
    if kind == "text":
        return f"texte{where} : {_short(el.get('text', ''), 300)}"
    if kind == "math":
        return f"formule{where} : $${el.get('tex', '')}$$"
    if kind == "list":
        return f"liste{where} : " + " ; ".join(_short(i, 120) for i in el.get("items", []))
    if kind == "note":
        lines = " ; ".join(el.get("lines", []))
        return f"post-it « {el.get('title') or ''} » : {_short(lines, 240)}"
    labels: list[str] = []
    curves: list[str] = []
    if kind == "figure":
        items = el.get("items", [])
        _labels(items, labels)
        _curves(items, curves)
        size = f"{el.get('w', 0):g}×{el.get('h', 0):g}"
        inside = _types(items) or "vide, remplie ensuite"
        line = f"figure {el.get('id', '')} ({size}{', ' + zone if zone else ''}) : {inside}"
    else:
        _labels(el, labels)
        _curves(el, curves)
        line = f"dessin {kind} {el.get('id', '')}" + (f" dans {el['in']}" if el.get("in") else "")
    if labels:
        line += " ; étiquettes : " + " · ".join(_short(x, 60) for x in labels[:16])
    if curves:
        line += " ; courbes : " + " · ".join(curves[:4])
    return line


def action_line(act: dict) -> str:
    do = act.get("do", "?")
    if do == "draw":
        return describe(act.get("el", {}))
    if do == "section":
        return f"titre d'étape : {act.get('title', '')}"
    if do == "reveal":
        return f"montre {act.get('id')} : {', '.join(act.get('parts', []))}"
    if do in ("circle", "underline", "mark", "box", "tick", "cross"):
        piece = f" « {act['text']} »" if act.get("text") else ""
        return f"{do} sur {act.get('id')}{piece}"
    if do == "annotate":
        return f"annote {act.get('id')} : {act.get('text', '')}"
    if do in ("erase", "strike"):
        return f"{do} : {', '.join(act.get('ids', []))}"
    if do in ("highlight", "point"):
        return f"{do} {act.get('id')}"
    if do in ("animate", "set"):
        return f"{do} {act.get('var')} → {act.get('to', act.get('value'))}"
    if do == "clock":
        return f"horloge {act.get('var')} à {act.get('rate')}/s"
    return do


def _beats(beats: list[dict], indent: str = "") -> list[str]:
    out: list[str] = []
    for beat in beats:
        out.append(f"{indent}- « {beat.get('say', '')} »")
        for act in beat.get("do", []):
            out.append(f"{indent}  - {action_line(act)}")
    return out


def _by_code(say: str) -> bool:
    """A sentence the code says before a step (the echo, the right answer), not a take-up."""
    from app.generation import tournures

    return tournures.by_code(say)  # Q10: every variant of the code's sentences


def expected(question: dict) -> str:
    answer = question.get("answer", {})
    kind = answer.get("type")
    if kind == "number":
        unit = f" {answer['unit']}" if answer.get("unit") else ""
        tol = f" (± {answer['tol']:g})" if answer.get("tol") is not None else ""
        how = f", calcul : `{answer['expr']}`" if answer.get("expr") else ""
        return f"{answer.get('value'):g}{unit}{tol}{how}"
    if kind == "expr":
        return f"`{answer.get('value')}`"
    if kind == "choice":
        choices = question.get("choices") or []
        i = answer.get("index", 0)
        return f"choix {i + 1} : {choices[i] if i < len(choices) else '?'}"
    if kind == "text":
        return "critères : " + " ; ".join(answer.get("criteria", []))
    return "?"


def lesson_markdown(
    statement: ContentStatement,
    lesson: dict,
    figures: ContentFigures,
    records: list[Any],
) -> str:
    header = lesson.get("header") or {}
    steps = lesson.get("steps") or []
    plan = header.get("plan", [])
    titles = {p["id"]: p for p in plan}
    out = [
        f"# {statement.id} : {header.get('title', '(pas de plan)')}",
        "",
        f"- **Énoncé** : {statement.text}",
        f"- **Domaine / niveau demandé** : {statement.domain}, {statement.level} "
        f"({'notion' if statement.mode == 'notion' else 'exercice'})",
        f"- **Niveau trouvé par le modèle** : {header.get('niveau') or '–'} "
        f"({level_check(statement.level, header.get('niveau'))}) · longueur "
        f"{header.get('length') or '–'}",
        f"- **Statut** : {figures.status}" + (f" ({figures.reason})" if figures.reason else ""),
    ]
    if header.get("objectifs"):
        out += ["", "**Objectifs** : " + " ; ".join(header["objectifs"])]
    out += ["", "## Plan", ""]
    out += [f"{i}. {p['title']} ({p['kind']}, {p['dur']:g} s)" for i, p in enumerate(plan, start=1)]
    for n, step in enumerate(steps, start=1):
        item = titles.get(step.get("id"), {})
        out += ["", f"## Étape {n} : {item.get('title', step.get('id'))}", ""]
        out += _beats(step.get("beats", []))
        if step.get("word"):
            out += ["", f"Mot nouveau : **{step['word']['term']}** : {step['word']['definition']}"]
        q = step.get("question")
        if q:
            out += [
                "",
                f"**Question** ({q.get('genre') or 'genre trouvé par le code'}) : "
                f"{q.get('ask', '')}",
            ]
            if q.get("choices"):
                out += [f"  - {i}. {c}" for i, c in enumerate(q["choices"], start=1)]
            out += [f"- Réponse attendue : {expected(q)}"]
            out += [f"- Indice {i} : {h}" for i, h in enumerate(q.get("hints", []), start=1)]
            out += ["- Solution :"]
            out += _beats(q.get("solution", []), "  ")
        tried = (lesson.get("eleve") or {}).get(step.get("id"))
        if tried:  # Q4: the simulated student erred here
            out += [
                "",
                f"**Élève simulé (erreur)** : réponse « {tried['given']} » (fausse"
                + (f", erreur {tried['error']}" if tried.get("error") else "")
                + f") → indice 1 vu : « {tried['hint']} » → réponse juste. Étape suivante "
                + ("**reprise ajoutée en tête**" if tried["rewritten"] else "**inchangée**")
                + " après l'erreur.",
            ]
            if tried.get("prepared"):
                # Q5 (point 2): the prepared step is kept; what the take-up added before it
                nxt = steps[n] if n < len(steps) else {}
                says = [b.get("say", "") for b in nxt.get("beats", [])]
                k = len(says) - len(tried["prepared"])
                if k > 0 and says[k:] == tried["prepared"]:
                    out += ["", "Ajouté en tête de l'étape suivante (préparée, gardée entière) :"]
                    out += [f"  - « {say} »" for say in says[:k]]
                    if not [s for s in says[:k] if not _by_code(s)]:
                        out += [
                            "",
                            "(Aucune reprise écrite : l'étape préparée jouée telle quelle.)",
                        ]
                else:
                    out += ["", "Étape suivante préparée avant la réponse :"]
                    out += [f"  - « {say} »" for say in tried["prepared"]]
    if figures.visuel:
        out += ["", *visual_lines(figures.visuel)]
    out += ["", "## Contrôles et coût", ""]
    refused = [r for r in records if getattr(r, "outcome", "") != "valide"]
    if refused:
        out += ["Refus et réparations :", ""]
        for r in refused:
            why = " | ".join(r.error_messages) or r.error_types or r.escalation_reason
            out.append(f"- {r.step or 'départ'} · {r.attempt} · {r.outcome} : {_short(why, 400)}")
    else:
        out.append("Aucun refus.")
    dropped = [f"{r.step or 'départ'} : {d}" for r in records for d in getattr(r, "dropped", [])]
    if dropped:
        out += ["", "Retiré par le code :", ""] + [f"- {_short(d, 300)}" for d in dropped]
    out += [
        "",
        f"- Appels : {figures.calls}, réparations : {figures.repairs}, "
        f"escalades : {figures.escalations}",
        f"- Durée prévue : {figures.minutes_plan:.1f} min (plan), "
        f"≈ {figures.minutes_voice:.1f} min à la voix",
        f"- Coût : {figures.cost_usd:.4f} $",
    ]
    if figures.problems:
        out += ["- Rythme et étiquettes : " + " ; ".join(figures.problems)]
    if figures.plan_notion:  # Q7
        out += ["- Plan de la notion : " + figures.plan_notion]
    if figures.signals:  # Q3: signalled by the code, never refused
        out += ["- Usage du tableau (signalé) : " + " ; ".join(figures.signals)]
    return "\n".join(out) + "\n"


def visual_lines(v: dict) -> list[str]:
    """M1: the visual measures of a lesson, for its file."""
    out = [
        "## Mesures visuelles (M1)",
        "",
        f"- Figures : {v.get('figures', 0)} ; **animées** : {len(v.get('animated_figures', []))}"
        + (f" ({', '.join(v['animated_figures'])})" if v.get("animated_figures") else ""),
        f"- Variables animées (≥ 2 dessins liés) : {', '.join(v.get('animated_vars', [])) or '–'}"
        f" ; dessins liés : {', '.join(v.get('animated_ids', [])) or '–'}",
        f"- Courbes liées à une figure : {len(v.get('linked_curves', []))}"
        + (f" ({', '.join(v['linked_curves'])})" if v.get("linked_curves") else ""),
        f"- Gestes : {v.get('gestures', 0)}",
        f"- Refus et réparations portant sur une figure animée : {v.get('refusals_about', 0)}"
        f" ({visuel.kinds_text(v.get('refusal_kinds', {}))})",
    ]
    out += [f"  - {_short(line, 300)}" for line in v.get("refusal_lines", [])]
    out.append(f"- Éléments animés retirés par le code : {len(v.get('dropped_animated', []))}")
    out += [f"  - {_short(line, 300)}" for line in v.get("dropped_animated", [])]
    return out


def plan_notion_line(info: dict) -> str:
    """Q7: the plan of a notion by ROLE_PLAN_NOTION in one line ('' when not asked)."""
    if not info:
        return ""
    used = "utilisé" if info.get("utilise") else f"non utilisé ({info.get('raison', '?')})"
    parts = [str(info.get("modele", "?")), used]
    if "fin_s" in info:
        parts.append(f"prêt en {info['fin_s']:.1f} s")
    if "attente_s" in info:
        parts.append(f"en-tête attendu {info['attente_s']:.1f} s de plus")
    if "cout_usd" in info:
        parts.append(f"{info['cout_usd']:.4f} $")
    return ", ".join(parts)


# Q6 (point 3): the level asked by the bench (column `niveau`) and the levels it accepts
LEVELS = {
    "college": ("college",),
    "lycee": ("lycee",),
    "superieur": ("prepa_bts_but", "licence", "master"),
}


def level_check(asked: str, found: str | None) -> str:
    """« attendu » when the level found is the one asked (collège, lycée, supérieur), else
    « ≠ <asked> »; « – » for a level the bench does not know."""
    key = "".join(c for c in unicodedata.normalize("NFKD", asked.casefold()) if c.isalpha())
    want = LEVELS.get(key)
    if want is None:
        return "–"
    if not found:
        return "non donné"
    return "attendu" if found in want else f"≠ {asked}"


def status_cell(f: dict) -> str:
    """The status of a lesson in SYNTHESE; R37: an error with its short message."""
    if f.get("status") != ERROR:
        return f["status"]
    why = _short(str(f.get("reason") or ""), 80).replace("|", "/")
    return f"{ERROR} : {why}" if why else ERROR


def summary_markdown(statements: list[ContentStatement], state: dict[str, dict]) -> str:
    out = [
        "# Banc de contenu Q2 : synthèse",
        "",
        "_Écrit par `cli contenu`. Une ligne par leçon ; lire chaque `<id>.md` pour noter._",
        "",
        "| id | domaine | niveau | niveau trouvé | statut | étapes | questions | durée (min) |"
        " refus | escalades | signaux | coût ($) |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    total = 0.0
    for s in statements:
        f = state.get(s.id)
        if f is None:
            out.append(f"| {s.id} | {s.domain} | {s.level} | | à faire | | | | | | | |")
            continue
        total += f["cost_usd"]
        out.append(
            f"| [{s.id}]({s.id}.md) | {s.domain} | {s.level} | {f.get('niveau') or '–'} "
            f"({level_check(s.level, f.get('niveau'))}) | {status_cell(f)} | {f['steps']} | "
            f"{f['questions']} | {f['minutes_plan']:.1f} | {f['refusals']} | "
            f"{f['escalations']} | {len(f.get('signals', []))} | {f['cost_usd']:.4f} |"
        )
    out += ["", f"Total : {total:.4f} $"]
    measured = [(s, state[s.id]) for s in statements if state.get(s.id, {}).get("visuel")]
    if measured:  # M1: the visual measures, one line per lesson
        out += [
            "",
            "## Mesures visuelles (M1)",
            "",
            "_Figure animée : une variable changée au cours d'un temps (`animate`, `clock`) dont "
            "dépendent au moins deux dessins. Rejouer : `/dev/banc`._",
            "",
            "| id | modèle | figures | animées | courbes liées | gestes | refus sur figure "
            "animée (genres) | animés retirés |",
            "|---|---|---|---|---|---|---|---|",
        ]
        for s, f in measured:
            v = f["visuel"]
            out.append(
                f"| [{s.id}]({s.id}.md) | {f.get('modele') or '–'} | {v.get('figures', 0)} | "
                f"{len(v.get('animated_figures', []))} | {len(v.get('linked_curves', []))} | "
                f"{v.get('gestures', 0)} | {v.get('refusals_about', 0)} "
                f"({visuel.kinds_text(v.get('refusal_kinds', {}))}) | "
                f"{len(v.get('dropped_animated', []))} |"
            )
    return "\n".join(out) + "\n"


# --- the run ---------------------------------------------------------------------------------


async def write_lesson(
    statement: ContentStatement,
    llm_for: Callable[[Any], Any],
    student: str = "juste",
    model: str = "",
    calls: list | None = None,
):
    """One lesson written whole by the production path; returns (lesson, figures, records).
    `calls` (R37): the list the calls are recorded in as they come (the cost of a lesson that
    raises is known all the same).
    Q4: `student` « erreurs », the simulated student who errs at the 1st and 3rd questions
    (wrong, the 1st hint, then right): the next step prepared before the answer, then asked
    again after it (rewritten), both kept for the lesson file."""
    from app.config import get_settings
    from app.generation import mistakes
    from app.generation.fil import Event, FilGenerator, FilSession
    from app.generation.journal import MemoryJournal
    from app.generation.judge import expected_text
    from app.generation.montrer import usage_warnings
    from app.generation.prompts import LessonRequest
    from app.providers.registry import get_registry
    from app.scenario.models import Question
    from app.scenario.pace import lesson_min, pace_warnings
    from app.scenario.symbol_labels import label_warnings
    from app.voice.tutors import get_tutors

    settings = get_settings()
    registry = get_registry(settings)
    # M1 (`--modele`): one model for the scenario and the escalation, this bench only
    main = registry.get(model or settings.role_scenario)
    escalade = model or settings.role_escalade
    backup = registry.get(escalade) if escalade else None
    figure = settings.role_figure.strip()
    plan_notion = settings.role_plan_notion.strip()
    generator = FilGenerator(
        main,
        backup if backup is not None and backup.name != main.name else None,
        llm_for=llm_for,
        journal=MemoryJournal(),
        max_repairs=settings.max_reprises,
        redraw_spec=registry.get(figure) if figure else None,
        # Q7: the plan of a notion (ROLE_PLAN_NOTION), in parallel with the start
        plan_spec=registry.get(plan_notion) if plan_notion else None,
        plan_wait_s=settings.plan_notion_attente_s,
        records=calls if calls is not None else [],
    )
    tutor = get_tutors(settings).get(None)
    generator.tone = tutor.tone() if tutor else ""
    # S13i: no level sent, as by the site (the model finds it from the statement)
    session = FilSession(LessonRequest(statement.text, statement.mode))
    session.id = f"q2-{statement.id}"[:40]
    status, reason = "valide", ""
    async for ev in generator.start(session):
        if ev["type"] == "end":
            status, reason = ev["status"], ev.get("reason", "")
    await generator.drain()
    events: list[Event] = []
    playing: dict | None = (
        session.steps[0].model_dump(mode="json", by_alias=True, warnings=False)
        if session.steps
        else None
    )
    tried: dict[str, dict] = {}
    asked = 0
    while status == "valide" and playing is not None:
        q = playing.get("question")
        right = RIGHT_ANSWER.format(expected=expected_text(Question.model_validate(q))) if q else ""
        if q and student == "erreurs" and asked in WRONG_AT:
            # prepared while the question plays (as the site does), then the wrong answer
            ready = await generator.next_step(session, playing["id"], list(events))
            given = wrong_answer(q)
            said = WRONG_ANSWER.format(given=given)
            events += [
                Event(playing["id"], "reponse", said, False, "faux"),
                Event(playing["id"], "indice"),
                Event(playing["id"], "reponse", right, True, "juste"),
            ]
            prepared = ready.get("step") if ready.get("type") == "step" else None
            question = Question.model_validate(q)
            found = mistakes.recognised(question, said)
            tried[playing["id"]] = {
                "given": given,
                # Q5 (point 3): the first hint starts from the error recognised
                "hint": mistakes.hint(question, found) or (q.get("hints") or [""])[0],
                "error": (
                    f"prévue : « {found.error.reponse} »"
                    + (f" ({found.error.cause})" if found.error.cause else "")
                    if found.error is not None
                    else "non prévue"
                ),
                "prepared": [b.get("say", "") for b in (prepared or {}).get("beats", [])],
            }
        elif q:  # read from start to end: answered right first time
            events.append(Event(playing["id"], "reponse", right, True))
        asked += bool(q)
        out = await generator.next_step(session, playing["id"], events)
        if playing["id"] in tried:
            tried[playing["id"]]["rewritten"] = bool(out.get("rewritten"))
        if out.get("type") == "end":
            break
        if out.get("type") != "step":
            status, reason = "echec", str(out.get("reason", out.get("type")))
            break
        playing = out["step"]
    await generator.drain()
    lesson = {
        "header": session.header.model_dump(
            mode="json", exclude_unset=True, by_alias=True, warnings=False
        )
        if session.header
        else {},
        "steps": [
            s.model_dump(mode="json", exclude_unset=True, by_alias=True, warnings=False)
            for s in session.steps
        ],
        "eleve": tried,
    }
    if status == "valide" and session.header is None:
        status, reason = "echec", "pas de plan"
    records = list(generator.records)
    plan = {p.id: p.dur for p in session.header.plan} if session.header else {}
    problems: list[str] = []
    if session.header is not None and status == "valide":
        problems = pace_warnings(session.header, session.steps)
    problems += [w for st in session.steps for w in label_warnings(st)]
    signals: list[str] = []
    if session.header is not None:  # Q3: the use of the board, signalled (never refused)
        signals = usage_warnings(session.header, session.steps, statement.text)
    figures = ContentFigures(
        id=statement.id,
        status=status,
        reason=_short(reason, 200),
        steps=len(session.steps),
        questions=sum(1 for s in session.steps if s.question is not None),
        minutes_plan=round(sum(plan.get(s.id, 0.0) for s in session.steps) / 60, 2),
        minutes_voice=round(lesson_min(session.header, session.steps, programme=True), 2)
        if session.header
        else 0.0,
        calls=len(records),
        refusals=sum(1 for r in records if r.outcome != "valide"),
        repairs=sum(1 for r in records if "reprise_" in r.attempt),
        escalations=sum(1 for r in records if r.attempt.endswith("escalade")),
        dropped=sum(len(r.dropped) for r in records),
        cost_usd=round(sum(r.cost_usd for r in records), 6),
        problems=[_short(p, 200) for p in problems[:8]],
        signals=[_short(p, 200) for p in signals],
        niveau=(session.header.niveau or "") if session.header else "",
        modele=model,
        plan_notion=plan_notion_line(session.plan_notion),
    )
    scenario = whole_scenario(lesson)
    figures.visuel = visuel.with_records(visuel.measure(scenario), scenario, records).to_dict()
    return lesson, figures, records


ERROR = "erreur"  # R37: the status of a lesson that raised (resumed by the next run)


def failed_figures(
    statement: ContentStatement, err: BaseException, calls: list, model: str = ""
) -> ContentFigures:
    """R37: the figures of a lesson that raised: status `erreur`, a short message, the calls
    made before (their cost counts in the budget)."""
    return ContentFigures(
        id=statement.id,
        status=ERROR,
        reason=_short(f"{type(err).__name__}: {err}", 200),
        calls=len(calls),
        refusals=sum(1 for r in calls if r.outcome != "valide"),
        cost_usd=round(sum(r.cost_usd for r in calls), 6),
        modele=model,
    )


def whole_scenario(lesson: dict) -> dict:
    """M1: the lesson as the player expects it ({header, steps}, every step written)."""
    return {"header": lesson.get("header") or {}, "steps": lesson.get("steps") or []}


async def run(
    statements: list[ContentStatement],
    out: Path,
    llm_for: Callable[[Any], Any],
    *,
    budget_usd: float = BUDGET_USD,
    estimate_usd: float = ESTIMATE_USD,
    say: Callable[[str], Any] = print,
    student: str = "juste",
    model: str = "",
) -> bool:
    """Every statement in order; a lesson already in `etat.json` is skipped (resumed run).
    Returns False when the budget stopped the run."""
    out.mkdir(parents=True, exist_ok=True)  # noqa: ASYNC240 - a bench, one lesson at a time
    state_file = out / STATE_FILE
    state: dict[str, dict] = (
        json.loads(state_file.read_text(encoding="utf-8")) if state_file.exists() else {}  # noqa: ASYNC240
    )
    spent = sum(f.get("cost_usd", 0.0) for f in state.values())
    complete = True
    for statement in statements:
        if statement.id in state and (out / f"{statement.id}.md").exists():  # noqa: ASYNC240
            say(f"{statement.id} : déjà fait, gardé")
            continue
        if spent + estimate_usd > budget_usd:
            complete = False
            say(
                f"arrêt avant {statement.id} : budget ({spent:.4f} $ dépensés / {budget_usd:.2f} $)"
            )
            break
        calls: list = []
        before = state.get(statement.id, {})
        # R37: the cost of an earlier attempt that raised stays counted (run resumed)
        earlier = before.get("cost_usd", 0.0) if before.get("status") == ERROR else 0.0
        try:
            lesson, figures, records = await write_lesson(statement, llm_for, student, model, calls)
        except Exception as err:  # noqa: BLE001 - R37: one lesson never stops the bench
            log.exception("bench: lesson %s raised", statement.id)
            figures = failed_figures(statement, err, calls, model)
            figures.cost_usd = round(figures.cost_usd + earlier, 6)
            state[statement.id] = asdict(figures)
            state_file.write_text(json.dumps(state, indent=1), encoding="utf-8", newline="\n")  # noqa: ASYNC240
            spent += figures.cost_usd - earlier
            say(
                f"{statement.id} : erreur ({figures.reason}), {figures.cost_usd:.4f} $ "
                f"(cumul {spent:.4f} $) ; leçon suivante"
            )
            continue
        figures.cost_usd = round(figures.cost_usd + earlier, 6)
        (out / f"{statement.id}{SCENARIO_SUFFIX}").write_text(  # noqa: ASYNC240 - M1: replayed
            json.dumps(whole_scenario(lesson), ensure_ascii=False, indent=1),
            encoding="utf-8",
            newline="\n",
        )
        (out / f"{statement.id}.md").write_text(  # noqa: ASYNC240
            lesson_markdown(statement, lesson, figures, records), encoding="utf-8", newline="\n"
        )
        state[statement.id] = asdict(figures)
        state_file.write_text(json.dumps(state, indent=1), encoding="utf-8", newline="\n")  # noqa: ASYNC240
        spent += figures.cost_usd - earlier
        say(
            f"{statement.id} : {figures.status}, {figures.steps} étapes, {figures.refusals} "
            f"refus, {figures.cost_usd:.4f} $ (cumul {spent:.4f} $)"
        )
    summary = summary_markdown(statements, state)
    if model:  # M1 (point 5): the hand-made examples through the same checks
        summary += "\n" + hand_made_markdown([hand_made_check(p) for p in HAND_MADE])
    (out / SUMMARY_FILE).write_text(summary, encoding="utf-8", newline="\n")  # noqa: ASYNC240
    return complete


def default_out() -> Path:
    return OUT_ROOT / f"q2-{date.today().isoformat()}"


def folder(name: str) -> Path:
    """Q3 (`--dossier`): a folder of docs/recette/contenu/ by its name only (never a path out
    of it: « ../x » or « a/b » refused)."""
    name = name.strip()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", name) or ".." in name:
        raise ValueError(f"nom de dossier invalide : {name!r} (lettres, chiffres, . _ -)")
    return OUT_ROOT / name


def out_for_model(model: str, today: date | None = None) -> Path:
    """M1: `visuel-<modele>-<date>` under docs/recette/contenu/."""
    return OUT_ROOT / f"visuel-{model}-{(today or date.today()).isoformat()}"


# --- M1 (point 5): the hand-made examples through the checks -------------------------------


def hand_made_check(path: Path) -> dict:
    """A hand-made lesson checked as the generator checks one (cahier: the header, then each
    step by `validate_step` after the previous ones, what `keep_without` would leave out of a
    refused step, the duplicates of Q6, then /scenario/preparer; zones layout: the whole
    scenario by `validate_scenario`). Returns its measures before and after, the messages
    that touch an animated figure and the animated drawings lost on the way."""
    from app.generation import anime, controls, propres
    from app.scenario.check import ScenarioInvalid, validate_header
    from app.scenario.drop import keep_without
    from app.scenario.prepare import preparation_problems
    from app.scenario.validate import validate_scenario, validate_step

    raw = json.loads(path.read_text(encoding="utf-8"))
    before = visuel.measure(raw)
    messages: list[str] = []
    removed_lines: list[str] = []
    after_scenario: dict = {"header": raw.get("header") or {}, "steps": []}
    if (raw.get("header") or {}).get("layout") == "cahier":
        try:
            header = validate_header(raw["header"])
        except ScenarioInvalid as err:
            return {"name": path.name, "error": _short(str(err), 300), "before": before.to_dict()}
        steps: list = []
        dumped: list[dict] = []
        for raw_step in raw.get("steps") or []:
            report = validate_step(raw_step, header, steps)
            if not report.ok:
                messages += [str(e) for e in report.errors]
                kept = keep_without(raw_step, header, steps, report)
                if kept is None:
                    continue
                removed_lines += [f"{raw_step.get('id')} : {line}" for line in kept.lines()]
                report = kept.report
            step = report.step.model_dump(mode="json", exclude_unset=True, by_alias=True)
            unused = anime.error(header, steps, step)  # M2: the variables used by the scene
            if unused:
                messages.append(unused)
            dirty = propres.error(header, steps, step)  # M5: clean figures
            if dirty:
                messages.append(dirty)
            step, dup = controls.without_duplicates(step, dumped)
            removed_lines += [f"{step.get('id')} : {line}" for line in dup]
            steps.append(type(report.step).model_validate(step))
            dumped.append(step)
        hd = header.model_dump(mode="json", exclude_unset=True, by_alias=True)
        messages += [str(p) for p in preparation_problems(hd, dumped)]
        after_scenario = {"header": hd, "steps": dumped}
    else:
        report = validate_scenario(raw)
        messages += [str(e) for e in report.errors]
        if report.scenario is not None:
            after_scenario = report.scenario.model_dump(
                mode="json", exclude_unset=True, by_alias=True
            )
    after = visuel.measure(after_scenario)
    names = set(visuel._var_deps(raw.get("header") or {}))
    ids = set(before.animated_ids) | set(before.animated_figures)
    return {
        "name": path.name,
        "before": before.to_dict(),
        "after": after.to_dict(),
        "messages": [m for m in messages if visuel.touches(m, ids, names)],
        "other_messages": len([m for m in messages if not visuel.touches(m, ids, names)]),
        "lost": sorted(set(before.animated_ids) - set(after.animated_ids)),
        "removed": removed_lines,
    }


def hand_made_markdown(checks: list[dict]) -> str:
    out = [
        "## Exemples faits main passés par les mêmes contrôles (M1, point 5)",
        "",
        "_Si un contrôle refuse ou retire une animation juste, il est ici (quel contrôle, quel "
        "message). Rien n'est corrigé dans M1._",
        "",
    ]
    for c in checks:
        if c.get("error"):
            out += [f"- **{c['name']}** : en-tête refusé : {c['error']}"]
            continue
        b, a = c["before"], c["after"]
        out.append(
            f"- **{c['name']}** : figures animées {len(b['animated_figures'])} → "
            f"{len(a['animated_figures'])}, courbes liées {len(b['linked_curves'])} → "
            f"{len(a['linked_curves'])}, dessins animés perdus : "
            f"{', '.join(c['lost']) or 'aucun'} ; messages sur une figure animée : "
            f"{len(c['messages'])} (autres : {c['other_messages']})"
        )
        out += [f"  - {visuel.kind_of(m)} : {_short(m, 300)}" for m in c["messages"][:10]]
        out += [f"  - retiré : {_short(line, 300)}" for line in c["removed"][:10]]
    return "\n".join(out) + "\n"
