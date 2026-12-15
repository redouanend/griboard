"""B0a: accounts (Google simulated, magic link), cookies, CSRF, attaching, trial, boards,
export and erasure. SQLite file per test; no call to Google nor to Resend."""

import asyncio
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.accounts import service
from app.accounts.models import AuthSession, Device, LoginRequest, Student, Trial, now
from app.config import Settings, get_settings
from app.db import get_engine, get_sessionmaker
from app.main import app
from app.providers.email import EmailMessage, FakeEmail, LimitedEmail, ResendEmail, build_email
from app.providers.errors import (
    ProviderConfigError,
    ProviderHTTPError,
    UnknownProviderError,
)
from app.providers.google_oauth import (
    FakeGoogle,
    Google,
    OAuthRefused,
    build_google_oauth,
    challenge,
    identity_of,
)
from app.providers.limits import CallLimiter
from app.routes import comptes

PUBLIC = "https://griboard.test"


def _clear() -> None:
    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()
    comptes.email_sender.cache_clear()
    comptes.google_oauth.cache_clear()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite+aiosqlite:///{tmp_path / 'comptes.db'}")
    monkeypatch.setenv("DB_CREATE_ALL", "true")
    monkeypatch.setenv("EMAIL_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_OAUTH_PROVIDER", "fake")
    monkeypatch.setenv("GOOGLE_FAKE_EMAIL", "eleve@exemple.fr")
    monkeypatch.setenv("PUBLIC_URL", PUBLIC)
    monkeypatch.setenv("COOKIE_SECURE", "true")
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        yield c
        c.portal.call(get_engine().dispose)
    _clear()


def run(c: TestClient, fn):
    """Runs `fn(db)` on the app's loop, with a session of the test database."""

    async def go():
        async with get_sessionmaker()() as db:
            out = await fn(db)
            await db.commit()
            return out

    return c.portal.call(go)


def put_cookie(c: TestClient, name: str, value: str) -> None:
    c.cookies.delete(name)
    c.cookies.set(name, value)


def csrf(c: TestClient) -> dict[str, str]:
    return {"X-CSRF-Token": c.cookies.get("gb_csrf") or ""}


def google(c: TestClient, age: int | None = 17, next_path: str = "/tableaux"):
    params = {"next": next_path, "cgu": "1"} | ({"age": str(age)} if age is not None else {})
    start = c.get("/auth/google", params=params, follow_redirects=False)
    assert start.status_code == 303
    target = urlsplit(start.headers["location"])
    if not target.netloc:  # refused before Google
        return start, None
    assert f"{target.scheme}://{target.netloc}{target.path}" == f"{PUBLIC}/api/auth/google/callback"
    query = {k: v[0] for k, v in parse_qs(target.query).items()}
    back = c.get("/auth/google/callback", params=query, follow_redirects=False)
    return start, back


def outbox(c: TestClient) -> list[EmailMessage]:
    inner = comptes.email_sender().inner
    assert isinstance(inner, FakeEmail)
    # A1: the welcome e-mails apart (tested in test_a1_mails.py)
    return [m for m in inner.outbox if not m.idempotency_key.startswith("bienvenue-")]


def link_token(message: EmailMessage) -> str:
    line = next(x for x in message.text.splitlines() if x.startswith(PUBLIC))
    assert line.startswith(f"{PUBLIC}/connexion?jeton=")
    return parse_qs(urlsplit(line).query)["jeton"][0]


def magic(c: TestClient, email: str = "eleve@exemple.fr", age: int = 16) -> dict:
    asked = c.post(
        "/auth/email", json={"email": email, "age": age, "next": "/", "cgu": True}, headers=csrf(c)
    )
    assert asked.status_code == 200, asked.text
    used = c.post("/auth/email/lien", json={"jeton": link_token(outbox(c)[-1])}, headers=csrf(c))
    assert used.status_code == 200, used.text
    return used.json()


# --- without a database ----------------------------------------------------------------------


def test_accounts_off_without_database(monkeypatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "")
    _clear()
    try:
        c = TestClient(app, base_url="https://testserver")
        assert c.get("/auth/moi").json() == {"comptes": False, "connecte": False, "eleve": None}
        assert c.get("/tableaux").status_code == 503
    finally:
        _clear()


# --- cookies ---------------------------------------------------------------------------------


def test_anonymous_visit_gets_a_device_and_a_csrf_token(client) -> None:
    body = client.get("/auth/moi").json()
    assert body == {"comptes": True, "connecte": False, "eleve": None}
    assert client.cookies.get("gb_appareil") and client.cookies.get("gb_csrf")
    devices = run(client, lambda db: db.scalars(select(Device)))
    assert len(devices.all()) == 1


def test_google_sign_in_sets_a_strict_session_cookie(client) -> None:
    _, back = google(client, age=17, next_path="/lecon/nouvelle?enonce=x")
    assert back.status_code == 303
    assert back.headers["location"] == "/lecon/nouvelle?enonce=x&compte=ok"
    cookies = back.headers.get_list("set-cookie")
    session = next(x for x in cookies if x.startswith("gb_session="))
    for flag in ("HttpOnly", "Secure", "SameSite=lax", "Path=/"):
        assert flag.lower() in session.lower()
    token = next(x for x in cookies if x.startswith("gb_csrf="))
    assert "httponly" not in token.lower() and "secure" in token.lower()
    me = client.get("/auth/moi").json()
    assert me["connecte"] and me["eleve"]["email"] == "eleve@exemple.fr"
    # B0b: the trial (the offered minutes) is taken when the account is made
    assert me["eleve"]["age"] == 17 and me["essai_disponible"] is False


def test_google_refuses_a_state_this_browser_did_not_start(client) -> None:
    start = client.get("/auth/google", params={"age": "17", "cgu": "1"}, follow_redirects=False)
    query = {k: v[0] for k, v in parse_qs(urlsplit(start.headers["location"]).query).items()}
    put_cookie(client, "gb_oauth", "another-state")
    back = client.get("/auth/google/callback", params=query, follow_redirects=False)
    assert back.headers["location"] == "/?compte=google"
    assert not client.get("/auth/moi").json()["connecte"]


def test_google_state_is_used_once_and_age_is_checked(client) -> None:
    start = client.get("/auth/google", params={"age": "17", "cgu": "1"}, follow_redirects=False)
    query = {k: v[0] for k, v in parse_qs(urlsplit(start.headers["location"]).query).items()}
    state = client.cookies.get("gb_oauth")
    first = client.get("/auth/google/callback", params=query, follow_redirects=False)
    assert first.headers["location"] == "/?compte=ok"
    put_cookie(client, "gb_oauth", state)
    again = client.get("/auth/google/callback", params=query, follow_redirects=False)
    assert again.headers["location"] == "/?compte=google"
    # under 15: refused before Google
    young, back = google(client, age=14)
    assert back is None and young.headers["location"] == "/tableaux?compte=age"


def test_google_new_account_needs_no_age_and_cancel_is_said(client) -> None:
    # B0g: the box « J'ai 15 ans ou plus » (the CGU) is enough, no age typed
    _, back = google(client, age=None)
    assert back.headers["location"] == "/tableaux?compte=ok"
    assert client.get("/auth/moi").json()["eleve"]["age"] is None
    start = client.get("/auth/google", params={"age": "18", "cgu": "1"}, follow_redirects=False)
    state = parse_qs(urlsplit(start.headers["location"]).query)["state"][0]
    cancel = client.get(
        "/auth/google/callback",
        params={"state": state, "error": "access_denied"},
        follow_redirects=False,
    )
    assert cancel.headers["location"] == "/?compte=annule"


def test_returning_student_signs_in_again_without_age(client) -> None:
    google(client, age=17)
    client.post("/auth/deconnexion", headers=csrf(client))
    _, back = google(client, age=None)
    assert back.headers["location"] == "/tableaux?compte=ok"


def test_next_never_leaves_the_site() -> None:
    for bad in ("https://evil.example", "//evil.example", "/\\evil", "", None, "x"):
        assert service.safe_next(bad) == "/"
    assert service.safe_next("/tableaux?a=1") == "/tableaux?a=1"


# --- magic link ------------------------------------------------------------------------------


def test_magic_link_signs_in_once(client) -> None:
    assert magic(client)["suite"] == "/"
    message = outbox(client)[-1]
    assert message.to == "eleve@exemple.fr" and "15 minutes" in message.text
    assert message.idempotency_key.startswith("lien-")
    me = client.get("/auth/moi").json()
    assert me["connecte"] and me["eleve"]["age"] == 16
    again = client.post(
        "/auth/email/lien", json={"jeton": link_token(message)}, headers=csrf(client)
    )
    assert again.status_code == 400 and again.json()["code"] == "lien"


def test_magic_link_expires_after_15_minutes(client) -> None:
    client.post("/auth/email", json={"email": "a@exemple.fr", "age": 20}, headers=csrf(client))
    token = link_token(outbox(client)[-1])

    async def age_it(db):
        await db.execute(update(LoginRequest).values(expires_at=now() - timedelta(seconds=1)))

    run(client, age_it)
    used = client.post("/auth/email/lien", json={"jeton": token}, headers=csrf(client))
    assert used.status_code == 400 and used.json()["code"] == "expire"
    rows = run(client, lambda db: db.scalars(select(LoginRequest)))
    expiry = rows.all()[0]
    assert expiry.email == "a@exemple.fr"


def test_magic_link_refuses_disposable_bad_and_too_many(client) -> None:
    for email, code in (("x@yopmail.com", "jetable"), ("x@a.b.mailinator.com", "jetable")):
        r = client.post("/auth/email", json={"email": email, "age": 16}, headers=csrf(client))
        assert r.status_code == 400 and r.json()["code"] == code
    bad = client.post("/auth/email", json={"email": "pas-une-adresse"}, headers=csrf(client))
    assert bad.json()["code"] == "email"
    young = client.post(
        "/auth/email", json={"email": "j@exemple.fr", "age": 12}, headers=csrf(client)
    )
    assert young.json()["code"] == "age"
    for _ in range(5):
        ok = client.post("/auth/email", json={"email": "B@Exemple.fr"}, headers=csrf(client))
        assert ok.status_code == 200
    too = client.post("/auth/email", json={"email": "b@exemple.fr"}, headers=csrf(client))
    assert too.status_code == 429 and too.json()["code"] == "trop"
    assert len(outbox(client)) == 5


def test_email_failure_is_said(client) -> None:
    class Down:
        name = "down"

        async def send(self, message):
            raise ProviderHTTPError(500, "down")

    limiter = CallLimiter(
        "email", max_concurrency=1, timeout_s=1, max_retries=1, backoff_base_s=0.001,
        backoff_max_s=0.001,
    )  # fmt: skip
    app.dependency_overrides[comptes.email_sender] = lambda: LimitedEmail(Down(), limiter)
    try:
        r = client.post(
            "/auth/email", json={"email": "c@exemple.fr", "age": 16}, headers=csrf(client)
        )
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 502 and r.json()["code"] == "envoi"


# --- CSRF, rotation ---------------------------------------------------------------------------


def test_writes_need_the_csrf_token(client) -> None:
    assert client.post("/auth/email", json={"email": "d@exemple.fr", "age": 16}).status_code == 403
    wrong = {"X-CSRF-Token": "autre"}
    r = client.post("/auth/email", json={"email": "d@exemple.fr", "age": 16}, headers=wrong)
    assert r.status_code == 403
    before = csrf(client)
    google(client)
    # the token of before the sign-in is no longer the session's
    put_cookie(client, "gb_csrf", before["X-CSRF-Token"])
    assert client.post("/auth/deconnexion", headers=before).status_code == 403
    # a lost token is given again by /auth/moi, bound to the session
    client.cookies.delete("gb_csrf")
    assert client.get("/auth/moi").json()["connecte"]
    assert client.post("/auth/deconnexion", headers=csrf(client)).status_code == 200
    assert not client.get("/auth/moi").json()["connecte"]


def test_session_rotates_at_each_sign_in(client) -> None:
    google(client)
    first = client.cookies.get("gb_session")
    google(client)
    second = client.cookies.get("gb_session")
    assert first and second and first != second
    sessions = run(client, lambda db: db.scalars(select(AuthSession))).all()
    assert [s.id for s in sessions] == [service.digest(second)]
    put_cookie(client, "gb_session", first)
    assert not client.get("/auth/moi").json()["connecte"]


def test_expired_session_is_signed_out(client) -> None:
    google(client)

    async def expire(db):
        await db.execute(update(AuthSession).values(expires_at=now() - timedelta(minutes=1)))

    run(client, expire)
    assert not client.get("/auth/moi").json()["connecte"]


# --- attaching, trial ------------------------------------------------------------------------


def test_sign_in_attaches_the_device_and_the_local_boards(client) -> None:
    google(client)
    student = run(client, lambda db: db.scalar(select(Student)))
    devices = run(client, lambda db: db.scalars(select(Device))).all()
    assert [d.student_id for d in devices] == [student.id]
    local = [board("L1", "2026-12-08T10:00:00.000Z"), board("L2", "2026-12-09T10:00:00.000Z")]
    local.append({"id": "pas valide!", "title": "x"})
    r = client.post("/tableaux/import", json={"boards": local}, headers=csrf(client))
    assert r.json() == {"importes": 2}
    assert [b["id"] for b in client.get("/tableaux").json()["boards"]] == ["L2", "L1"]


def test_one_trial_per_account_and_per_device(client) -> None:
    google(client)
    # B0b: taken when the account was made (its offered minutes)
    assert client.get("/temps").json()["periode"] == "offertes"
    assert client.post("/compte/essai", headers=csrf(client)).json() == {"accorde": False}
    assert client.get("/auth/moi").json()["essai_disponible"] is False
    # another account on the same device: no trial
    client.post("/auth/deconnexion", headers=csrf(client))
    magic(client, "autre@exemple.fr")
    assert client.post("/compte/essai", headers=csrf(client)).json() == {"accorde": False}
    # the first account, erased then created again: still no trial (the keys stay)
    client.post("/auth/deconnexion", headers=csrf(client))
    client.cookies.delete("gb_appareil")
    client.get("/auth/moi")  # a new device
    google(client)
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    google(client)
    assert client.post("/compte/essai", headers=csrf(client)).json() == {"accorde": False}
    trials = run(client, lambda db: db.scalars(select(Trial))).all()
    assert all(not t.key.endswith("eleve@exemple.fr") for t in trials)  # hashes only


def test_trial_needs_an_account(client) -> None:
    assert client.post("/compte/essai", headers=csrf(client)).status_code == 401


# --- boards ----------------------------------------------------------------------------------


def board(board_id: str, date: str, state: str = "en_cours", **more) -> dict:
    return {
        "id": board_id,
        "title": f"Leçon {board_id}",
        "mode": "notion",
        "subject": "maths",
        "date": date,
        "state": state,
        "query": "enonce=x",
    } | more


def test_boards_of_the_student(client) -> None:
    assert client.get("/tableaux").status_code == 401
    google(client)
    h = csrf(client)
    assert client.put("/tableaux/A", json=board("A", "2026-12-01T10:00:00Z"), headers=h).json()
    client.put("/tableaux/A", json=board("A", "2026-12-01T10:00:00Z", "terminee"), headers=h)
    # a finished lesson stays finished; the first date is kept
    later = board("A", "2026-12-05T10:00:00Z", title="Nouveau titre", mode="bizarre")
    client.put("/tableaux/A", json=later, headers=h)
    (only,) = client.get("/tableaux").json()["boards"]
    assert only["state"] == "terminee" and only["date"] == "2026-12-01T10:00:00Z"
    assert only["title"] == "Nouveau titre" and only["mode"] == "notion"
    r = client.post("/tableaux/A/etat", json={"state": "expiree"}, headers=h)
    assert r.json() == {"ok": True}
    assert client.get("/tableaux").json()["boards"][0]["state"] == "expiree"
    assert client.put("/tableaux/B", json=board("C", "2026-12-01"), headers=h).status_code == 422
    assert client.put("/tableaux/A", json=board("A", "2026-12-01")).status_code == 403
    # another student sees none of them
    client.post("/auth/deconnexion", headers=csrf(client))
    magic(client, "autre@exemple.fr")
    assert client.get("/tableaux").json() == {"boards": []}


def test_boards_beyond_60_leave_oldest_first(client) -> None:
    google(client)
    boards = [board(f"B{i}", f"2026-10-{1 + i % 28:02d}T{i % 24:02d}:00:00Z") for i in range(62)]
    client.post("/tableaux/import", json={"boards": boards}, headers=csrf(client))
    kept = client.get("/tableaux").json()["boards"]
    assert len(kept) == 60


# --- export, erasure -------------------------------------------------------------------------


def test_export_and_erase(client) -> None:
    google(client)
    h = csrf(client)
    client.put("/tableaux/A", json=board("A", "2026-12-01T10:00:00Z"), headers=h)
    exported = client.get("/compte/export")
    assert "attachment" in exported.headers["content-disposition"]
    data = exported.json()
    assert data["compte"]["email"] == "eleve@exemple.fr"
    assert [b["id"] for b in data["tableaux"]] == ["A"] and len(data["connexions"]) == 1
    assert "csrf" not in exported.text and "verifier" not in exported.text
    refused = client.post("/compte/effacer", json={}, headers=h)
    assert refused.status_code == 400
    erased = client.post("/compte/effacer", json={"confirmer": True}, headers=h)
    assert erased.json() == {"efface": True}
    assert not client.get("/auth/moi").json()["connecte"]
    for table in (Student, AuthSession, LoginRequest):
        assert run(client, lambda db, t=table: db.scalars(select(t))).all() == []
    devices = run(client, lambda db: db.scalars(select(Device))).all()
    assert devices and all(d.student_id is None for d in devices)
    assert client.get("/compte/export").status_code == 401


# --- providers -------------------------------------------------------------------------------


def test_pkce_challenge_of_rfc_7636() -> None:
    verifier = "dBjftJeZ4CVP-mB92K27uhbUJU1p1r_wW1gFWFOEjXk"
    assert challenge(verifier) == "E9Melhoa2OwvFrEMTJguCHaoeK1t8URWbuGJSstw-cM"


def test_google_consent_address_asks_code_with_pkce() -> None:
    url = Google("id-1", "secret-1", 5).authorize_url("st", "ch", f"{PUBLIC}/cb")
    query = parse_qs(urlsplit(url).query)
    assert url.startswith("https://accounts.google.com/o/oauth2/v2/auth?")
    assert query["response_type"] == ["code"] and query["code_challenge_method"] == ["S256"]
    assert query["code_challenge"] == ["ch"] and query["state"] == ["st"]
    assert "secret-1" not in url


def test_google_id_token_checks() -> None:
    good = {
        "iss": "https://accounts.google.com",
        "aud": "id-1",
        "exp": 2_000_000_000,
        "sub": "123",
        "email": "e@gmail.com",
        "email_verified": True,
    }
    assert identity_of(good, "id-1", now=1_900_000_000).email_verified
    for change in ({"iss": "x"}, {"aud": "id-2"}, {"exp": 1}, {"email": None}):
        with pytest.raises(OAuthRefused):
            identity_of(good | change, "id-1", now=1_900_000_000)
    assert not identity_of(good | {"email_verified": "true"}, "id-1", 1_900_000_000).email_verified


def test_google_exchange_sends_the_verifier(monkeypatch) -> None:
    import base64
    import json

    import httpx2

    claims = {
        "iss": "accounts.google.com",
        "aud": "id-1",
        "exp": 4_000_000_000,
        "sub": "9",
        "email": "e@gmail.com",
        "email_verified": True,
        "name": "Élève",
    }
    payload = base64.urlsafe_b64encode(json.dumps(claims).encode()).rstrip(b"=").decode()
    seen = {}

    async def post(self, url, data=None, **_):
        seen.update(url=url, data=data)
        return httpx2.Response(200, json={"id_token": f"h.{payload}.s"}, request=None)

    monkeypatch.setattr(httpx2.AsyncClient, "post", post)
    who = asyncio.run(Google("id-1", "secret-1", 5).exchange("c0de", "v" * 50, f"{PUBLIC}/cb"))
    assert who.email == "e@gmail.com" and who.name == "Élève"
    assert seen["data"]["code_verifier"] == "v" * 50
    assert seen["data"]["grant_type"] == "authorization_code"


def test_provider_factories() -> None:
    assert build_email(Settings(_env_file=None)).name == "fake"
    assert build_google_oauth(Settings(_env_file=None)).name == "fake"
    with pytest.raises(UnknownProviderError):
        build_email(Settings(_env_file=None, email_provider="sendgrid"))
    with pytest.raises(ProviderConfigError):
        build_email(Settings(_env_file=None, email_provider="resend"))
    with pytest.raises(ProviderConfigError):
        build_google_oauth(Settings(_env_file=None, google_oauth_provider="google"))
    assert isinstance(FakeGoogle().authorize_url("s", "c", "https://x/cb"), str)


def test_resend_body_and_retry(monkeypatch) -> None:
    calls = []

    async def post_json(client, provider, url, body, headers):
        calls.append((url, body, headers))
        if len(calls) == 1:
            raise ProviderHTTPError(503, "busy")
        return {"id": "em_1"}

    monkeypatch.setattr("app.providers.email.post_json", post_json)
    sender = ResendEmail("re_key", "https://api.resend.com/", "Griboard <no-reply@griboard.fr>", 5)
    limiter = CallLimiter(
        "email", max_concurrency=1, timeout_s=5, max_retries=2, backoff_base_s=0.001,
        backoff_max_s=0.001,
    )  # fmt: skip
    message = EmailMessage("e@exemple.fr", "Sujet", "texte", idempotency_key="lien-1")
    assert asyncio.run(LimitedEmail(sender, limiter).send(message)) == "em_1"
    assert len(calls) == 2
    url, body, headers = calls[-1]
    assert url == "https://api.resend.com/emails"
    assert body["from"] == "Griboard <no-reply@griboard.fr>" and body["to"] == ["e@exemple.fr"]
    assert headers["Idempotency-Key"] == "lien-1" and headers["Authorization"] == "Bearer re_key"


def test_migration_0006_matches_the_tables(tmp_path, monkeypatch) -> None:
    from alembic import command
    from alembic.autogenerate import compare_metadata
    from alembic.config import Config
    from alembic.migration import MigrationContext
    from sqlalchemy import create_engine

    import app.generation.journal  # noqa: F401
    import app.voice.journal  # noqa: F401
    import app.voice.lesson  # noqa: F401
    from app.db import Base

    url = f"sqlite:///{tmp_path / 'mig.db'}"
    monkeypatch.setenv("DATABASE_URL", url)
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    try:
        # no ini file: its logging setup would silence the loggers of the other tests
        config = Config()
        config.set_main_option("script_location", "migrations")
        command.upgrade(config, "head")
        engine = create_engine(url)
        with engine.connect() as conn:
            assert compare_metadata(MigrationContext.configure(conn), Base.metadata) == []
        engine.dispose()
    finally:
        _clear()


def test_old_sign_in_requests_are_purged(client) -> None:
    client.post("/auth/email", json={"email": "p@exemple.fr", "age": 16}, headers=csrf(client))

    async def very_old(db):
        await db.execute(update(LoginRequest).values(expires_at=now() - timedelta(days=2)))

    run(client, very_old)
    client.post("/auth/email", json={"email": "q@exemple.fr", "age": 16}, headers=csrf(client))
    rows = run(client, lambda db: db.scalars(select(LoginRequest))).all()
    assert [r.email for r in rows] == ["q@exemple.fr"]
