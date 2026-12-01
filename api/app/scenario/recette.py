"""Acceptance run of the scenario prompt (S07): validate every docs/recette/scenarios/NN-*.json,
count what each scenario uses, and write docs/recette/RAPPORT.md (one row per statement of
docs/recette/ENONCES.md, empty grading columns, error details).

`uv run python -m app.scenario.cli recette [--dir ...] [--captures ...] [--out ...]`.
Missing files are reported as "absent" (statements not written yet).
"""

import json
import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

from .models import ENGINE_TYPES
from .prompt import REPO, estimate_tokens
from .validate import validate_scenario

RECETTE_DIR = REPO / "docs" / "recette"
SCENARIOS_DIR = RECETTE_DIR / "scenarios"
STATEMENTS_FILE = RECETTE_DIR / "ENONCES.md"
REPORT_FILE = RECETTE_DIR / "RAPPORT.md"
CAPTURES_DIR = REPO / "web" / "e2e" / "captures" / "recette"
SHOTS = ("debut", "milieu", "fin")
FULL_SHOT = "plein"  # cahier (S08e): the whole notebook at the end, full height
FILE_RE = r"^(\d{2})-[a-z0-9-]+\.json$"  # NN-short-name.json


@dataclass
class Statement:
    num: int
    domain: str
    level: str
    mode: str
    text: str


@dataclass
class Row:
    num: int
    statement: Statement | None
    file: Path | None = None
    read_error: str = ""
    ok: bool = False
    fixes: list[str] = field(default_factory=list)
    errors: list[dict] = field(default_factory=list)
    tokens: int = 0
    steps: int = 0
    beats: int = 0
    questions: int = 0
    animated: list[str] = field(default_factory=list)
    symbols: list[str] = field(default_factory=list)
    engines: list[str] = field(default_factory=list)
    captures: list[str] = field(default_factory=list)
    cahier: bool = False  # layout "cahier": a 4th capture, the whole notebook (S08h)

    @property
    def shots(self) -> tuple[str, ...]:
        """The captures expected for this scenario."""
        return (*SHOTS, FULL_SHOT) if self.cahier else SHOTS

    @property
    def status(self) -> str:
        if self.file is None:
            return "absent"
        if self.read_error:
            return "illisible"
        return "valide" if self.ok else "invalide"


def read_statements(path: Path = STATEMENTS_FILE) -> list[Statement]:
    """The rows `| n | domain | level | mode | statement | ... |` of ENONCES.md."""
    out = []
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) >= 5 and cells[0].isdigit():
            out.append(Statement(int(cells[0]), cells[1], cells[2], cells[3], cells[4]))
    return out


def scenario_files(folder: Path) -> dict[int, Path]:
    out: dict[int, Path] = {}
    if folder.is_dir():
        for p in sorted(folder.iterdir()):
            m = re.match(FILE_RE, p.name)
            if m and int(m.group(1)) not in out:
                out[int(m.group(1))] = p
    return out


def with_fil(data: Any, folder: Path, num: int) -> Any:
    """S08m: a lesson played « au fil » (`comparer --fil`, `fil.json` next to it) is laid out
    like the player showed it: `fil.sans_solution` = its questions whose solution was not shown
    (no room for them, no holes). Older `fil.json` files do not record them: the simulated
    student answered the 1st question right (solution not shown) and asked for the others."""
    state_file = folder / "fil.json"
    if not isinstance(data, dict) or "fil" in data or not state_file.is_file():
        return data
    try:
        entry = json.loads(state_file.read_text(encoding="utf-8")).get(str(num))
    except (UnicodeDecodeError, json.JSONDecodeError, AttributeError):
        return data
    if not isinstance(entry, dict):
        return data
    hidden = entry.get("sans_solution")
    if hidden is None:
        steps = data.get("steps") if isinstance(data.get("steps"), list) else []
        questions = [s.get("id") for s in steps if isinstance(s, dict) and s.get("question")]
        hidden = questions[:1]
    return {**data, "fil": {"sans_solution": [str(h) for h in hidden]}}


def _walk(obj: Any):
    if isinstance(obj, dict):
        yield obj
        for v in obj.values():
            yield from _walk(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _walk(v)


def usage(raw: dict) -> dict[str, Any]:
    """What a scenario uses: steps, beats, questions, animated variables, symbols, engines."""
    steps = raw.get("steps") or []
    animated, symbols, engines = set(), set(), set()
    for d in _walk(steps):
        if d.get("do") in ("animate", "clock") and isinstance(d.get("var"), str):
            animated.add(d["var"])
        if d.get("type") == "use" and isinstance(d.get("symbol"), str):
            symbols.add(d["symbol"])
        if d.get("type") in ENGINE_TYPES:
            engines.add(d["type"])
        if isinstance(d.get("symbol"), str) and d.get("type") != "use" and "do" not in d:
            symbols.add(d["symbol"])  # a symbol in a tree node or a timeline event
    return {
        "steps": len(steps),
        "beats": sum(len(s.get("beats") or []) for s in steps if isinstance(s, dict)),
        "questions": sum(1 for s in steps if isinstance(s, dict) and s.get("question")),
        "animated": sorted(animated),
        "symbols": sorted(symbols),
        "engines": sorted(engines),
    }


def check_one(num: int, statement: Statement | None, path: Path | None, captures: Path) -> Row:
    row = Row(num, statement, path)
    shots = (*SHOTS, FULL_SHOT)
    row.captures = [s for s in shots if (captures / f"recette-{num:02d}-{s}.png").exists()]
    if path is None:
        return row
    text = path.read_text(encoding="utf-8")
    try:
        raw = json.loads(text)
        if not isinstance(raw, dict):
            raise ValueError("the file must hold a JSON object")
    except ValueError as err:
        row.read_error = str(err)
        return row
    header = raw.get("header")
    row.cahier = isinstance(header, dict) and header.get("layout") == "cahier"
    row.tokens = estimate_tokens(json.dumps(raw, ensure_ascii=False, separators=(",", ":")))
    for k, v in usage(raw).items():
        setattr(row, k, v)
    report = validate_scenario(raw, fix=True)
    row.ok = report.ok
    row.fixes = [str(f) for f in report.fixes]
    row.errors = [e.to_dict() for e in report.errors]
    return row


def run(folder: Path = SCENARIOS_DIR, captures: Path = CAPTURES_DIR) -> list[Row]:
    statements = {s.num: s for s in read_statements()}
    files = scenario_files(folder)
    nums = sorted(set(statements) | set(files)) or list(range(1, 17))
    return [check_one(n, statements.get(n), files.get(n), captures) for n in nums]


# --- Report -----------------------------------------------------------------------------


def _short(text: str, n: int = 48) -> str:
    text = text.replace("|", "/")
    return text if len(text) <= n else text[: n - 1].rstrip() + "…"


def _names(items: list[str]) -> str:
    return ", ".join(i.removeprefix("lib:") for i in items) or "—"


def _error_line(e: dict) -> str:
    where = ".".join(x for x in (e.get("step", ""), e.get("beat", "")) if x)
    ids = f" [{', '.join(e['ids'])}]" if e.get("ids") else ""
    tail = f" → {e['suggest']}" if e.get("suggest") else ""
    return f"- `{e['type']}` {where}{ids} : {e['msg']}{tail}"


def render_report(rows: list[Row], folder: Path, captures: Path, out: Path = REPORT_FILE) -> str:
    present = [r for r in rows if r.file is not None]
    valid = [r for r in present if r.ok]
    head = [
        "# Rapport de recette du prompt",
        "",
        f"_Généré le {date.today():%d/%m/%Y} par `uv run python -m app.scenario.cli recette` "
        f"(scénarios : `{_rel(folder)}`, captures : `{_rel(captures)}`)._",
        "",
        f"**{len(present)} scénario(s) sur {len(rows)}**, **{len(valid)} valide(s)** "
        f"(0 erreur après les corrections automatiques). Jetons estimés : 1 jeton ≈ 3,2 caractères "
        "du JSON compact. Seuil pour S08 : note moyenne ≥ 4/5, au moins 14/16 valides après "
        "2 reprises au plus, aucun faux calcul.",
        "",
        "Colonnes de notation (sur 5) à remplir par Claude : **Ex.** exactitude, **Ri.** richesse "
        "visuelle, **Li.** lisibilité, **Pé.** pédagogie, **Note** globale ; "
        "**Rep.** nombre de reprises.",
        "",
        "| N° | Énoncé | État | Corr. | Err. | Jetons | Étapes | Temps | Quest. | Var. animées "
        "| Symboles | Moteurs | Captures | Rep. | Ex. | Ri. | Li. | Pé. | Note |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|",
    ]
    lines = []
    for r in rows:
        title = _short(r.statement.text) if r.statement else "?"
        if r.file is None:
            lines.append(f"| {r.num} | {title} | absent | | | | | | | | | | | | | | | | |")
            continue
        shots = (
            " ".join(f"[{s}]({_capture_link(captures, r.num, s, out)})" for s in r.captures) or "—"
        )
        lines.append(
            f"| {r.num} | {title} | {r.status} | {len(r.fixes)} | {len(r.errors)} | {r.tokens} "
            f"| {r.steps} | {r.beats} | {r.questions} | {_names(r.animated)} | {_names(r.symbols)} "
            f"| {_names(r.engines)} | {shots} | | | | | | |"
        )
    detail = ["", "## Détail", ""]
    for r in present:
        detail.append(f"### {r.num:02d} — `{r.file.name}` : {r.status}")
        if r.read_error:
            detail.append(f"- fichier illisible : {r.read_error}")
        if r.errors:
            detail.append(f"**Erreurs ({len(r.errors)})**")
            detail.extend(_error_line(e) for e in r.errors)
        if r.fixes:
            detail.append(f"**Corrections automatiques ({len(r.fixes)})**")
            detail.extend(f"- {f}" for f in r.fixes)
        if not r.read_error and not r.errors and not r.fixes:
            detail.append("Aucune erreur, aucune correction.")
        missing = [s for s in r.shots if s not in r.captures]
        if missing:
            detail.append(f"Captures manquantes : {', '.join(missing)}.")
        detail.append("")
    return "\n".join(head + lines + detail).rstrip() + "\n"


def _rel(p: Path) -> str:
    try:
        return p.resolve().relative_to(REPO).as_posix()
    except ValueError:
        return p.as_posix()


def _capture_link(captures: Path, num: int, shot: str, out: Path) -> str:
    target = (captures / f"recette-{num:02d}-{shot}.png").resolve()
    try:
        return Path(os.path.relpath(target, out.resolve().parent)).as_posix()
    except ValueError:  # another drive on Windows
        return target.as_posix()


def summary(rows: list[Row]) -> str:
    out = []
    for r in rows:
        if r.file is None:
            continue
        out.append(
            f"{r.num:02d} {r.status}: {len(r.fixes)} fix(es), {len(r.errors)} error(s), "
            f"~{r.tokens} tokens, {r.steps} steps, {r.questions} question(s)"
        )
    present = sum(r.file is not None for r in rows)
    out.append(f"{present} scenario(s), {sum(r.ok for r in rows)} valid")
    return "\n".join(out)
