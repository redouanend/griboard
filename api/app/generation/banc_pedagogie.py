"""P2 (feedback 93): the bench of the lessons' pedagogy, on the statements 1 to 16 of the recette.

What a lesson must hold (`docs/PROMPT_SCENARIO.md` § 3, `questions.FIL_QUESTION_GENRE`):
- `situation`: a concrete situation of everyday life in the first two steps (before the
  definition);
- `prediction`: a prediction early (a `predire` question, or a « à ton avis… ? » said, in the
  first two steps of the plan);
- `piege`: the most tempting wrong answer explained in a solution (« On pourrait penser à …
  parce que … »); `entoure`: that solution circles something (the wrong answer);
- `autrement_dit`: an obscure sentence translated (« Autrement dit : … »);
- `calcul_eleve`: the student computes (a `calcul` question, or a number / expression to find);
- `methode` (« Mon exercice » only, the method of the exercises): the method asked before each step
  of the resolution: the first question asks what to do (« quelle opération… ? »), and never
  two questions in a row without such a method question; a notion has no such mark (shown « – »).
The first three are the essential ones (`ESSENTIAL`). The marks are found by the code in the
lesson's text (sentences said and written): an estimate, read the lessons to judge.

Three ways to play it:
- `--fichiers` (free): the lessons recorded in `docs/recette/scenarios` (written by real models
  with the prompts of before P2): the measure « avant »;
- simulated (default, free, tests): each lesson played « au fil » by the simulated model and the
  simulated student (`fil_compare.play_lesson`): checks the rules are sent with each lesson
  (`consignes`: system prompt, first question asked as a prediction, tempting error told with
  each question step); the simulated model replays recorded lessons, so its marks are those of
  before;
- `--reel` (paid, run by Redouane): the model of ROLE_SCENARIO (ROLE_ESCALADE behind it), through
  the adaptation module; the cost is estimated first, and no new lesson starts once `--budget` is
  spent. Lessons written in `--sortie` (default `docs/retours/P2`), one JSON each, and
  `RESULTATS.md`.

`uv run python -m app.generation.banc_pedagogie [--fichiers | --reel] [--enonces 1,9,13]`
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import sys
import unicodedata
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from app.scenario import recette

NUMS = tuple(range(1, 17))  # the 16 statements of ENONCES.md (P2)
MARKS = ("situation", "prediction", "piege", "entoure", "autrement_dit", "calcul_eleve", "methode")
ESSENTIAL = ("situation", "prediction", "piege")
LABELS = {
    "situation": "situation",
    "prediction": "prédiction",
    "piege": "piège",
    "entoure": "entouré",
    "autrement_dit": "autrement dit",
    "calcul_eleve": "calcul élève",
    "methode": "méthode d'abord",
}
# measured after G1 (RETOURS essai-1012): 0,017 to 0,027 $ of text a lesson with Haiku, no
# escalation; a margin for the repairs and one escalation now and then
ESTIMATE_USD = 0.04
BUDGET_USD = 1.5
OUT_DIR = recette.REPO / "docs" / "retours" / "P2"

# the rules the prompts must carry (checked in what is sent to the model)
# Q3 (DECISIONS 12/12 20 h 30): the search on the step that resists, after an example in a
# notion; the most frequent error written, struck out and refuted
RULE_SYSTEM = ("situation concrète", "pas qui résiste", "erreur la plus fréquente", "Autrement dit")
RULE_FIRST = "C'est la 1re question de la leçon"  # Q12
RULE_TRAP = "Amène l'erreur autrement"  # Q11: the ways to bring the error, every question
RULE_METHOD = "sur le pas qui résiste, demande d'abord ce qu'on fait"

_SITUATION = (
    "imagine",
    "tu as deja",
    "tu as sans doute",
    "quand tu",
    "pense a",
    "dans la vie",
    "au quotidien",
    "tous les jours",
    "comme quand",
    "chez toi",
    "a la maison",
    "dans la rue",
    "a velo",
    "sur l'etiquette",
    "au supermarche",
    "dans un magasin",
    "ton telephone",
    "suppose que tu",
    "tu es ",
    "tu fais",
    "tu veux",
    "tu prends",
)
_PREDICT = (
    "a ton avis",
    "selon toi",
    "devine",
    "predis",
    "qu'est-ce qui va",
    "que va-t-il",
    "que se passe-t-il si",
    "va-t-il",
    "va-t-elle",
    "plus vite ou moins vite",
)
_METHOD = (
    "quelle operation",
    "que fais-tu",
    "que fait-on",
    "qu'est-ce qu'on fait",
    "on fait quoi",
    "quelle methode",
    "quelle formule",
    "quelle regle",
    "par quoi commence",
    "quelle est la premiere etape",
    "quelle etape",
    "comment faire",
    "comment fais-tu",
    "comment on",
    "que faut-il",
    "quel outil",
    "quelle propriete",
    "quelle loi",
)
_TRAP = (
    "on pourrait penser",
    "on pourrait croire",
    "on serait tente",
    "tu pourrais penser",
    "tu pourrais croire",
    "erreur tentante",
    "le piege",
    "piege classique",
)


def _flat(text: str) -> str:
    """Lower case, no accents, plain apostrophes and spaces."""
    text = unicodedata.normalize("NFKD", text.casefold().replace("’", "'"))
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text)


def _strings(node: Any, keys: tuple[str, ...] = ("say", "text", "ask", "title")) -> list[str]:
    """Every text of these fields in a node (sentences said, texts written, questions)."""
    out: list[str] = []
    if isinstance(node, dict):
        for k, v in node.items():
            if k in keys and isinstance(v, str):
                out.append(v)
            elif k == "items" and isinstance(v, list) and all(isinstance(i, str) for i in v):
                out += v
            else:
                out += _strings(v, keys)
    elif isinstance(node, list):
        for v in node:
            out += _strings(v, keys)
    return out


def _has(texts: list[str], words: tuple[str, ...]) -> bool:
    flat = [_flat(t) for t in texts]
    return any(w in t for t in flat for w in words)


def _mini(step_id: str) -> bool:
    return re.fullmatch(r"q\d+t?", str(step_id)) is not None


def _genre(question: dict) -> str:
    if question.get("genre"):
        return _flat(str(question["genre"]))
    kind = (question.get("answer") or {}).get("type")
    if kind in ("number", "expr"):
        return "calcul"
    return ""


def _circles(node: Any) -> bool:
    if isinstance(node, dict):
        if node.get("do") in ("circle", "cross"):
            return True
        return any(_circles(v) for v in node.values())
    if isinstance(node, list):
        return any(_circles(v) for v in node)
    return False


def _method(lesson: dict, questions: list[dict]) -> bool | None:
    """« Mon exercice »: the method asked before each step (see the module docstring); None
    for another mode."""
    if (lesson.get("header") or {}).get("mode", "exercise") != "exercise":
        return None
    asks = [_has([str(q.get("ask", ""))], _METHOD) for q in questions]
    # each step opens with its method question: never two steps in a row without one
    in_a_row = any(not a and not b for a, b in zip(asks, asks[1:], strict=False))
    return bool(asks) and asks[0] and not in_a_row


def marks(lesson: dict) -> dict[str, bool | None]:
    """The pedagogy marks of a lesson (`{"header": …, "steps": […]}`, as JSON)."""
    steps = [s for s in lesson.get("steps") or [] if not _mini(s.get("id", ""))]
    early = steps[:2]
    questions = [s["question"] for s in lesson.get("steps") or [] if s.get("question")]
    early_questions = [s["question"] for s in early if s.get("question")]
    traps = [q for q in questions if _has(_strings(q.get("solution") or []), _TRAP)]
    every = _strings(lesson.get("steps") or [])
    return {
        "situation": _has(_strings([s.get("beats") for s in early]), _SITUATION),
        "prediction": any(_genre(q).startswith("predi") for q in early_questions)
        or _has(_strings([s.get("beats") for s in early], ("say",)), _PREDICT),
        "piege": bool(traps),
        "entoure": any(_circles(q.get("solution")) for q in traps),
        "autrement_dit": _has(every, ("autrement dit",)),
        "calcul_eleve": any(_genre(q) == "calcul" for q in questions),
        "methode": _method(lesson, questions),
    }


@dataclass
class Row:
    num: int
    marks: dict[str, bool | None]
    status: str = "valide"
    rules: dict[str, bool] = field(default_factory=dict)  # rules found in what was sent
    cost_usd: float = 0.0
    reason: str = ""

    @property
    def complete(self) -> bool:
        return all(self.marks.get(m) for m in ESSENTIAL)


def _sign(value: bool | None, yes: str, no: str) -> str:
    return "–" if value is None else yes if value else no


def line(row: Row) -> str:
    shown = " ".join(f"{LABELS[m]} {_sign(row.marks.get(m), '✓', '✗')}" for m in MARKS)
    sent = ""
    if row.rules:
        sent = f" | consignes {sum(row.rules.values())}/{len(row.rules)}"
    cost = f" | {row.cost_usd:.4f} $" if row.cost_usd else ""
    why = f" ({row.reason})" if row.reason else ""
    return f"{row.num:02d} {row.status}{why} | {shown}{sent}{cost}"


def summary(rows: list[Row], what: str) -> str:
    n = len(rows)
    counts = ", ".join(
        f"{LABELS[m]} {sum(1 for r in rows if r.marks.get(m))}/"
        f"{sum(1 for r in rows if r.marks.get(m, False) is not None)}"
        for m in MARKS
    )
    whole = sum(1 for r in rows if r.complete)
    cost = sum(r.cost_usd for r in rows)
    sent = [r for r in rows if r.rules]
    rules = ""
    if sent:
        rules = f" ; consignes envoyées complètes : {sum(all(r.rules.values()) for r in sent)}/{n}"
    return (
        f"{what} : {counts} ; les trois essentiels (situation, prédiction, piège) : "
        f"{whole}/{n}{rules} ; coût {cost:.4f} $"
    )


# --- sources ---------------------------------------------------------------------------------


def recorded(nums: tuple[int, ...] = NUMS) -> list[Row]:
    """The lessons recorded in docs/recette/scenarios (before P2): no call."""
    files = recette.scenario_files(recette.SCENARIOS_DIR)
    rows = []
    for num in nums:
        if num not in files:
            rows.append(Row(num, {}, "absent"))
            continue
        lesson = json.loads(files[num].read_text(encoding="utf-8"))
        rows.append(Row(num, marks(lesson)))
    return rows


class _Seen:
    """The adaptation module's LLM, every request kept (to check the rules sent)."""

    def __init__(self, inner: Any, seen: list[Any]) -> None:
        self.inner = inner
        self.seen = seen

    async def complete(self, request: Any) -> Any:
        self.seen.append(request)
        return await self.inner.complete(request)

    def stream(self, request: Any) -> Any:
        self.seen.append(request)
        return self.inner.stream(request)

    def __getattr__(self, name: str) -> Any:
        return getattr(self.inner, name)


def rules_sent(requests: list[Any], steps: list[Any], mode: str = "") -> dict[str, bool]:
    """The P2 rules in what was sent: the system prompt, the first question asked as a
    prediction and the tempting error told with the question steps (when the lesson has some)."""
    system = "\n".join(str(getattr(r, "system", "") or "") for r in requests[:1])
    said = "\n".join(
        m.content
        for r in requests
        for m in getattr(r, "messages", [])
        if isinstance(getattr(m, "content", None), str)
    )
    out = {"prompt": all(rule in system for rule in RULE_SYSTEM)}
    if any(getattr(s, "question", None) is not None for s in steps):
        out["piège"] = RULE_TRAP in said
        if mode == "exercise":  # the method of the exercises: the method first, at every question
            out["méthode"] = RULE_METHOD in said
        else:
            out["1re question"] = RULE_FIRST in said
    return out


async def play(
    nums: tuple[int, ...],
    llm_for: Callable[[Any], Any],
    *,
    real: bool,
    budget_usd: float = BUDGET_USD,
    out: Path | None = None,
    say: Callable[[str], Any] = print,
) -> list[Row]:
    """Each statement played « au fil » (`fil_compare.play_lesson`, simulated student, mode
    « Je participe »); stops before a new lesson once `budget_usd` is spent."""
    from app.config import get_settings
    from app.generation.compare import lesson_request
    from app.generation.fil import FilGenerator, FilSession
    from app.generation.fil_compare import play_lesson
    from app.providers.registry import get_registry

    settings = get_settings()
    registry = get_registry(settings)
    spec = registry.get(settings.role_scenario)
    backup = registry.get(settings.role_escalade) if settings.role_escalade else None
    statements = {s.num: s for s in recette.read_statements()}
    rows: list[Row] = []
    spent = 0.0
    for num in nums:
        if num not in statements:
            rows.append(Row(num, {}, "absent"))
            continue
        if real and spent >= budget_usd:
            say(f"arrêt : budget atteint ({spent:.4f} $ / {budget_usd:.2f} $)")
            break
        seen: list[Any] = []
        generator = FilGenerator(
            spec,
            backup if backup is not None and backup.name != spec.name else None,
            llm_for=lambda s, seen=seen: _Seen(llm_for(s), seen),
            max_repairs=settings.max_reprises,
        )
        session = FilSession(lesson_request(statements[num]))
        session.id = f"p2-{num:02d}"
        figures = await play_lesson(generator, session)
        lesson = {
            "header": session.header.model_dump(mode="json", exclude_unset=True)
            if session.header
            else {},
            "steps": [s.model_dump(mode="json", exclude_unset=True) for s in session.steps],
        }
        cost = sum(r.cost_usd for r in generator.records)
        spent += cost
        row = Row(
            num,
            marks(lesson),
            figures.status,
            rules_sent(seen, session.steps, session.request.mode),
            cost if real else 0.0,
            figures.reason[:80],
        )
        rows.append(row)
        if out is not None and session.header is not None:
            out.mkdir(parents=True, exist_ok=True)  # noqa: ASYNC240 - a bench, one lesson at a time
            (out / f"{num:02d}.json").write_text(  # noqa: ASYNC240
                json.dumps(lesson, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n"
            )
        say(line(row))
    return rows


def report(before: list[Row], after: list[Row]) -> str:
    """RESULTATS.md: the lessons of before (recorded) and those of this run, side by side."""
    head = "| # | " + " | ".join(LABELS[m] for m in MARKS) + " |"
    sep = "|---" * (len(MARKS) + 1) + "|"

    def table(rows: list[Row]) -> list[str]:
        return [head, sep] + [
            f"| {r.num:02d} | "
            + " | ".join(_sign(r.marks.get(m), "oui", "non") for m in MARKS)
            + " |"
            for r in rows
        ]

    return "\n".join(
        [
            "# Banc de pédagogie (P2)",
            "",
            "_Écrit par `uv run python -m app.generation.banc_pedagogie --reel`. Repères trouvés "
            "par le code dans le texte des leçons : une estimation, lire les leçons pour juger._",
            "",
            "## Avant (leçons enregistrées de `docs/recette/scenarios`)",
            "",
            *table(before),
            "",
            summary(before, "Avant"),
            "",
            "## Après (ce passage)",
            "",
            *table(after),
            "",
            summary(after, "Après"),
            "",
        ]
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Banc de pédagogie (P2) sur les 16 énoncés")
    parser.add_argument("--reel", action="store_true", help="avec le vrai modèle (payant)")
    parser.add_argument(
        "--fichiers", action="store_true", help="les leçons enregistrées seulement (avant P2)"
    )
    parser.add_argument("--enonces", default="", help="numéros séparés par des virgules")
    parser.add_argument("--budget", type=float, default=BUDGET_USD, help="plafond en dollars")
    parser.add_argument("--sortie", type=Path, default=None, help="dossier des leçons écrites")
    args = parser.parse_args(argv)
    nums = tuple(int(n) for n in args.enonces.split(",") if n.strip()) or NUMS
    before = recorded(nums)
    for row in before:
        print("avant " + line(row))
    print(summary(before, "Avant (leçons enregistrées)"))
    if args.fichiers:
        return 0
    from app.providers.llm import get_llm

    if args.reel:
        print(
            f"\nCoût estimé : ≈ {ESTIMATE_USD:.2f} $ par leçon, {len(nums)} leçons ≈ "
            f"{ESTIMATE_USD * len(nums):.2f} $ (plafond {args.budget:.2f} $)"
        )

        def llm_for(spec: Any) -> Any:
            return get_llm(provider=spec.provider)
    else:

        def llm_for(spec: Any) -> Any:
            return get_llm(provider="simule")

    out = args.sortie or (OUT_DIR if args.reel else None)
    after = asyncio.run(play(nums, llm_for, real=args.reel, budget_usd=args.budget, out=out))
    print(summary(after, "Après (modèle réel)" if args.reel else "Après (simulé, pour la forme)"))
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        (out / "RESULTATS.md").write_text(report(before, after), encoding="utf-8", newline="\n")
        print(f"résultats : {out / 'RESULTATS.md'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
