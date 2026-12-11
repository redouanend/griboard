"""R26: small follow-ups of R23 and F2. (1) On a board in four zones, a full-width figure of
step 1 is reduced to the free width on the left of the « Au programme » post-it, right under
the statement (no blank under it); old lessons unchanged. (3) The exact time lost by a start
refused is kept in the database (`start_delays`, migration 0021), erased with the account, and
shown by /admin instead of the estimate from `llm_calls`. Simulated model only: no real call."""

from datetime import timedelta

from sqlalchemy import select

from app.accounts.models import StartDelay, now
from app.db import drain, flush_ledgers
from app.generation.departs import MemoryStarts, StartRecord
from app.generation.journal import LlmCall
from app.scenario.layout import (
    BLOCK_GAP,
    FIGURE_FIT_MIN,
    FULL_COL,
    MARGE_COL,
    ZONE_GAP_X,
    CahierFlow,
)
from tests.test_b0b_temps import csrf, env, google, me, run  # noqa: F401 (the fixture)
from tests.test_b0h import client, paying  # noqa: F401 (the fixtures)
from tests.test_f2_depart import STATEMENT, TwoFaults, _events
from tests.test_judge import client as open_client  # noqa: F401 - fixture
from tests.test_r23_affichage import boxes

ROOM = MARGE_COL[0] - ZONE_GAP_X - FULL_COL[0]  # left of the post-it: 1208 px


# --- 1. the full-width figure beside the post-it ----------------------------------------------


def test_the_full_width_figure_goes_beside_the_post_it_right_under_the_statement() -> None:
    from app.scenario.resolve import resolve_layout
    from app.scenario.validate import validate_scenario
    from tests.test_r23_affichage import reservoir

    report = validate_scenario(reservoir(True))
    assert report.ok, report.errors
    lay = resolve_layout(report.scenario)
    scene = lay["els"]["scene"]
    x, y, w, h = scene["final"]
    b = boxes(True)
    statement, post_it = b["t_enonce"], b["g_prog"]
    # before R26: under the post-it (y 762, ≈ 250 px of blank under the statement)
    assert abs(y - (statement.bottom + BLOCK_GAP)) < 0.5
    assert x + w <= MARGE_COL[0] - ZONE_GAP_X + 0.5 < post_it.x  # never over the post-it
    assert y < post_it.bottom  # beside it
    assert FIGURE_FIT_MIN <= scene["scale"] < 1 and abs(w - ROOM) < 0.5
    assert abs(h - 560 * scene["scale"]) < 0.5


def test_old_lessons_keep_their_figure_under_the_post_it() -> None:
    b = boxes(False)
    assert round(b["scene"].y, 2) == 1014.28 and b["scene"].w == 1552.0


def test_no_reduction_below_the_minimum_nor_past_the_post_it() -> None:
    flow = CahierFlow()
    flow.side_y = flow.programme_y = 700.0  # the post-it ends at 700
    flow.text_y = flow.fig_y = 300.0
    box = flow.figure(1552, 400, "plein", None, "a")
    assert box.y == 300.0 and abs(box.w - ROOM) < 0.01 and flow.fit["a"] < 1
    # a figure already reduced (`fit`): the two reductions together, at least FIGURE_FIT_MIN
    flow = CahierFlow()
    flow.side_y = flow.programme_y = 700.0
    flow.text_y = flow.fig_y = 300.0
    box = flow.figure(1552, 400, "plein", None, "e", fit=0.8)
    assert box.y == 300.0 and abs(box.w - ROOM) < 0.01
    assert abs(flow.fit["e"] - ROOM / 1552) < 1e-6
    # it would go below FIGURE_FIT_MIN (2000 wide shown at 0.75, then 0.81): under the post-it
    flow = CahierFlow()
    flow.side_y = flow.programme_y = 700.0
    flow.text_y = flow.fig_y = 300.0
    box = flow.figure(2000, 400, "plein", None, "b", fit=0.75)
    assert box.y == 700.0 and flow.fit["b"] == 0.75
    # something written in `marge` under the post-it since: as before
    flow = CahierFlow()
    flow.programme_y, flow.side_y = 700.0, 760.0
    flow.text_y = flow.fig_y = 300.0
    assert flow.figure(1552, 400, "plein", None, "c").y == 760.0
    # no post-it (old lessons): as before
    flow = CahierFlow()
    flow.text_y = flow.fig_y = 300.0
    flow.side_y = 700.0
    assert flow.figure(1552, 400, "plein", None, "d").y == 700.0


# --- 3. the exact time lost by a start refused ------------------------------------------------


def _start(client, monkeypatch, spoil: str, starts=None):  # noqa: F811
    import app.routes.generation as gen

    llm = TwoFaults(spoil=spoil)
    monkeypatch.setattr(gen, "get_llm", lambda *a, **k: llm)
    if starts is not None:
        monkeypatch.setattr(gen, "starts_for", lambda settings: starts)
    with client.stream("POST", "/generation/fil", json={"statement": STATEMENT}) as res:
        assert res.status_code == 200, res.read()
        events = _events("".join(res.iter_text()))
    assert events[-1]["status"] == "valide", events[-1]
    cout = client.get(f"/generation/fil/{events[0]['id']}/cout").json()
    return events[0]["id"], cout["depart"]


def test_a_refused_start_gives_its_exact_time_lost(open_client, monkeypatch) -> None:  # noqa: F811
    kept = MemoryStarts()
    lesson, depart = _start(open_client, monkeypatch, "refused", kept)
    assert depart["refuse"] is True
    [record] = kept.records
    assert record.lesson == lesson and record.refused == depart["refus"] >= 1
    assert record.lost_s == depart["temps_perdu_s"] and record.ready_s == depart["pret_s"]
    # a start not refused: nothing kept
    kept = MemoryStarts()
    _, depart = _start(open_client, monkeypatch, "", kept)
    assert depart["refuse"] is False and kept.records == []


def test_kept_in_the_database_shown_by_admin_and_erased_with_the_account(
    client,  # noqa: F811
    monkeypatch,
) -> None:  # noqa: F811
    google(client)
    student = me(client).id
    lesson, depart = _start(client, monkeypatch, "refused")
    client.portal.call(drain)
    client.portal.call(flush_ledgers)

    async def rows(db):
        return list((await db.scalars(select(StartDelay))).all())

    [row] = run(client, rows)
    assert row.lesson == lesson and row.student_id == student
    assert row.lost_s == depart["temps_perdu_s"] and row.refused == depart["refus"]

    # /admin: the exact times (today, 7 days), no longer the duration of the calls
    async def more(db):
        db.add(
            StartDelay(
                lesson="old",
                refused=1,
                lost_s=12.5,
                ready_s=20.0,
                created_at=now() - timedelta(days=3),
            )
        )
        db.add(
            StartDelay(
                lesson="older",
                refused=1,
                lost_s=99.0,
                ready_s=99.0,
                created_at=now() - timedelta(days=20),
            )
        )
        # a long call after a refusal: counted by F2's estimate, not any more
        db.add(
            LlmCall(
                lesson=lesson,
                role="scenario",
                model="m",
                model_id="m",
                attempt="debut:nouvelle_tentative",
                step="",
                outcome="valide",
                total_s=500.0,
                created_at=now(),
            )
        )

    run(client, more)
    suivi = client.get("/admin/tableau").json()["suivi"]
    day, week = suivi["jour"], suivi["semaine"]
    assert day["departs_refuses"] == 1 and day["temps_perdu_mesures"] == 1
    assert day["temps_perdu_departs_s"] == round(depart["temps_perdu_s"], 1)
    assert week["temps_perdu_mesures"] == 2
    assert week["temps_perdu_departs_s"] == round(depart["temps_perdu_s"] + 12.5, 1)
    assert week["temps_perdu_par_refus_s"] == round((depart["temps_perdu_s"] + 12.5) / 2, 1)

    # erased with the account (the starts of no account stay: cost traces)
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    assert sorted(r.lesson for r in run(client, rows)) == ["old", "older"]


def test_an_erased_account_is_not_linked(client) -> None:  # noqa: F811
    from app.db import get_sessionmaker
    from app.generation.departs import DbStarts

    google(client)
    student = me(client).id
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    record = StartRecord(lesson="L", owner=f"s:{student}", refused=1, lost_s=3.0, ready_s=8.0)
    client.portal.call(DbStarts(get_sessionmaker()).add, record)

    async def get(db):
        return await db.get(StartDelay, "L")

    row = run(client, get)
    assert row.student_id is None and row.lost_s == 3.0


def test_migration_0021_creates_the_start_delays(tmp_path, monkeypatch) -> None:
    import sqlite3
    from pathlib import Path

    from alembic import command
    from alembic.config import Config

    from tests.test_b0b_temps import _clear

    path = tmp_path / "m.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    config = Config()
    config.set_main_option("script_location", "migrations")
    command.upgrade(config, "0021")
    with sqlite3.connect(path) as db:
        columns = {r[1] for r in db.execute("PRAGMA table_info(start_delays)")}
    assert {"lesson", "student_id", "refused", "lost_s", "ready_s", "created_at"} <= columns
    command.downgrade(config, "0020")
    with sqlite3.connect(path) as db:
        assert not list(db.execute("PRAGMA table_info(start_delays)"))
    _clear()
