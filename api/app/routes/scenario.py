"""Scenario validation endpoints (no authentication yet)."""

import json
import logging
import re
import time
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from app.accounts import garde
from app.config import get_settings
from app.routes.prod import DEV_ONLY
from app.scenario.check import ScenarioInvalid, validate_header
from app.scenario.check import validate_scenario as check_scenario
from app.scenario.layout import on_pages
from app.scenario.library import catalogue
from app.scenario.metrics import DEFAULT_FONT, FONT_KEYS
from app.scenario.prepare import prepare_scenario
from app.scenario.recette import SCENARIOS_DIR, scenario_files, with_fil
from app.scenario.timeline import Played
from app.scenario.validate import Report, _schema_report, validate_scenario, validate_step

MAX_BYTES = 512 * 1024  # largest scenario accepted
EXAMPLES = Path(__file__).parents[1] / "scenario" / "exemples"
SHOWCASES = Path(__file__).parents[1] / "scenario" / "vitrine"

log = logging.getLogger(__name__)

router = APIRouter(prefix="/scenario", tags=["scenario"])


class _BadRequest(Exception):
    def __init__(self, status: int, detail: str):
        self.status, self.detail = status, detail


async def _json_body(request: Request) -> dict[str, Any]:
    length = request.headers.get("content-length")
    if length is not None and length.isdigit() and int(length) > MAX_BYTES:
        raise _BadRequest(413, f"scenario larger than {MAX_BYTES // 1024} KB")
    body = b""
    async for chunk in request.stream():
        body += chunk
        if len(body) > MAX_BYTES:
            raise _BadRequest(413, f"scenario larger than {MAX_BYTES // 1024} KB")
    try:
        data = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        raise _BadRequest(422, f"invalid JSON: {err}") from None
    if not isinstance(data, dict):
        raise _BadRequest(422, "the body must be a JSON object")
    return data


def _error(err: _BadRequest) -> JSONResponse:
    return JSONResponse({"detail": err.detail}, status_code=err.status)


@router.post("/valider", dependencies=DEV_ONLY)
async def validate(request: Request) -> JSONResponse:
    """Whole scenario: {"header": ..., "steps": [...]} -> full report."""
    try:
        raw = await _json_body(request)
    except _BadRequest as err:
        return _error(err)
    report = await run_in_threadpool(validate_scenario, raw)
    return JSONResponse(report.full())


def _step_report(raw: dict[str, Any]) -> Report:
    try:
        header = validate_header(raw.get("header"))
        previous = raw.get("previous") or []
        if not isinstance(previous, list):
            raise _BadRequest(422, "'previous' must be a list of steps")
        steps = []
        if previous:
            steps = check_scenario(
                {"header": raw.get("header"), "steps": previous}, complete=False
            ).steps
    except ScenarioInvalid as err:
        return _schema_report(err)
    return validate_step(raw.get("step"), header, steps)


@router.post("/valider-etape", dependencies=DEV_ONLY)
async def validate_one_step(request: Request) -> JSONResponse:
    """One step: {"header": ..., "previous": [accepted steps], "step": ...} -> full report."""
    try:
        raw = await _json_body(request)
        if "step" not in raw or "header" not in raw:
            raise _BadRequest(422, "the body needs 'header' and 'step' (and 'previous')")
        report = await run_in_threadpool(_step_report, raw)
    except _BadRequest as err:
        return _error(err)
    return JSONResponse(report.full())


def _played(raw: dict[str, Any]) -> Played | None:
    """S08k2: `"fil": {"sans_solution": [step ids]}` in the body: a lesson « au fil », laid
    out on what was played (solutions not shown take no place, "À toi" boxes give theirs)."""
    fil = raw.pop("fil", None) if isinstance(raw, dict) else None
    if not isinstance(fil, dict):
        return None
    pages = fil.get("pages")  # R18: mini-step -> the annex page it is written on
    if pages is not None and not isinstance(pages, dict):
        raise _BadRequest(422, "'fil.pages' maps a mini-step to the page it is written on")
    if pages:
        raw["__pages"] = dict(list(pages.items())[:200])
    anchors = fil.get("ancres")  # A2: answer zone -> the element of the notebook it explains
    if anchors is not None and not isinstance(anchors, dict):
        raise _BadRequest(422, "'fil.ancres' maps an answer zone to the element it explains")
    if anchors:
        raw["__anchors"] = dict(list(anchors.items())[:200])
    hidden = fil.get("sans_solution") or []
    if not isinstance(hidden, list):
        raise _BadRequest(422, "'fil.sans_solution' is a list of step ids")
    return Played(frozenset(str(s)[:40] for s in hidden[:200]))


def _prepare(
    raw: dict[str, Any], partial: bool = False, font: str = DEFAULT_FONT
) -> dict[str, Any]:
    if font not in FONT_KEYS:
        raise _BadRequest(422, f"'police' is one of {', '.join(FONT_KEYS)}")
    played = _played(raw)
    pages = raw.pop("__pages", None) if isinstance(raw, dict) else None
    anchors = raw.pop("__anchors", None) if isinstance(raw, dict) else None
    with on_pages(pages, anchors):  # R18: same zone; A2: level with what it explains
        return prepare_scenario(raw, partial, font, played)  # S13o: also run by the fil


@router.post("/preparer")
async def prepare(
    request: Request, partiel: bool = False, police: str = DEFAULT_FONT
) -> JSONResponse:
    """Whole scenario -> full report, plus the resolved layout for the player (S04).

    `?partiel=1` (S08h, live generation): the steps received so far, the planned steps that
    are not written yet are not an error (`validate_scenario(complete=False)`).
    `?police=` (S08n): the student's board font (Caveat by default); the blocks of a notebook
    are wrapped with it (widths of formulas and inside figures stay prudent)."""
    garde.check(request, "preparation")  # SEC2 (SEC1, point 16): per IP and per account
    try:
        raw = await _json_body(request)
    except _BadRequest as err:
        return _error(err)
    started = time.monotonic()
    try:
        return JSONResponse(await run_in_threadpool(_prepare, raw, partiel, police))
    except _BadRequest as err:
        return _error(err)
    finally:
        took = time.monotonic() - started
        if took > get_settings().preparer_lent_s:
            log.warning("prepare: slow call (%.1f s)", took)


@router.get("/exemples/{name}")
async def example(name: str) -> JSONResponse:
    """A reference scenario of app/scenario/exemples (dev page of the player)."""
    files = {p.stem: p for p in EXAMPLES.glob("*.json")}
    if name not in files:
        return JSONResponse({"detail": f"unknown example {name!r}"}, status_code=404)
    return JSONResponse(json.loads(files[name].read_text(encoding="utf-8")))


@router.get("/vitrine/{name}", dependencies=DEV_ONLY)
async def showcase(name: str) -> JSONResponse:
    """A showcase scenario of app/scenario/vitrine (dev page /dev/moteurs)."""
    files = {p.stem: p for p in SHOWCASES.glob("*.json")}
    if name not in files:
        return JSONResponse({"detail": f"unknown showcase {name!r}"}, status_code=404)
    return JSONResponse(json.loads(files[name].read_text(encoding="utf-8")))


def recette_dir() -> Path:
    configured = get_settings().recette_dir
    return Path(configured) if configured else SCENARIOS_DIR


@router.get("/recette/{num}", dependencies=DEV_ONLY)
async def acceptance(num: str) -> JSONResponse:
    """An acceptance scenario docs/recette/scenarios/NN-*.json (page /lecon/recette-NN)."""
    if not re.fullmatch(r"\d{2}", num):
        return JSONResponse({"detail": "the number has two digits (01 to 99)"}, status_code=404)
    path = scenario_files(recette_dir()).get(int(num))
    if path is None:
        return JSONResponse({"detail": f"no acceptance scenario {num}"}, status_code=404)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        return JSONResponse({"detail": f"{path.name}: invalid JSON: {err}"}, status_code=422)
    return JSONResponse(with_fil(data, path.parent, int(num)))  # S08m: lesson played au fil


@router.get("/symboles", dependencies=DEV_ONLY)
async def symbols() -> JSONResponse:
    """The built-in symbol library, drawn (dev page /dev/symboles)."""
    return JSONResponse({"symbols": await run_in_threadpool(catalogue)})


# --- M1: the lessons of the content bench, replayed on /dev/banc (never in production) -------


def _bench_closed() -> JSONResponse | None:
    from app.config import production

    if production(get_settings()):
        return JSONResponse({"detail": "not found"}, status_code=404)
    return None


def _bench_lessons(folder: Path) -> list[dict[str, Any]]:
    from app.generation import banc_contenu as bc

    try:
        state = json.loads((folder / bc.STATE_FILE).read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        state = {}
    if not isinstance(state, dict):
        state = {}
    out = []
    for path in sorted(folder.glob(f"*{bc.SCENARIO_SUFFIX}")):
        lesson_id = path.name[: -len(bc.SCENARIO_SUFFIX)]
        if not re.fullmatch(bc._ID, lesson_id):
            continue
        figures = state.get(lesson_id) if isinstance(state.get(lesson_id), dict) else {}
        out.append(
            {
                "id": lesson_id,
                "statut": figures.get("status", ""),
                "modele": figures.get("modele", ""),
                "visuel": figures.get("visuel") or {},
            }
        )
    return out


@router.get("/banc", dependencies=DEV_ONLY)
async def bench_folders() -> JSONResponse:
    """M1 (dev page /dev/banc): the folders of docs/recette/contenu/ holding whole lessons
    (`<id>.scenario.json`), newest first; read only. 404 in production."""
    from app.generation import banc_contenu as bc

    if (closed := _bench_closed()) is not None:
        return closed
    root = bc.OUT_ROOT
    folders = [p for p in root.iterdir() if p.is_dir()] if root.is_dir() else []
    folders.sort(key=lambda p: (p.stat().st_mtime, p.name), reverse=True)
    out = []
    for folder in folders:
        try:
            bc.folder(folder.name)  # the same names as `--dossier` only
        except ValueError:
            continue
        lessons = await run_in_threadpool(_bench_lessons, folder)
        if lessons:
            out.append({"nom": folder.name, "lecons": lessons})
    return JSONResponse({"dossiers": out})


@router.get("/banc/{dossier}/{lecon}", dependencies=DEV_ONLY)
async def bench_lesson(dossier: str, lecon: str) -> JSONResponse:
    """M1: one whole lesson of the bench (its scenario, played by the normal player without
    voice nor call). Controlled names only (a folder name, a lesson id). 404 in production."""
    from app.generation import banc_contenu as bc

    if (closed := _bench_closed()) is not None:
        return closed
    try:
        folder = bc.folder(dossier)
    except ValueError:
        return JSONResponse({"detail": "unknown folder"}, status_code=404)
    if not re.fullmatch(bc._ID, lecon):
        return JSONResponse({"detail": "unknown lesson"}, status_code=404)
    path = folder / f"{lecon}{bc.SCENARIO_SUFFIX}"
    if not path.is_file():
        return JSONResponse({"detail": f"no lesson {lecon!r} in {dossier!r}"}, status_code=404)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as err:
        return JSONResponse({"detail": f"{path.name}: invalid JSON: {err}"}, status_code=422)
    return JSONResponse(data)
