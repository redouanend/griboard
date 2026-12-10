"""B0b: minutes counted by the server (speed, pause, hidden tab, bounds), balances (free week,
offered minutes, subscriptions), a lesson that goes beyond, the social bonus (off), the limits,
the daily cap and /admin. SQLite file per test; no paid call, nor Google, nor Resend."""

from datetime import UTC, datetime, timedelta
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.accounts import garde, temps
from app.accounts.models import Device, LessonUsage, Student, now
from app.config import Settings, get_settings
from app.db import get_engine, get_sessionmaker
from app.generation.journal import LlmCall
from app.grille import grille
from app.main import app
from app.routes import comptes

MIN = 60_000


def _clear() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()
    comptes.email_sender.cache_clear()
    comptes.google_oauth.cache_clear()


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'temps.db'}")
    monkeypatch.setenv("DB_CREATE_ALL", "true")
    monkeypatch.setenv("EMAIL_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_OAUTH_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "eleve@exemple.fr")
    monkeypatch.setenv("PUBLIC_URL", "https://griboard.test")
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("TTS_PROVIDER", "fake")
    monkeypatch.setenv("STT_PROVIDER", "fake")
    # B0e: no minutes without an account by default; these tests keep B0b's 10 to test them
    monkeypatch.setenv("TEMPS_SANS_COMPTE_MIN", "10")
    return monkeypatch


@pytest.fixture
def client(env):
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        c.portal.call(get_engine().dispose)
    _clear()


def run(c: TestClient, fn):
    async def go():
        async with get_sessionmaker()() as db:
            out = await fn(db)
            await db.commit()
            return out

    return c.portal.call(go)


def csrf(c: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": c.cookies.get("gb_csrf") or ""}


def google(c: TestClient, age: int = 17) -> None:
    start = c.get("/auth/google", params={"age": str(age), "cgu": "1"}, follow_redirects=False)
    query = {k: v[0] for k, v in parse_qs(urlsplit(start.headers["location"]).query).items()}
    back = c.get("/auth/google/callback", params=query, follow_redirects=False)
    assert back.headers["location"].endswith("compte=ok")


def me(c: TestClient) -> Student:
    async def get(db):
        return await db.scalar(select(Student).where(Student.email == "eleve@exemple.fr"))

    return run(c, get)


def edit_student(c: TestClient, **values) -> None:
    async def go(db):
        student = await db.scalar(select(Student).where(Student.email == "eleve@exemple.fr"))
        for k, v in values.items():
            setattr(student, k, v)

    run(c, go)


def age_lesson(c: TestClient, lesson: str, seconds: float) -> None:
    """The last report of `lesson` was `seconds` ago (the real time elapsed since)."""

    async def go(db):
        row = await db.get(LessonUsage, lesson)
        row.last_event_at = now() - timedelta(seconds=seconds)

    run(c, go)


def send(c: TestClient, lesson: str, *pieces: tuple[int, float, str]):
    body = {"morceaux": [{"ms": ms, "vitesse": v, "etat": e} for ms, v, e in pieces]}
    return c.post(f"/temps/lecon/{lesson}", json=body, headers=csrf(c))


# --- the count (pure) --------------------------------------------------------------------------


def test_speed_brings_minutes_back_to_1x() -> None:
    double, _ = temps.counted_ms([{"ms": MIN, "vitesse": 2, "etat": "actif"}], MIN, 0)
    slow, _ = temps.counted_ms([{"ms": MIN, "vitesse": 0.75, "etat": "actif"}], MIN, 0)
    assert double == 2 * MIN and slow == 0.75 * MIN
    # a speed the player does not offer is held between 0.5x and 2x
    fast, _ = temps.counted_ms([{"ms": MIN, "vitesse": 10, "etat": "actif"}], MIN, 0)
    nan, _ = temps.counted_ms([{"ms": MIN, "vitesse": "nan", "etat": "actif"}], MIN, 0)
    assert fast == 2 * MIN and nan == MIN


def test_pause_is_not_counted() -> None:
    pieces = [
        {"ms": 30_000, "vitesse": 1, "etat": "actif"},
        {"ms": 5 * MIN, "vitesse": 1, "etat": "pause"},
        {"ms": 30_000, "vitesse": 1, "etat": "actif"},
    ]
    total, _ = temps.counted_ms(pieces, 6 * MIN, 0)
    assert total == MIN


def test_hidden_tab_counts_its_first_two_minutes_in_a_row() -> None:
    total, streak = temps.counted_ms([{"ms": 90_000, "vitesse": 1, "etat": "cache"}], 90_000, 0)
    assert total == 90_000 and streak == 90_000
    # the next report: still hidden, only 30 s more count
    total, streak = temps.counted_ms(
        [{"ms": 90_000, "vitesse": 1, "etat": "cache"}], 90_000, streak
    )
    assert total == 30_000
    # back on the tab: the streak ends
    total, streak = temps.counted_ms(
        [{"ms": 10_000, "vitesse": 1, "etat": "actif"}], 10_000, streak
    )
    assert total == 10_000 and streak == 0


def test_never_more_than_the_real_time_elapsed() -> None:
    # 10 minutes claimed after 1 minute: 1 minute (+ the network's slack) at most, at 2x
    total, _ = temps.counted_ms([{"ms": 10 * MIN, "vitesse": 2, "etat": "actif"}], MIN, 0)
    assert total == 2 * (MIN + temps.SLACK_MS)
    total, _ = temps.counted_ms([{"ms": -5, "etat": "actif"}, "x", {"ms": "y"}], MIN, 0)
    assert total == 0


def test_paris_week_and_day() -> None:
    # Sunday 23:30 UTC in winter = Monday 0:30 in Paris: the new week
    assert temps.week_key(datetime(2026, 12, 13, 23, 30, tzinfo=UTC)) == "2026-12-14"
    assert temps.week_key(datetime(2026, 12, 13, 22, 30, tzinfo=UTC)) == "2026-12-07"
    # summer time (CEST, +2): Sunday 22:30 UTC = Monday 0:30
    assert temps.week_key(datetime(2026, 7, 12, 22, 30, tzinfo=UTC)) == "2026-07-13"
    assert temps.paris_offset(datetime(2026, 3, 29, 0, 59, tzinfo=UTC)) == timedelta(hours=1)
    assert temps.paris_offset(datetime(2026, 3, 29, 1, 0, tzinfo=UTC)) == timedelta(hours=2)
    assert temps.paris_offset(datetime(2026, 10, 25, 1, 0, tzinfo=UTC)) == timedelta(hours=1)
    assert temps.paris_midnight(datetime(2026, 12, 9, 12, tzinfo=UTC)) == datetime(
        2026, 12, 8, 23, tzinfo=UTC
    )


# --- balances (pure) ---------------------------------------------------------------------------


def _student(**values) -> Student:
    base = {
        "offered_min": 0.0,
        "week_key": "",
        "week_used": 0.0,
        "period_key": "",
        "period_used": 0.0,
    }
    return Student(id="s", email="e@x.fr", declared_age=16, **(base | values))


def test_free_week_after_the_offered_minutes() -> None:
    settings = Settings()
    monday = datetime(2026, 12, 7, 10, tzinfo=UTC)
    s = _student(offered_min=30.0)
    assert temps.balance(s, settings, monday).out(8) == {
        "offre": "gratuit",
        "abonne": False,
        "minutes": 30.0,
        "lecons": 4,
        "periode": "offertes",
    }
    temps.debit(s, 35.0, monday)  # a lesson goes beyond the offered minutes
    assert s.offered_min == 0 and s.week_used == 5.0
    week = settings.temps_semaine_min
    assert temps.balance(s, settings, monday).minutes == week - 5.0
    temps.debit(s, week, monday + timedelta(days=2))
    left = temps.balance(s, settings, monday + timedelta(days=2))
    assert left.minutes == 0 and left.period == "semaine"
    # next Monday 0 h (Paris): the minutes of the week again
    next_week = datetime(2026, 12, 13, 23, 0, 1, tzinfo=UTC)
    assert temps.balance(s, settings, next_week).minutes == week


def test_subscriptions() -> None:
    settings = Settings()
    grid = grille()
    start = datetime(2026, 1, 31, 9, tzinfo=UTC)
    s = _student(plan="plus_mensuel", plan_started_at=start)
    feb = datetime(2026, 2, 20, tzinfo=UTC)
    assert temps.period_start(s, feb) == start
    temps.debit(s, 100.0, feb)
    assert temps.balance(s, settings, feb).minutes == grid["plus_mensuel"].minutes - 100.0
    # the next month (28 February: the 31st held to the month's end): all again (B0h grid)
    march = datetime(2026, 3, 1, tzinfo=UTC)
    assert temps.period_start(s, march) == datetime(2026, 2, 28, 9, tzinfo=UTC)
    assert temps.balance(s, settings, march).out(8)["minutes"] == grid["plus_mensuel"].minutes
    student = _student(plan="essentiel_annuel", plan_started_at=start)
    assert temps.balance(student, settings, feb).minutes == grid["essentiel_annuel"].minutes
    # the pass: its minutes over 7 days, then the free rules
    p = _student(plan="pass", plan_started_at=start)
    assert temps.balance(p, settings, start + timedelta(days=6)).period == "pass"
    after = temps.balance(p, settings, start + timedelta(days=7))
    assert after.offer == "gratuit" and after.minutes == settings.temps_semaine_min
    # ended (B0c writes plan_ends_at)
    ended = _student(plan="plus_annuel", plan_started_at=start, plan_ends_at=feb)
    assert not temps.balance(ended, settings, march).subscriber


# --- through the API ---------------------------------------------------------------------------


def test_anonymous_minutes_are_counted_and_bounded(client) -> None:
    body = client.get("/temps").json()
    assert body["offre"] == "sans_compte" and body["minutes"] == 10.0
    # first report of a lesson the server did not see start: 30 s at most (+ slack)
    r = send(client, "L1", (5 * MIN, 1, "actif"))
    assert r.status_code == 200, r.text
    assert r.json()["compte"] == pytest.approx(35 / 60, abs=1e-3)
    # 1 real minute later, at 2x: 2 minutes
    age_lesson(client, "L1", 60)
    r = send(client, "L1", (MIN, 2, "actif"))
    assert r.json()["compte"] == pytest.approx(2.0, abs=0.01)
    assert client.get("/temps").json()["minutes"] == pytest.approx(10 - 2 - 35 / 60, abs=0.1)
    # a report without the CSRF token is refused
    assert client.post("/temps/lecon/L1", json={"morceaux": []}).status_code == 403


def test_a_lesson_belongs_to_its_browser(client) -> None:
    send(client, "L2", (1000, 1, "actif"))
    client.cookies.delete("gb_appareil")
    client.get("/auth/moi")  # another browser
    assert send(client, "L2", (1000, 1, "actif")).status_code == 404


def test_new_account_gets_the_offered_minutes_minus_those_without_account(client) -> None:
    send(client, "L3", (MIN, 1, "actif"))
    age_lesson(client, "L3", 4 * 60)
    send(client, "L3", (4 * MIN, 1, "actif"))  # 35 s (first report) + 4 min without an account
    google(client)
    body = client.get("/temps").json()
    assert body["periode"] == "offertes" and body["minutes"] == pytest.approx(
        30 - 4 - 35 / 60, abs=0.05
    )
    assert body["lecons"] == 3 and body["bonus"] is None
    # the same lesson goes on once signed in: the account pays
    age_lesson(client, "L3", 60)
    send(client, "L3", (MIN, 1, "actif"))
    assert client.get("/temps").json()["minutes"] == pytest.approx(29 - 4 - 35 / 60, abs=0.05)
    assert me(client).offered_min == pytest.approx(29 - 4 - 35 / 60, abs=0.05)


def test_start_refused_without_minutes_but_a_started_lesson_goes_on(client) -> None:
    google(client)
    send(client, "L4", (1000, 1, "actif"))
    edit_student(client, offered_min=0.0, week_key=temps.week_key(now()), week_used=19.5)
    # the lesson started goes beyond: counted, never refused
    age_lesson(client, "L4", 120)
    r = send(client, "L4", (2 * MIN, 1, "actif"))
    assert r.status_code == 200 and r.json()["minutes"] == 0
    assert me(client).week_used == pytest.approx(21.5, abs=0.1)
    # a new lesson: refused, said plainly
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 402
    assert r.json()["code"] == "solde" and "Major" in r.json()["detail"]
    # a subscriber starts again
    edit_student(client, plan="plus_mensuel", plan_started_at=now() - timedelta(days=3))
    assert client.get("/temps").json()["abonne"] is True


def test_without_account_past_its_minutes_the_account_is_asked(client) -> None:
    async def used(db):
        for device in (await db.scalars(select(Device))).all():
            device.anon_min = 10.0

    run(client, used)
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 401 and r.json()["code"] == "compte"


def test_social_bonus_is_off_by_default(client) -> None:
    google(client)
    edit_student(client, offered_min=0.0)
    assert client.get("/temps").json()["bonus"] is None
    assert client.post("/temps/bonus", headers=csrf(client)).status_code == 404


def test_social_bonus_once_when_on(env) -> None:
    env.setenv("BONUS_RESEAUX", "true")
    env.setenv("BONUS_INSTAGRAM_URL", "https://www.instagram.com/griboard")
    env.setenv("BONUS_TIKTOK_URL", "https://www.tiktok.com/@griboard")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        assert c.get("/temps").json()["bonus"] is None  # offered minutes left: not yet
        edit_student(c, offered_min=0.0)
        offered = c.get("/temps").json()["bonus"]
        bonus = get_settings().bonus_reseaux_min
        assert offered["minutes"] == bonus and offered["tiktok"].startswith("https://")
        r = c.post("/temps/bonus", headers=csrf(c))
        assert r.json()["accorde"] is True and r.json()["minutes"] == bonus
        assert c.post("/temps/bonus", headers=csrf(c)).json()["accorde"] is False
        c.portal.call(get_engine().dispose)
    _clear()


# --- guards ------------------------------------------------------------------------------------


def test_sliding_window() -> None:
    clock = [0.0]
    w = garde.Windows(clock=lambda: clock[0])
    assert all(w.allow("k", 3) for _ in range(3))
    assert not w.allow("k", 3)
    assert w.allow("other", 3)
    clock[0] = 3601
    assert w.allow("k", 3)
    assert w.allow("k", 0)  # 0: no limit


def test_limit_per_ip_on_magic_links(client) -> None:
    for i in range(10):
        r = client.post(
            "/auth/email", json={"email": f"e{i}@exemple.fr", "age": 16}, headers=csrf(client)
        )
        assert r.status_code == 200, r.text
    r = client.post(
        "/auth/email", json={"email": "e99@exemple.fr", "age": 16}, headers=csrf(client)
    )
    assert r.status_code == 429


def test_limits_on_interventions_voice_and_reads(env) -> None:
    env.setenv("LIMITE_INTERVENTIONS_IP", "2")
    env.setenv("LIMITE_VOIX_COMPTE", "1")
    env.setenv("LIMITE_LECTURES_IP", "1")
    env.setenv("LIMITE_DEMARRAGES_IP", "1")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        hand = {"text": "Pourquoi ?"}
        assert c.post("/generation/fil/inconnue/main", json=hand).status_code == 404
        assert c.post("/generation/fil/inconnue/main", json=hand).status_code == 404
        assert c.post("/generation/fil/inconnue/main", json=hand).status_code == 429
        assert c.get("/generation/fil/inconnue/gribou/s1").status_code == 404
        assert c.get("/generation/fil/inconnue/gribou/s1").status_code == 429
        google(c)  # B0g (I7): the readings need an account
        assert c.post("/entree/lien", json={"url": "x"}).status_code != 429
        assert c.post("/entree/lien", json={"url": "x"}).status_code == 429
        assert c.post("/generation/fil", json={"statement": ""}).status_code == 422
        r = c.post("/generation/fil", json={"statement": "2 + 2"})
        assert r.status_code == 429 and "Doucement" in r.json()["detail"]
        c.portal.call(get_engine().dispose)
    _clear()


def test_ip_behind_the_proxy(env) -> None:
    class Req:
        headers = {"x-forwarded-for": "1.2.3.4, 5.6.7.8"}
        client = type("C", (), {"host": "10.0.0.1"})()

    assert garde.client_ip(Req(), Settings()) == "10.0.0.1"
    assert garde.client_ip(Req(), Settings(ip_depuis_proxy=True)) == "5.6.7.8"


def _spend(c: TestClient, dollars: float, lesson: str = "x") -> None:
    async def go(db):
        db.add(
            LlmCall(
                lesson=lesson,
                role="scenario",
                model="m",
                model_id="m",
                attempt="premier_jet",
                cost_usd=dollars,
                outcome="valide",
                created_at=now(),
            )
        )

    run(c, go)
    garde.reset_spent()


def test_daily_cap_rests_everyone_subscribers_too(client) -> None:
    google(client)
    _spend(client, 25.0)  # PLAFOND_JOUR_USD=20 by default
    r = client.post("/generation/fil", json={"statement": "Calcule 2 + 2."})
    assert r.status_code == 503 and r.json() == {
        "detail": "Gribou se repose, reviens demain.",
        "code": "repos",
    }
    assert client.get("/temps").json()["repos"] is True
    # yesterday's spending does not count
    assert run(client, lambda db: garde.spent_today(db, now() + timedelta(days=1))) == 0
    # B0f (review B0, C2): a subscriber rests too (the cap bounds the spending of the day)
    edit_student(client, plan="plus_annuel", plan_started_at=now() - timedelta(days=1))
    student = me(client)

    async def gate(db):
        await garde.may_start(db, student, Device(id="d", anon_min=0.0), get_settings())

    with pytest.raises(garde.Refused) as refused:
        run(client, gate)
    assert refused.value.code == "repos"
    assert client.get("/temps").json()["repos"] is True


# --- /admin ------------------------------------------------------------------------------------


def test_admin_is_refused_to_others(client) -> None:
    assert client.get("/admin/resume").status_code == 401
    google(client)
    assert client.get("/admin/resume").status_code == 403


def test_admin_sums_the_day(env) -> None:
    env.setenv("ADMIN_EMAILS", "prof@exemple.fr, Eleve@Exemple.fr")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        google(c)
        send(c, "L9", (MIN, 1, "actif"))
        send(c, "L8", (1000, 1, "actif"))
        _spend(c, 0.12, "L9")
        _spend(c, 0.03, "autre")
        body = c.get("/admin/resume").json()
        assert body["cout_jour_usd"] == pytest.approx(0.15)
        assert body["cout_hors_lecons_usd"] == pytest.approx(0.03)
        assert body["lecons_jour"] == 2 and body["minutes_jour"] == pytest.approx(0.6, abs=0.1)
        assert body["eleves"][0]["eleve"] == "eleve@exemple.fr"
        assert body["eleves"][0]["cout_usd"] == pytest.approx(0.12)
        c.portal.call(get_engine().dispose)
    _clear()


def test_erasing_keeps_the_minutes_without_the_account(client) -> None:
    google(client)
    send(client, "L7", (1000, 1, "actif"))
    exported = client.get("/compte/export").json()
    assert exported["temps"]["lecons"][0]["minutes"] >= 0
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    row = run(client, lambda db: db.get(LessonUsage, "L7"))
    assert row is not None and row.student_id is None
