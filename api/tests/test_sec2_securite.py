"""SEC2: one account per real address (Redouane, 16/12 9 h 30), the limits of COMPTES_PAR_IP_JOUR
on both sign-ins, POST /scenario/preparer limited (SEC1, point 16), the CSP without
'unsafe-inline' for scripts (SEC1, point 17: the header comes from Next, Caddy adds none).
SQLite file per test; no paid call, nor Google, nor Resend."""

import sqlite3
from datetime import timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import select

from app.accounts import service
from app.accounts.models import Student, now
from app.routes import scenario as scenario_route
from tests.test_b0b_temps import _clear, csrf, run
from tests.test_b0e_legal import client, env, google, outbox  # noqa: F401 - fixtures

ROOT = Path(__file__).resolve().parents[2]


def link(c, email: str) -> int:
    """Signs `email` in by a magic link; the status of the link's use."""
    asked = c.post("/auth/email", json={"email": email, "next": "/", "cgu": True}, headers=csrf(c))
    assert asked.status_code == 200, asked.text
    line = next(x for x in outbox()[-1].text.splitlines() if "jeton=" in x)
    token = parse_qs(urlsplit(line).query)["jeton"][0]
    return c.post("/auth/email/lien", json={"jeton": token}, headers=csrf(c)).status_code


def another_browser(c) -> None:
    c.post("/auth/deconnexion", headers=csrf(c))
    c.cookies.clear()
    c.get("/auth/moi")


def accounts(c) -> list[Student]:
    async def get(db):
        return list((await db.scalars(select(Student).order_by(Student.created_at))).all())

    return run(c, get)


def moi(c) -> dict:
    return c.get("/auth/moi").json()["eleve"]


# --- 1. the normalized address ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "key"),
    [
        ("Prenom.Nom+cours@Gmail.com", "prenomnom@gmail.com"),
        ("p.n@googlemail.com", "pn@gmail.com"),
        ("p.n+a+b@googlemail.com", "pn@gmail.com"),
        ("  pn@gmail.com ", "pn@gmail.com"),
        ("p.n+x@exemple.fr", "p.n@exemple.fr"),  # other domains keep their dots
        ("p.n@exemple.fr", "p.n@exemple.fr"),
        ("Jean.Dupont+1@Outlook.FR", "jean.dupont@outlook.fr"),
        ("a@sous.gmail.com.fr", "a@sous.gmail.com.fr"),  # not Gmail
        ("+tag@exemple.fr", "+tag@exemple.fr"),  # nothing before the + : kept
    ],
)
def test_the_address_is_normalized(raw: str, key: str) -> None:
    assert service.email_key(raw) == key
    assert service.trial_email(raw) == key  # B0g's trial keys: the same rule


# --- 2. one account per real address ---------------------------------------------------------


def test_a_gmail_alias_signs_in_the_existing_account(client) -> None:  # noqa: F811
    assert link(client, "prenom.nom@gmail.com") == 200
    first = moi(client)
    another_browser(client)
    assert link(client, "Prenom.Nom+cours@googlemail.com") == 200
    again = moi(client)
    assert again["id"] == first["id"]
    assert again["email"] == "prenom.nom@gmail.com"  # the address typed at the creation
    (only,) = accounts(client)
    assert only.email_key == "prenomnom@gmail.com"
    # the e-mails go to the address typed at the creation (the welcome one, once)
    welcome = [m for m in client.portal.call(_inbox) if m.idempotency_key.startswith("bienvenue-")]
    assert [m.to for m in welcome] == ["prenom.nom@gmail.com"]


async def _inbox():
    from app.routes import comptes

    return comptes.email_sender().inner.outbox


def test_google_and_a_link_share_one_account(client) -> None:  # noqa: F811
    assert google(client, email="pn@gmail.com").endswith("compte=ok")
    first = moi(client)
    another_browser(client)
    assert link(client, "p.n+2@gmail.com") == 200
    assert moi(client)["id"] == first["id"]
    another_browser(client)
    assert google(client, email="p.n@googlemail.com").endswith("compte=ok")
    assert moi(client)["id"] == first["id"]
    assert len(accounts(client)) == 1


def test_other_domains_only_lose_the_plus(client) -> None:  # noqa: F811
    assert link(client, "p.n@exemple.fr") == 200
    first = moi(client)["id"]
    another_browser(client)
    assert link(client, "p.n+devoirs@exemple.fr") == 200
    assert moi(client)["id"] == first
    another_browser(client)
    assert link(client, "pn@exemple.fr") == 200  # another person: the dots count here
    assert moi(client)["id"] != first
    assert len(accounts(client)) == 2


def test_two_sign_ins_at_once_never_make_two_accounts(client, monkeypatch) -> None:  # noqa: F811
    """The account was created between the lookup and the insert: the unique key refuses the
    second one, and the sign-in goes on the existing account."""
    assert link(client, "course@gmail.com") == 200
    original = accounts(client)[0].id
    real = service.find_account
    calls = {"n": 0}

    async def late(db, email):
        calls["n"] += 1
        return None if calls["n"] == 1 else await real(db, email)

    monkeypatch.setattr(service, "find_account", late)

    async def go(db):
        return await service.sign_in(db, "co.urse+x@gmail.com", None, "", None, None, 30, "v")

    signed = run(client, go)
    assert signed.created is False and signed.student.id == original
    assert len(accounts(client)) == 1


def _old_duplicates(c) -> None:
    """Two accounts of one person, created before SEC2 (the second has no key)."""

    async def add(db):
        db.add(Student(id="a" * 32, email="dup.licate@gmail.com", email_key="duplicate@gmail.com"))
        db.add(
            Student(
                id="b" * 32,
                email="duplicate+2@gmail.com",
                email_key=None,
                created_at=now() + timedelta(seconds=5),
            )
        )

    run(c, add)


def test_old_duplicates_are_never_merged_each_signs_in_as_itself(client) -> None:  # noqa: F811
    _old_duplicates(client)
    assert link(client, "duplicate+2@gmail.com") == 200
    assert moi(client)["id"] == "b" * 32
    another_browser(client)
    assert link(client, "dup.licate@gmail.com") == 200
    assert moi(client)["id"] == "a" * 32
    another_browser(client)
    assert link(client, "d.u.p.licate+3@gmail.com") == 200  # a new alias: the oldest one
    assert moi(client)["id"] == "a" * 32
    assert len(accounts(client)) == 2


def test_admin_lists_the_duplicates(client) -> None:  # noqa: F811
    _old_duplicates(client)
    assert google(client, email="eleve@exemple.fr").endswith("compte=ok")
    assert client.get("/admin/doublons").status_code == 403  # not an admin
    another_browser(client)
    assert google(client, email="admin@exemple.fr").endswith("compte=ok")
    body = client.get("/admin/doublons").json()["doublons"]
    assert len(body) == 1
    assert body[0]["adresse"] == "duplicate@gmail.com"
    assert [a["email"] for a in body[0]["comptes"]] == [
        "dup.licate@gmail.com",
        "duplicate+2@gmail.com",
    ]
    assert [a["cle"] for a in body[0]["comptes"]] == [True, False]


def test_admin_page_shows_the_duplicates() -> None:
    page = (ROOT / "web" / "src" / "app" / "admin" / "page.tsx").read_text(encoding="utf-8")
    assert "<AdminDuplicates />" in page


# --- 3. COMPTES_PAR_IP_JOUR, by Google as by a link --------------------------------------------


def _offered(c) -> float:
    mine = moi(c)["id"]

    async def get(db):
        return (await db.get(Student, mine)).offered_min

    return run(c, get)


def test_free_accounts_per_ip_by_google(client, env) -> None:  # noqa: F811
    env.setenv("COMPTES_PAR_IP_JOUR", "2")
    _clear()
    got = []
    for k in range(3):
        another_browser(client)
        assert google(client, email=f"g{k}@exemple.fr").endswith("compte=ok")
        got.append(_offered(client) > 0)
    assert got == [True, True, False]


def test_free_accounts_per_ip_by_link(client, env) -> None:  # noqa: F811
    env.setenv("COMPTES_PAR_IP_JOUR", "2")
    env.setenv("LIMITE_LIENS_IP", "100")
    _clear()
    got = []
    for k in range(3):
        another_browser(client)
        assert link(client, f"l{k}@exemple.fr") == 200
        got.append(_offered(client) > 0)
    assert got == [True, True, False]


def test_google_and_links_count_together_per_ip(client, env) -> None:  # noqa: F811
    env.setenv("COMPTES_PAR_IP_JOUR", "2")
    _clear()
    another_browser(client)
    assert google(client, email="g@exemple.fr").endswith("compte=ok")
    another_browser(client)
    assert link(client, "l@exemple.fr") == 200
    another_browser(client)
    assert google(client, email="h@exemple.fr").endswith("compte=ok")
    assert _offered(client) == 0


# --- 4. /scenario/preparer ---------------------------------------------------------------------

SCENARIO = {"version": 1}  # refused by the validator (422): the limit comes first anyway


def test_preparer_is_limited_per_ip(client, env) -> None:  # noqa: F811
    env.setenv("LIMITE_PREPARATIONS_IP", "3")
    env.setenv("LIMITE_PREPARATIONS_COMPTE", "0")
    _clear()
    client.cookies.clear()
    codes = [client.post("/scenario/preparer", json=SCENARIO).status_code for _ in range(4)]
    assert codes[:3] != [429] * 3 and 429 not in codes[:3]
    assert codes[3] == 429


def test_preparer_is_limited_per_account(client, env) -> None:  # noqa: F811
    env.setenv("LIMITE_PREPARATIONS_IP", "0")
    env.setenv("LIMITE_PREPARATIONS_COMPTE", "2")
    _clear()
    codes = [client.post("/scenario/preparer", json=SCENARIO).status_code for _ in range(3)]
    assert 429 not in codes[:2] and codes[2] == 429
    another_browser(client)  # another browser (its own device cookie)
    assert client.post("/scenario/preparer", json=SCENARIO).status_code != 429


def test_preparer_limits_are_wide_by_default() -> None:
    from app.config import Settings

    settings = Settings(_env_file=None)
    assert settings.limite_preparations_compte >= 1000
    assert settings.limite_preparations_ip >= 5000
    example = (ROOT / ".env.example").read_text(encoding="utf-8")
    for name in ("LIMITE_PREPARATIONS_COMPTE", "LIMITE_PREPARATIONS_IP", "PREPARER_LENT_S"):
        assert f"{name}=" in example


def test_a_slow_preparation_is_logged(client, env, monkeypatch) -> None:  # noqa: F811
    env.setenv("PREPARER_LENT_S", "0")
    _clear()
    said: list[str] = []
    monkeypatch.setattr(scenario_route.log, "warning", lambda msg, *a: said.append(msg % a))
    client.post("/scenario/preparer", json=SCENARIO)
    assert said and said[0].startswith("prepare: slow call")


# --- 5. the CSP --------------------------------------------------------------------------------


def test_caddy_adds_no_second_csp() -> None:
    caddy = (ROOT / "deploiement" / "caddy" / "griboard.caddy").read_text(encoding="utf-8")
    live = [x for x in caddy.splitlines() if not x.strip().startswith("#")]
    assert not any("Content-Security-Policy" in x for x in live)
    assert "unsafe-inline" not in "\n".join(live)


def test_the_csp_of_next_has_no_unsafe_inline_for_scripts() -> None:
    source = (ROOT / "web" / "src" / "lib" / "sec" / "csp.ts").read_text(encoding="utf-8")
    script = next(x for x in source.splitlines() if "script-src" in x)
    assert "unsafe-inline" not in script and "nonce-" in script
    assert (ROOT / "web" / "src" / "proxy.ts").exists()


# --- 6. migration 0025 --------------------------------------------------------------------------


def test_migration_0025_keys_the_oldest_of_old_duplicates(tmp_path, monkeypatch) -> None:
    from alembic import command
    from alembic.config import Config
    from alembic.script import ScriptDirectory

    path = tmp_path / "m.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{path}")
    monkeypatch.chdir(Path(__file__).resolve().parents[1])
    _clear()
    try:
        config = Config()
        config.set_main_option("script_location", "migrations")
        assert ScriptDirectory.from_config(config).get_heads() == ["0025"]
        command.upgrade(config, "0024")
        with sqlite3.connect(path) as db:
            for sid, email, when in [
                ("s1", "p.n@gmail.com", "2026-12-01 10:00:00"),
                ("s2", "pn+2@googlemail.com", "2026-12-02 10:00:00"),
                ("s3", "autre@exemple.fr", "2026-12-03 10:00:00"),
            ]:
                db.execute(
                    "INSERT INTO students (id, email, created_at, updated_at, last_login_at) "
                    "VALUES (?, ?, ?, ?, ?)",
                    (sid, email, when, when, when),
                )
        command.upgrade(config, "head")
        with sqlite3.connect(path) as db:
            keys = dict(db.execute("SELECT id, email_key FROM students"))
            assert keys == {"s1": "pn@gmail.com", "s2": None, "s3": "autre@exemple.fr"}
            try:
                db.execute(
                    "INSERT INTO students (id, email, email_key) VALUES ('s4', 'x@y.fr', "
                    "'pn@gmail.com')"
                )
                raise AssertionError("the key must be unique")
            except sqlite3.IntegrityError:
                pass
        command.downgrade(config, "0024")
    finally:
        _clear()
