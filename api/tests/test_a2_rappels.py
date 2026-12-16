"""A2: the two reminders by e-mail (« Tes minutes sont revenues », « Reprends où tu t'étais
arrêté »), on by default, the one-click unsubscribe (signed link, RFC 8058), the switch of the
account page, the frequency (one in 3 days, 2 a week), sent once even after a restart. All
simulated: the fake e-mail provider keeps the messages; nothing leaves the machine."""

import json
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select

from app.accounts.models import (
    AuthSession,
    Board,
    CourseSpace,
    LessonState,
    ReminderSent,
    Student,
    now,
)
from app.config import get_settings
from app.db import get_engine
from app.emails import apercu, eleves, envoi, rappels
from app.emails.eleves import FORBIDDEN
from app.entree import espace
from app.generation import durable
from app.main import app
from app.providers import email as email_module
from app.providers.email import EmailMessage, FakeEmail, ResendEmail
from app.routes import comptes
from tests.test_b0b_temps import (
    _clear,
    csrf,
    edit_student,
    env,  # noqa: F401 (the fixture)
    google,
    me,
    run,
)


@pytest.fixture
def client(env):  # noqa: F811
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        yield c
        c.portal.call(get_engine().dispose)
    _clear()


def _box() -> list[EmailMessage]:
    inner = comptes.email_sender().inner
    assert isinstance(inner, FakeEmail)
    return inner.outbox


def reminders() -> list[EmailMessage]:
    return [m for m in _box() if m.idempotency_key.startswith("rappel-")]


def sweep(c: TestClient, moment: datetime) -> dict[str, int]:
    async def go(db):
        return await rappels.sweep(db, comptes.email_sender(), get_settings(), moment)

    return run(c, go)


def monday(after: datetime, hour_utc: int = 9) -> datetime:
    """The first Monday at least 8 days after `after` (the student away for a week), at
    `hour_utc` (10 h or 11 h in Paris at 9 h UTC)."""
    day = (after + timedelta(days=8)).date()
    day += timedelta(days=(7 - day.weekday()) % 7)
    return datetime(day.year, day.month, day.day, hour_utc, tzinfo=UTC)


def wednesday(after: datetime) -> datetime:
    return monday(after) + timedelta(days=2)


PLAN = [
    {"id": "s1", "title": "1. La situation", "kind": "explain", "dur": 30},
    {"id": "s2", "title": "2. Temps de chute", "kind": "question", "dur": 30},
    {"id": "s3", "title": "Conclusion", "kind": "explain", "dur": 30},
]


def content(steps: list[str], title: str = "Chute libre 45 m", **extra) -> str:
    session = {"header": {"title": title, "plan": PLAN}, "steps": [{"id": s} for s in steps]}
    session |= extra
    return json.dumps({"version": 1, "session": session, "written": [], "meta": {}})


def lesson(
    c: TestClient,
    lid: str,
    left_at: datetime,
    steps: tuple[str, ...] = ("s1", "s2"),
    board: str | None = "en_cours",
    query: str = "enonce=Chute+libre&mode=exercise",
    **extra,
) -> None:
    sid = me(c).id

    async def go(db):
        db.add(
            LessonState(
                id=lid,
                student_id=sid,
                owner=f"s:{sid}",
                content=content(list(steps), **extra),
                updated_at=left_at,
            )
        )
        if board is not None:
            db.add(
                Board(
                    student_id=sid,
                    id=lid,
                    title="Chute libre d'une bille",
                    mode="exercise",
                    subject="physique",
                    date=left_at.isoformat(),
                    state=board,
                    query=query,
                    updated_at=left_at - timedelta(minutes=20),
                )
            )

    run(c, go)


def away_since(c: TestClient, moment: datetime) -> None:
    """The student's last sign-in and visits were at `moment`."""
    edit_student(c, last_login_at=moment)

    async def go(db):
        for s in (await db.scalars(select(AuthSession))).all():
            s.last_seen_at = moment

    run(c, go)


def sent_rows(c: TestClient) -> int:
    async def go(db):
        return await db.scalar(select(func.count()).select_from(ReminderSent))

    return run(c, go)


# --- the signed token ----------------------------------------------------------------------------


def test_token_signed_per_account_and_forgeries_refused(env) -> None:  # noqa: F811
    _clear()
    settings = get_settings()
    t = rappels.token("abc123", settings)
    assert rappels.student_of(t, settings) == "abc123"
    assert rappels.token("abc124", settings) != t
    sid, sig = t.split(".")
    for bad in ("", "abc123", f"abc124.{sig}", f"{sid}.{'0' * 32}", f"{t}.x", "x" * 200):
        assert rappels.student_of(bad, settings) is None
    env.setenv("RAPPELS_CLE", "une-autre-cle")
    _clear()
    assert rappels.student_of(t, get_settings()) is None  # another key: refused
    env.setenv("EMAIL_PROVIDER", "resend")
    env.setenv("RAPPELS_CLE", "")
    _clear()
    assert rappels.signing_key(get_settings()) is None  # in production: a key is needed
    _clear()


# --- « Reprends où tu t'étais arrêté » -----------------------------------------------------------


def test_resume_sent_after_3_days_once_with_the_lesson_and_its_step(client) -> None:
    left = now() - timedelta(hours=1)
    lesson(client, "lecon1", left)
    when = wednesday(now())
    edit_student(client, last_login_at=left)
    left_at = when - timedelta(days=3, hours=2)
    run(client, lambda db: _move(db, "lecon1", left_at))
    assert sweep(client, when - timedelta(days=1)) == {"reprendre": 0, "minutes": 0}  # 2 days
    assert sweep(client, when)["reprendre"] == 1
    (mail,) = reminders()
    assert "Chute libre d'une bille" in mail.text and "étape 2 : « Temps de chute »" in mail.text
    assert "Reprendre :\nhttps://griboard.test/lecon/nouvelle?enonce=Chute+libre" in mail.text
    assert "&session=lecon1" in mail.text
    headers = dict(mail.headers)
    assert headers["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert headers["List-Unsubscribe"].startswith(
        "<https://griboard.test/api/rappels/desinscription?jeton="
    )
    assert "https://griboard.test/rappels?jeton=" in mail.html
    assert "Me désinscrire en un clic" in mail.html and "Me désinscrire" in mail.text
    # once per lesson: never again, even much later
    assert sweep(client, when + timedelta(hours=1))["reprendre"] == 0
    assert sweep(client, when + timedelta(days=1))["reprendre"] == 0
    assert len(reminders()) == 1


async def _move(db, lid: str, moment: datetime) -> None:
    (await db.get(LessonState, lid)).updated_at = moment
    board = await db.scalar(select(Board).where(Board.id == lid))
    if board is not None:
        board.updated_at = moment - timedelta(minutes=20)


@pytest.mark.parametrize(
    "case",
    ["finished", "reopened", "last_step", "not_begun", "refused", "exam_board", "too_old"],
)
def test_resume_never_for_a_lesson_not_left_in_the_middle(client, case) -> None:
    when = wednesday(now())
    left = when - timedelta(days=3, hours=2)
    args: dict = {}
    if case == "finished":
        args["board"] = "terminee"
    elif case == "last_step":
        args["steps"] = ("s1", "s2", "s3")
    elif case == "not_begun":
        args["steps"] = ()
    elif case == "refused":
        args["refused"] = True
    elif case == "exam_board":
        args["query"] = "examen=1"
    elif case == "too_old":
        left = when - timedelta(days=6)
    lesson(client, "lecon2", left, **args)
    if case == "reopened":

        async def touch(db):
            board = await db.scalar(select(Board).where(Board.id == "lecon2"))
            board.updated_at = when - timedelta(days=1)

        run(client, touch)
    assert sweep(client, when)["reprendre"] == 0
    assert reminders() == []


def test_resume_never_to_an_unsubscribed_student_nor_an_admin(client, env) -> None:  # noqa: F811
    when = wednesday(now())
    lesson(client, "lecon3", when - timedelta(days=3, hours=2))
    edit_student(client, reminders=False)
    assert sweep(client, when)["reprendre"] == 0
    edit_student(client, reminders=True)
    env.setenv("ADMIN_EMAILS", "Eleve@Exemple.fr")
    get_settings.cache_clear()
    assert sweep(client, when)["reprendre"] == 0
    env.delenv("ADMIN_EMAILS")
    get_settings.cache_clear()
    assert sweep(client, when)["reprendre"] == 1


def test_resume_a_notion_of_a_course_opens_its_board(client) -> None:
    when = wednesday(now())
    sid = me(client).id
    plan = espace.new_plan([("Mécanique", ["Chute libre", "Énergie"])])
    first = plan.notions()[0]
    first.etat, first.session = "e", "lecon4"

    async def go(db):
        db.add(
            CourseSpace(
                id="x1",
                student_id=sid,
                title="Physique",
                plan=plan.model_dump_json(),
                expires_at=when + timedelta(days=20),
            )
        )

    run(client, go)
    lesson(client, "lecon4", when - timedelta(days=3, hours=2), board=None)
    assert sweep(client, when)["reprendre"] == 1
    (mail,) = reminders()
    assert f"https://griboard.test/examen?id=x1&reprendre={first.id}" in mail.text
    assert "« Chute libre »" in mail.text


def test_resume_not_for_a_notion_already_seen(client) -> None:
    when = wednesday(now())
    sid = me(client).id
    plan = espace.new_plan([("Mécanique", ["Chute libre"])])
    plan.notions()[0].etat, plan.notions()[0].session = "v", "lecon5"

    async def go(db):
        db.add(
            CourseSpace(
                id="x2",
                student_id=sid,
                title="Physique",
                plan=plan.model_dump_json(),
                expires_at=when + timedelta(days=20),
            )
        )

    run(client, go)
    lesson(client, "lecon5", when - timedelta(days=3, hours=2), board=None)
    assert sweep(client, when)["reprendre"] == 0


# --- « Tes minutes sont revenues » ---------------------------------------------------------------


def test_minutes_back_on_monday_after_a_week_away_once_a_week(client) -> None:
    when = monday(now())
    away_since(client, when - timedelta(days=8))
    assert sweep(client, when - timedelta(days=1))["minutes"] == 0  # Sunday
    assert sweep(client, when.replace(hour=5))["minutes"] == 0  # Monday, 6 h in Paris
    assert sweep(client, when)["minutes"] == 1
    (mail,) = reminders()
    assert mail.subject == "Tes minutes de tableau sont revenues"
    week = get_settings().temps_semaine_min
    assert f"tes {round(week)} minutes de tableau de la semaine sont là" in mail.text
    assert dict(mail.headers)["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    assert sweep(client, when + timedelta(hours=5))["minutes"] == 0  # once this week
    assert len(reminders()) == 1


def test_minutes_back_never_after_a_recent_visit_a_running_offer_or_to_an_admin(
    client,
    env,  # noqa: F811
) -> None:
    when = monday(now())
    away_since(client, when - timedelta(days=5))  # came 5 days ago
    assert sweep(client, when)["minutes"] == 0
    away_since(client, when - timedelta(days=8))
    edit_student(
        client,
        plan="essentiel_mensuel",
        plan_started_at=when - timedelta(days=3),
        plan_ends_at=when + timedelta(days=27),
    )
    assert sweep(client, when)["minutes"] == 0
    edit_student(client, plan=None, plan_started_at=None, plan_ends_at=None, reminders=False)
    assert sweep(client, when)["minutes"] == 0
    edit_student(client, reminders=True)
    env.setenv("ADMIN_EMAILS", "eleve@exemple.fr")
    get_settings.cache_clear()
    assert sweep(client, when)["minutes"] == 0
    env.delenv("ADMIN_EMAILS")
    get_settings.cache_clear()
    assert sweep(client, when)["minutes"] == 1


def test_rappels_0_stops_everything(client, env) -> None:  # noqa: F811
    when = monday(now())
    away_since(client, when - timedelta(days=8))
    lesson(client, "lecon6", when - timedelta(days=3, hours=2))
    env.setenv("RAPPELS", "0")
    get_settings.cache_clear()
    assert sweep(client, when) == {"reprendre": 0, "minutes": 0}
    assert rappels.start(get_settings()) is None


# --- the frequency -------------------------------------------------------------------------------


def test_one_reminder_in_3_days_and_2_a_week_both_kinds_together(client) -> None:
    when = monday(now())
    away_since(client, when - timedelta(days=30))
    # Monday: a lesson left 3 days ago, and the minutes: only the lesson goes
    lesson(client, "a", when - timedelta(days=3, hours=1))
    assert sweep(client, when) == {"reprendre": 1, "minutes": 0}
    # Tuesday: another lesson due: not 3 days yet
    lesson(client, "b", when - timedelta(days=2), board=None, query="")
    run(client, lambda db: _board(db, "b", when - timedelta(days=2)))
    assert sweep(client, when + timedelta(days=1, minutes=1))["reprendre"] == 0
    # Thursday (3 days after the first): it goes
    assert sweep(client, when + timedelta(days=3))["reprendre"] == 1
    # Saturday: a third one would be the 3rd in 7 days... and too close anyway; next Sunday
    # (6 days after the first): 2 already in the week
    lesson(client, "c", when + timedelta(days=2, hours=12), board=None, query="")
    run(client, lambda db: _board(db, "c", when + timedelta(days=2, hours=12)))
    assert sweep(client, when + timedelta(days=6, hours=1))["reprendre"] == 0
    # once the first is 7 days old: it may go
    assert sweep(client, when + timedelta(days=7, hours=1))["reprendre"] == 1
    assert len(reminders()) == 3


async def _board(db, lid: str, left: datetime) -> None:
    sid = (await db.scalar(select(Student))).id
    db.add(
        Board(
            student_id=sid,
            id=lid,
            title=f"Leçon {lid}",
            mode="notion",
            subject="autre",
            date=left.isoformat(),
            state="en_cours",
            query=f"enonce={lid}",
            updated_at=left - timedelta(minutes=5),
        )
    )


# --- once, even after a restart ------------------------------------------------------------------


def test_never_sent_twice_after_a_restart_and_a_failed_send_retried(client, monkeypatch) -> None:
    when = wednesday(now())
    lesson(client, "lecon7", when - timedelta(days=3, hours=2))
    sender = comptes.email_sender()

    async def broken(message):
        raise RuntimeError("down")

    monkeypatch.setattr(sender.inner, "send", broken)
    assert sweep(client, when)["reprendre"] == 0
    assert sent_rows(client) == 0  # freed: the next run tries again
    monkeypatch.undo()
    assert sweep(client, when + timedelta(hours=1))["reprendre"] == 1
    # « the API restarts »: a new sender, the same database: nothing sent again
    comptes.email_sender.cache_clear()
    assert sweep(client, when + timedelta(hours=2))["reprendre"] == 0
    assert sent_rows(client) == 1


# --- the unsubscribe -----------------------------------------------------------------------------


def _token(c: TestClient) -> str:
    return rappels.token(me(c).id, get_settings())


def test_unsubscribe_in_one_click_then_cancel(client) -> None:
    assert client.get("/auth/moi").json()["eleve"]["rappels"] is True
    bad = client.post("/rappels/desinscription", params={"jeton": "faux.jeton"})
    assert bad.status_code == 400 and bad.json()["code"] == "jeton"
    assert me(client).reminders is True
    token = _token(client)
    assert client.get("/rappels/desinscription", params={"jeton": token}).status_code == 405
    assert me(client).reminders is True  # a GET (a mail scanner) never unsubscribes
    r = client.post("/rappels/desinscription", params={"jeton": token})
    assert r.status_code == 200 and r.json() == {"rappels": False}
    assert client.get("/auth/moi").json()["eleve"]["rappels"] is False
    r = client.post("/rappels/reinscription", params={"jeton": token})
    assert r.status_code == 200 and me(client).reminders is True
    assert client.post("/rappels/reinscription", params={"jeton": "x"}).status_code == 400


def test_rfc_8058_one_click_post_without_cookie(client) -> None:
    token = _token(client)
    client.cookies.clear()  # Gmail posts without any cookie, without CSRF
    r = client.post(
        f"/rappels/desinscription?jeton={token}",
        content="List-Unsubscribe=One-Click",
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    assert r.status_code == 200
    assert me(client).reminders is False


def test_account_switch(client) -> None:
    assert client.post("/compte/rappels", json={"actif": False}).status_code == 403
    r = client.post("/compte/rappels", json={"actif": False}, headers=csrf(client))
    assert r.status_code == 200 and me(client).reminders is False
    assert client.get("/compte/export").json()["compte"]["rappels_par_email"] is False
    r = client.post("/compte/rappels", json={"actif": True}, headers=csrf(client))
    assert r.status_code == 200 and me(client).reminders is True
    client.cookies.clear()
    assert client.post("/compte/rappels", json={"actif": False}).status_code in (401, 403)


def test_service_emails_still_go_to_an_unsubscribed_student(client) -> None:
    edit_student(client, reminders=False)
    r = client.post(
        "/auth/email", json={"email": "eleve@exemple.fr", "cgu": True}, headers=csrf(client)
    )
    assert r.status_code == 200, r.text
    client.portal.call(envoi.drain)
    assert any(m.idempotency_key.startswith("lien-") for m in _box())
    # and the low minutes warning (a service e-mail) reads nothing of the reminders
    from app.emails import avis

    student = me(client)
    assert avis.minutes_checked(student, 6.0, 2.0, now(), get_settings()) is True


def test_erased_with_the_account(client) -> None:
    when = wednesday(now())
    lesson(client, "lecon8", when - timedelta(days=3, hours=2))
    assert sweep(client, when)["reprendre"] == 1
    r = client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    assert r.status_code == 200, r.text
    assert sent_rows(client) == 0


# --- the e-mails, the provider, the lesson kept --------------------------------------------------


def test_reminders_html_valid_and_words(env) -> None:  # noqa: F811
    from tests.test_a1_admin_mails import _parsed  # the same HTML checks as A1

    pages = apercu.samples()
    for name in ("rappel-minutes-revenues", "rappel-reprendre"):
        message = pages[name]
        check = _parsed(message.html)
        assert any("rappels?jeton=" in x for x in check.links)
        lower = (message.html + message.text).lower()
        assert not any(w in lower for w in FORBIDDEN)
        assert "/mails/" in message.html and "rappels?jeton=" in message.text
        assert dict(message.headers)["List-Unsubscribe-Post"] == "List-Unsubscribe=One-Click"
    # a service e-mail has neither the unsubscribe link nor its headers
    welcome = pages["bienvenue"]
    assert welcome.headers == () and "désinscrire" not in welcome.html


def test_name_and_title_escaped() -> None:
    unsub = eleves.Unsubscribe("https://g.test/rappels?jeton=a.b", "https://g.test/api/x")
    m = eleves.resume_lesson(
        "a@b.fr",
        "<b>Inès</b>",
        "<script>x</script>",
        "",
        2,
        "https://g.test/l",
        "https://g.test",
        "s",
        "l",
        unsub,
    )
    assert "<script>" not in m.html and "&lt;b&gt;Inès" in m.html
    assert "Tu t'étais arrêté à l'étape 2." in m.text


def test_resend_sends_the_headers(monkeypatch) -> None:
    seen = {}

    async def post(client, name, url, body, headers):
        seen.update(body)
        return {"id": "x"}

    monkeypatch.setattr(email_module, "post_json", post)
    sender = ResendEmail("cle", "https://api.resend.test", "Gribou <g@g.fr>", 5)
    message = EmailMessage("a@b.fr", "S", "t", headers=(("List-Unsubscribe", "<https://x>"),))
    import asyncio

    asyncio.run(sender.send(message))
    assert seen["headers"] == {"List-Unsubscribe": "<https://x>"}
    seen.clear()
    asyncio.run(sender.send(EmailMessage("a@b.fr", "S", "t")))
    assert "headers" not in seen


def test_a_signed_in_lesson_kept_long_enough_to_be_resumed(env) -> None:  # noqa: F811
    _clear()
    assert durable.kept_for(None) == durable.LESSON_STATE_TTL
    assert durable.kept_for("s1") == timedelta(days=5)
    env.setenv("RAPPELS", "0")
    _clear()
    assert durable.kept_for("s1") == durable.LESSON_STATE_TTL
    _clear()


def test_purge_keeps_a_signed_in_lesson_unless_unsubscribed(client) -> None:
    lesson(client, "kept", now() - timedelta(days=2))
    lesson(client, "old", now() - timedelta(days=6), board=None)

    async def purge(db):
        return await durable.purge(db)

    assert run(client, purge) == 1  # « old » only
    edit_student(client, reminders=False)
    assert run(client, purge) == 1  # unsubscribed: back to 24 h


def test_migration_0024(tmp_path, monkeypatch) -> None:
    from alembic import command
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    path = tmp_path / "m.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    config = Config()
    config.set_main_option("script_location", "migrations")
    assert len(ScriptDirectory.from_config(config).get_heads()) == 1
    command.upgrade(config, "head")
    with sqlite3.connect(path) as db:
        columns = {r[1] for r in db.execute("PRAGMA table_info(students)")}
        assert "reminders" in columns
        tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        assert "reminders_sent" in tables
    command.downgrade(config, "0022")
    _clear()
