"""BETA1: the remarks written during a lesson (the « Remarque » button): the setting read by the
site, the route (an account, CSRF, 2000 characters, 60 per hour, the context kept, no e-mail),
/admin (the most recent first, the replay when shared), the recap of the day (one a day at most,
none without remarks, the text escaped), the export of the account and its erasure, the O1
export (each remark where it was written) and the migration. SQLite file per test; no e-mail
really sent (FakeEmail), no model called."""

# ruff: noqa: F811 (the fixtures imported from the other test files)
from __future__ import annotations

import dataclasses
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select

from app.accounts import remarques
from app.accounts.models import BetaRemark, Replay, Student
from app.config import get_settings
from app.generation import scripts
from app.routes import comptes
from tests.test_b0b_temps import _clear, csrf, run
from tests.test_b0e_legal import client, env, google, outbox  # noqa: F401 (fixtures)
from tests.test_o1_export import KEY, NAME, kept  # noqa: F401 (fixture)

CONTEXT = {
    "lecon": "L1",
    "tableau": "Chute libre",
    "etape": "s2",
    "temps": 1,
    "partie": "beat",
    "moment": 65.43,
    "tuteur": "Louise",
    "mode": "exercise · interactif",
    "navigateur": "Chrome 131",
    "ecran": "1440x900",
}


def remark(c, texte: str = "Le schéma déborde à droite.", **extra):
    return c.post("/remarques", json=CONTEXT | {"texte": texte} | extra, headers=csrf(c))


def admin(c) -> None:
    c.post("/auth/deconnexion", headers=csrf(c))
    google(c, email="admin@exemple.fr")


# --- the setting -------------------------------------------------------------------------------


def test_the_button_is_on_by_default_and_read_by_the_site(client) -> None:
    assert get_settings().beta_remarques is True and get_settings().remarques_par_heure == 60
    assert client.get("/beta").json() == {"remarques": True}


def test_beta_remarques_0_removes_the_button_and_closes_the_route(env, client) -> None:
    env.setenv("BETA_REMARQUES", "0")
    get_settings.cache_clear()
    assert client.get("/beta").json() == {"remarques": False}
    google(client)
    closed = remark(client)
    assert closed.status_code == 404 and closed.json()["code"] == "ferme"


# --- the route ---------------------------------------------------------------------------------


def test_a_remark_needs_an_account_csrf_and_a_text_of_2000_at_most(client) -> None:
    assert remark(client).status_code == 401
    google(client)
    assert client.post("/remarques", json={"texte": "x"}).status_code == 403
    assert remark(client, texte="   ").status_code == 422
    assert remark(client, texte="a" * 2001).status_code == 422
    assert remark(client, texte="a" * 2000).status_code == 200
    assert remark(client, moment=-1).status_code == 422  # a moment is never negative


def test_the_context_is_kept_and_no_mail_is_sent(client) -> None:
    google(client)
    before = len(outbox())
    for i in range(3):  # as many remarks as the student wants
        assert remark(client, texte=f"Remarque {i}").status_code == 200
    assert len(outbox()) == before  # no e-mail per remark

    rows = run(client, lambda db: db.scalars(select(BetaRemark))).all()
    assert len(rows) == 3
    r = rows[0]
    assert (r.lesson, r.board, r.step, r.beat, r.part) == ("L1", "Chute libre", "s2", 1, "beat")
    assert (r.at_s, r.tutor, r.mode) == (65.4, "Louise", "exercise · interactif")
    assert (r.browser, r.screen) == ("Chrome 131", "1440x900")
    assert r.student_id and r.digested_at is None


def test_sixty_per_hour_and_per_account(env, client) -> None:
    env.setenv("REMARQUES_PAR_HEURE", "3")
    get_settings.cache_clear()
    google(client)
    for _ in range(3):
        assert remark(client).status_code == 200
    too = remark(client)
    assert too.status_code == 429 and too.json()["code"] == "trop"

    async def an_hour_ago(db):  # the hour has passed: the student writes again
        for r in (await db.scalars(select(BetaRemark))).all():
            r.created_at = r.created_at - timedelta(hours=2)

    run(client, an_hour_ago)
    assert remark(client).status_code == 200


# --- /admin ------------------------------------------------------------------------------------


def test_admin_lists_the_most_recent_first_with_the_replay(client) -> None:
    google(client)
    remark(client, texte="Première")
    remark(client, texte="Seconde", lecon="L2", etape="s4")
    assert client.get("/admin/remarques").status_code == 403

    async def share(db):
        student = await db.scalar(select(Student).where(Student.email == "eleve@exemple.fr"))
        rows = (await db.scalars(select(BetaRemark).order_by(BetaRemark.text))).all()
        rows[0].created_at = rows[0].created_at - timedelta(minutes=5)  # « Première » older
        db.add(
            Replay(
                token="tok123",
                student_id=student.id,
                board_id="L1",
                title="t",
                content="{}",
                preview=b"",
            )
        )

    run(client, share)
    admin(client)
    listed = client.get("/admin/remarques").json()["remarques"]
    assert [x["texte"] for x in listed] == ["Seconde", "Première"]
    assert listed[0]["replay"] == "" and listed[1]["replay"] == "/replay/tok123"
    assert listed[1]["eleve"] == "eleve@exemple.fr" and listed[1]["etape"] == "s2"
    assert listed[1]["moment"] == 65.4 and listed[1]["temps"] == 1


# --- the recap of the day ----------------------------------------------------------------------


def digest(client, moment: datetime) -> int:
    async def go(db):
        return await remarques.digest(db, comptes.email_sender(), get_settings(), moment)

    return run(client, go)


def test_one_recap_a_day_and_none_without_remarks(client) -> None:
    day = datetime(2026, 12, 16, 9, 0, tzinfo=UTC)
    before = len(outbox())
    assert digest(client, day) == 0 and len(outbox()) == before  # nothing written: no e-mail
    google(client)
    remark(client, texte="Le <b>texte</b> déborde.")
    remark(client, texte="La voix coupe.")
    assert digest(client, day) == 2
    mail = outbox()[-1]
    assert len(outbox()) == before + 1 and mail.to == "admin@exemple.fr"
    assert "Remarques de la bêta : 2 le 16/12/2026" in mail.subject
    assert "La voix coupe." in mail.text and "étape s2" in mail.text and "1 min 05 s" in mail.text
    assert "<b>texte</b>" not in mail.html and "&lt;b&gt;texte&lt;/b&gt;" in mail.html
    # a new remark the same day: no second e-mail that day (even after a restart of the API)
    remark(client, texte="Encore une.")
    assert digest(client, day + timedelta(hours=10)) == 0 and len(outbox()) == before + 1
    # the next day: only the remark not yet sent
    assert digest(client, day + timedelta(days=1)) == 1
    assert "Encore une." in outbox()[-1].text and "La voix coupe." not in outbox()[-1].text
    assert digest(client, day + timedelta(days=2)) == 0 and len(outbox()) == before + 2


def test_the_daily_task_sends_the_recap(client) -> None:
    import inspect

    from app.accounts import inactifs

    assert "remarques.digest" in inspect.getsource(inactifs.start)


# --- the account -------------------------------------------------------------------------------


def test_the_account_export_has_them_and_erasing_erases_them(client) -> None:
    google(client)
    remark(client)
    exported = client.get("/compte/export").json()["remarques_beta"]
    assert exported[0]["texte"] == "Le schéma déborde à droite." and exported[0]["etape"] == "s2"
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    assert run(client, lambda db: db.scalars(select(BetaRemark))).all() == []


# --- the O1 export -----------------------------------------------------------------------------


def _remark(step: str, beat: int | None, text: str, part: str = "beat", at: float = 12.0):
    return {
        "step": step,
        "beat": beat,
        "part": part,
        "at_s": at,
        "text": text,
        "browser": "Firefox 133",
        "screen": "390x844",
        "le": "",
    }


def test_the_o1_export_puts_each_remark_where_it_was_written(kept) -> None:  # noqa: F811
    s2 = next(s for s in kept.session["steps"] if s["id"] == "s2")
    with_remarks = dataclasses.replace(
        kept,
        remarks=[
            _remark("s2", 0, "Le premier temps va trop vite.", at=40.0),
            _remark("s2", None, "La question est floue.", part="ask", at=55.0),
            _remark("s1", 0, f"moi c'est {NAME}, ma clé {KEY}", at=3.0),
            _remark("zz", 2, "Une étape disparue.", at=300.0),
        ],
    )
    text = scripts.script_markdown(with_remarks)
    assert "- **Remarques de l'élève** : 4" in text
    parts = {p.split("`")[1]: p for p in text.split("\n## Étape ")[1:]}
    first_beat = s2["beats"][0]["say"][:30]
    after = parts["s2"].split(first_beat, 1)[1]
    line = (
        "📝 Remarque de l'élève (à 40 s, Firefox 133, 390x844) : « Le premier temps va trop vite. »"
    )
    assert line in after
    # right under the first beat, before the second one
    if len(s2["beats"]) > 1:
        assert after.index(line) < after.index("2. **Dit**")
    assert (
        "📝 Remarque de l'élève (à 55 s" in parts["s2"] and "La question est floue." in parts["s2"]
    )
    assert parts["s2"].index("La question est floue.") > parts["s2"].index("**Question posée**")
    # the text is a datum, anonymised like the rest
    assert "ma clé [clé]" in parts["s1"] and NAME not in text and KEY not in text
    hors = text.split("## Hors étape", 1)[1]
    assert "Une étape disparue." in hors and "(étape `zz`)" in hors
    assert scripts.script_markdown(with_remarks) == text  # stable


def test_the_o1_command_reads_the_remarks_of_the_database(tmp_path, monkeypatch, kept) -> None:  # noqa: F811
    import asyncio

    from app.accounts.models import LessonState
    from app.db import Base, get_engine, get_sessionmaker
    from app.scenario.cli import main

    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'b1.db'}")
    _clear()

    async def fill() -> None:
        async with get_engine().begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        async with get_sessionmaker()() as db:
            content = json.dumps(kept.data, ensure_ascii=False)
            db.add(LessonState(id="t1chute", owner="", content=content))
            db.add(
                BetaRemark(id="r1", text="Trop rapide ici.", lesson="t1chute", step="s1", beat=0)
            )
            db.add(BetaRemark(id="r2", text="Pas cette leçon.", lesson="autre", step="s1", beat=0))
            await db.commit()
        await get_engine().dispose()

    try:
        asyncio.run(fill())
        _clear()
        out = tmp_path / "scripts"
        assert main(["exporter", "--lecon", "t1chute", "--dossier", str(out)]) == 0
        text = next(out.iterdir()).read_text(encoding="utf-8")
        assert "📝 Remarque de l'élève : « Trop rapide ici. »" in text
        assert "Pas ici." not in text
    finally:
        _clear()


# --- the migration -----------------------------------------------------------------------------


def test_migration_0022_creates_the_beta_remarks(tmp_path, monkeypatch) -> None:
    import sqlite3

    from alembic import command
    from alembic.config import Config

    path = tmp_path / "m.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    try:
        config = Config()
        config.set_main_option("script_location", "migrations")
        command.upgrade(config, "0022")
        with sqlite3.connect(path) as db:
            columns = {r[1] for r in db.execute("PRAGMA table_info(beta_remarks)")}
        assert {"text", "lesson", "step", "beat", "at_s", "browser", "digested_at"} <= columns
        command.downgrade(config, "0021")
        with sqlite3.connect(path) as db:
            assert not list(db.execute("PRAGMA table_info(beta_remarks)"))
    finally:
        _clear()
