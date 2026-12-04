"""S13o: the preparation of a scenario for the player (/scenario/preparer), in one place.

The live generation (generation/fil.py) runs the very same function on every step before it
is sent: a step sent to the browser can always be prepared (S13n: a step accepted by the
generation was refused by the preparation, the lesson stopped)."""

from typing import Any

from app.scenario.metrics import DEFAULT_FONT, student_font
from app.scenario.report import Problem
from app.scenario.resolve import font_metrics, resolve_layout
from app.scenario.timeline import Played, playing
from app.scenario.validate import validate_scenario


def prepare_scenario(
    raw: dict[str, Any],
    partial: bool = False,
    font: str = DEFAULT_FONT,
    played: Played | None = None,
) -> dict[str, Any]:
    """Whole scenario -> full report plus the resolved layout for the player."""
    with playing(played), student_font(font):
        report = validate_scenario(raw, complete=not partial)
        out = report.full()
        layout = resolve_layout(report.scenario) if report.scenario is not None else None
    out["layout"] = layout
    out["metrics"] = font_metrics()
    return out


def preparation_problems(header: dict[str, Any], steps: list[dict[str, Any]]) -> list[Problem]:
    """The problems /scenario/preparer would report on these steps as the browser sends them
    (already validated, engines expanded), the layout failing included."""
    try:
        with playing(None), student_font(DEFAULT_FONT):
            report = validate_scenario({"header": header, "steps": steps}, complete=False)
            if report.ok and report.scenario is not None:
                resolve_layout(report.scenario)
    except Exception as err:  # noqa: BLE001 - a crash of the layout is a refusal too
        sid = str(steps[-1].get("id", "")) if steps else ""
        return [Problem("schema", sid, "", (), f"the layout failed: {err}"[:300])]
    return [] if report.ok else list(report.errors)
