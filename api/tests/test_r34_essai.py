"""R34 (essai du 13/12): « je sais pas » said once, labels never at the origin, live calls
first (the queue part is in test_queue.py)."""

import pytest

from app.generation import sais_pas
from app.generation.parole import REASSURED, Context, filtered
from app.scenario.resolve import resolve_layout
from app.scenario.validate import validate_scenario
from tests.test_cahier import lesson, note, text

# --- point 1: one reassurance only ----------------------------------------------------------


@pytest.mark.parametrize(
    ("said", "kept"),
    [
        (
            "Pas de souci, on y va doucement. Regarde la pente de la courbe.",
            "Regarde la pente de la courbe.",
        ),
        (
            "Pas de souci ! Pense à ce que vaut la vitesse au départ.",
            "Pense à ce que vaut la vitesse au départ.",
        ),
        ("D'accord, ce n'est pas grave : que vaut v au départ ?", "Que vaut v au départ ?"),
        ("T'inquiète, on cherche ensemble. Quelle est la durée ?", "Quelle est la durée ?"),
        ("Aucun souci.", ""),
        ("Regarde la pente de la courbe.", "Regarde la pente de la courbe."),
        (
            "Pas de vitesse constante ici : elle change.",
            "Pas de vitesse constante ici : elle change.",
        ),
    ],
)
def test_the_leading_reassurance_is_taken_out(said: str, kept: str) -> None:
    assert sais_pas.without_reassurance(said) == kept


def test_the_note_of_the_first_dont_know_asks_for_the_hint_at_once() -> None:
    assert "directement par l'indice" in sais_pas.NOTE_FIRST
    assert not sais_pas.EXPLAINED.lower().startswith("pas de souci")


def test_the_spoken_answer_to_dont_know_starts_on_the_hint() -> None:
    ctx = Context(heard="je sais pas", dont_know=True)
    assert filtered("Pas de souci, on y va doucement.", ctx, 0) == ("", REASSURED)
    said, why = filtered("Pas de souci, regarde la vitesse au départ.", ctx, 0)
    assert (said, why) == ("Regarde la vitesse au départ.", "")
    # a later sentence is never touched
    assert filtered("Pas de souci.", ctx, 1)[0] == "Pas de souci."


# --- point 8: a label whose anchor is not drawn is written in the column ---------------------


def test_a_label_near_a_note_is_written_in_the_column_never_at_the_origin() -> None:
    raw = lesson(
        [text("a"), note("n", ["v = d / t"])],
        [text("lab", "vitesse moyenne", at={"near": "n", "side": "right"})],
    )
    report = validate_scenario(raw)
    assert report.ok, report.to_dict()
    out = resolve_layout(report.scenario)
    lab = out["els"]["lab"]
    assert lab["block"] == "text" and "near" not in lab
    x, y, _, _ = lab["box"]
    a = out["els"]["a"]["box"]
    assert x == pytest.approx(a[0]) and y > a[1]  # under the text, in its column


# --- point 4: the motion shown as a curve ------------------------------------------------------


def test_the_examples_of_images_show_a_motion_by_its_curves() -> None:
    from app.generation.prompts import FIL_SHOW

    assert (
        "mouvement, la courbe v(t) (l'aire dessous = la distance) et la position x(t)" in FIL_SHOW
    )


# --- point 6: a held event loop is said in the log -------------------------------------------


async def test_a_held_event_loop_is_logged(caplog) -> None:
    import asyncio
    import logging
    import time

    from app.logs import watch_loop

    log = logging.getLogger("app.loop.test")
    caplog.set_level(logging.WARNING, logger="app.loop.test")
    task = asyncio.create_task(watch_loop(log, tick=0.05))
    await asyncio.sleep(0.1)
    time.sleep(1.2)  # noqa: ASYNC251 - synchronous work holding the loop, on purpose
    await asyncio.sleep(0.2)
    task.cancel()
    assert any("event loop held" in r.message for r in caplog.records)


def test_the_start_summary_tells_when_the_generation_began() -> None:
    from app.routes.generation import START_STAGES

    assert ("generation_s", "génération") in START_STAGES
