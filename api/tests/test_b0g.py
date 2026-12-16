"""B0g: feedback of the test of 10/12 (no age typed, first name), decisions of 09/12 (medicine
+ SVT, inactive accounts erased after 3 years) and the non-blocking points of the review of B0
(I4 one trial per person, I5 global cap of magic links, I7 readings need an account). SQLite
file per test; no call to Google, Resend nor any model."""

import asyncio
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.accounts import inactifs, service
from app.accounts.models import AuthSession, Student, Trial, now
from app.generation.domains import choose_domains
from app.routes import comptes
from app.scenario import prompt
from tests import test_b0a_comptes as base

client = base.client  # the fixture of B0a: a SQLite file per test
csrf, google, link_token, outbox, run = (
    base.csrf,
    base.google,
    base.link_token,
    base.outbox,
    base.run,
)


def ask_link(c: TestClient, email: str, cgu: bool = True):
    return c.post("/auth/email", json={"email": email, "next": "/", "cgu": cgu}, headers=csrf(c))


def sign_by_link(c: TestClient, email: str) -> None:
    assert ask_link(c, email).status_code == 200
    used = c.post("/auth/email/lien", json={"jeton": link_token(outbox(c)[-1])}, headers=csrf(c))
    assert used.status_code == 200, used.text


def student(c: TestClient, email: str) -> Student:
    async def get(db):
        return await db.scalar(select(Student).where(Student.email == email))

    return run(c, get)


# --- 1. the account window: the box only, the first name -----------------------------------


def test_an_account_is_created_without_an_age_but_never_without_the_box(client) -> None:
    sign_by_link(client, "sans-age@exemple.fr")
    me = client.get("/auth/moi").json()
    assert me["connecte"] and me["eleve"]["age"] is None
    client.post("/auth/deconnexion", headers=csrf(client))
    assert ask_link(client, "sans-case@exemple.fr", cgu=False).status_code == 200
    used = client.post(
        "/auth/email/lien", json={"jeton": link_token(outbox(client)[-1])}, headers=csrf(client)
    )
    assert used.status_code == 400 and used.json()["code"] == "cgu"
    # an age still sent by an old page is checked
    young = client.post(
        "/auth/email", json={"email": "j@exemple.fr", "age": 12, "cgu": True}, headers=csrf(client)
    )
    assert young.json()["code"] == "age"


def test_first_name_prefilled_by_google_asked_once_then_kept(client) -> None:
    google(client, age=None)
    eleve = client.get("/auth/moi").json()["eleve"]
    assert eleve["nom"] == "Léa" and eleve["prenom_a_demander"] is True
    r = client.post("/compte/prenom", json={"prenom": "  Léa-Rose "}, headers=csrf(client))
    assert r.status_code == 200 and r.json()["prenom"] == "Léa-Rose"
    eleve = client.get("/auth/moi").json()["eleve"]
    assert eleve["nom"] == "Léa-Rose" and eleve["prenom_a_demander"] is False
    # signing in again does not ask again, nor change the name
    client.post("/auth/deconnexion", headers=csrf(client))
    google(client, age=None)
    eleve = client.get("/auth/moi").json()["eleve"]
    assert eleve["nom"] == "Léa-Rose" and eleve["prenom_a_demander"] is False
    assert client.get("/compte/export").json()["compte"]["prenom_demande_le"]


def test_first_name_checked_empty_allowed_and_needs_an_account(client) -> None:
    assert (
        client.post("/compte/prenom", json={"prenom": "Léa"}, headers=csrf(client)).status_code
        == 401
    )
    sign_by_link(client, "prenom@exemple.fr")
    assert client.get("/auth/moi").json()["eleve"]["nom"] is None  # no name from a link
    bad = client.post("/compte/prenom", json={"prenom": "Hitler"}, headers=csrf(client))
    assert bad.status_code == 400 and bad.json()["code"] == "prenom"
    assert (
        client.post("/compte/prenom", json={"prenom": "x1"}, headers=csrf(client)).status_code
        == 400
    )
    assert client.post("/compte/prenom", json={"prenom": "Léa"}).status_code == 403  # CSRF
    empty = client.post("/compte/prenom", json={"prenom": ""}, headers=csrf(client))
    assert empty.status_code == 200 and empty.json()["prenom"] is None
    assert client.get("/auth/moi").json()["eleve"]["prenom_a_demander"] is False


def test_google_first_name() -> None:
    assert service.google_first_name("Léa", "Léa Martin") == "Léa"
    assert service.google_first_name("", "Jean-Paul Martin") == "Jean-Paul"
    assert service.google_first_name("", "") is None
    assert service.google_first_name("Putain", "") is None


# --- 2. medicine + SVT -----------------------------------------------------------------------


def test_a_lesson_of_medicine_gets_svt_too_an_exception_to_the_cap() -> None:
    assert choose_domains("Un patient arrive avec une fracture et un symptome cardiaque.") == (
        "medecine",
        "svt",
    )
    base = prompt.prompt_sizes(prompt.PROMPT_FILE.read_text(encoding="utf-8"))
    both = base["tokens_without_examples"] + prompt.estimate_tokens(
        prompt.domain_index(("medecine", "svt"))
    )
    # DECISIONS 09/12 22 h 40: ≈ 20 700 accepted (each domain alone stays under 18 000)
    assert 18000 < both < 21500, both


# --- 3. review B0: I4, I5, I7 ----------------------------------------------------------------


def test_trial_address_is_normalized() -> None:
    assert service.trial_email("Prenom.Nom+2@Gmail.com") == "prenomnom@gmail.com"
    assert service.trial_email("p.n@googlemail.com") == "pn@gmail.com"
    assert service.trial_email("p.n+x@exemple.fr") == "p.n@exemple.fr"


def test_one_trial_per_person_plus_and_gmail_dots(client) -> None:
    sign_by_link(client, "prenom.nom@gmail.com")
    assert student(client, "prenom.nom@gmail.com").offered_min > 0
    client.post("/auth/deconnexion", headers=csrf(client))
    client.cookies.delete("gb_appareil")  # another browser
    client.get("/auth/moi")
    sign_by_link(client, "prenomnom+2@gmail.com")
    # SEC2: one account per real address, the same one (its trial already taken)
    assert client.get("/auth/moi").json()["eleve"]["email"] == "prenom.nom@gmail.com"


def test_trials_written_before_b0g_still_count(client) -> None:
    async def old_key(db):
        db.add(Trial(key=f"email:{service.digest('a.b@gmail.com')}"))

    run(client, old_key)
    sign_by_link(client, "a.b@gmail.com")
    assert student(client, "a.b@gmail.com").offered_min == 0


def test_daily_cap_of_trials(client, monkeypatch) -> None:
    monkeypatch.setenv("ESSAIS_PAR_JOUR", "1")
    get_settings_clear()
    sign_by_link(client, "un@exemple.fr")
    assert student(client, "un@exemple.fr").offered_min > 0
    client.post("/auth/deconnexion", headers=csrf(client))
    client.cookies.delete("gb_appareil")
    client.get("/auth/moi")
    sign_by_link(client, "deux@exemple.fr")
    assert student(client, "deux@exemple.fr").offered_min == 0


def get_settings_clear() -> None:
    from app.config import get_settings

    get_settings.cache_clear()


def test_global_cap_of_magic_links_an_hour(client, monkeypatch) -> None:
    monkeypatch.setenv("LIENS_PAR_HEURE", "2")
    get_settings_clear()
    assert ask_link(client, "l1@exemple.fr").status_code == 200
    assert ask_link(client, "l2@exemple.fr").status_code == 200
    r = ask_link(client, "l3@exemple.fr")
    assert r.status_code == 429 and r.json()["code"] == "trop" and "Google" in r.json()["detail"]
    assert len(outbox(client)) == 2


def test_readings_need_an_account_and_link_info_is_limited(client, monkeypatch) -> None:
    monkeypatch.setenv("LIMITE_LECTURES_IP", "1")
    get_settings_clear()
    for path in ("/entree/lien", "/entree/lien/info", "/entree/video"):
        assert client.post(path, json={"url": "x"}).status_code == 401
    assert client.post("/entree/lire", data={"texte": "2+2"}).status_code == 401
    client.cookies.set("gb_session", "inconnu")
    assert client.post("/entree/lien/info", json={"url": "x"}).status_code == 401
    client.cookies.delete("gb_session")
    google(client)
    assert client.post("/entree/lien/info", json={"url": "x"}).status_code != 429
    assert client.post("/entree/lien/info", json={"url": "x"}).status_code == 429


# --- 4. inactive accounts --------------------------------------------------------------------


def make_old(c: TestClient, email: str, days: float, **values) -> None:
    async def age_it(db):
        st = await db.scalar(select(Student).where(Student.email == email))
        st.last_login_at = now() - timedelta(days=days)
        for k, v in values.items():
            setattr(st, k, v)
        for s in (
            await db.scalars(select(AuthSession).where(AuthSession.student_id == st.id))
        ).all():
            s.last_seen_at = now() - timedelta(days=days)

    run(c, age_it)


def sweep(c: TestClient, at_days: float = 0.0) -> dict:
    from app.config import get_settings

    async def go(db):
        return await inactifs.sweep(
            db, comptes.email_sender(), get_settings(), now() + timedelta(days=at_days)
        )

    return run(c, go)


def test_inactive_accounts_warned_a_month_before_then_erased(client) -> None:
    sign_by_link(client, "vieux@exemple.fr")
    sign_by_link(client, "actif@exemple.fr")
    make_old(client, "vieux@exemple.fr", 3 * 365 - 29)
    make_old(client, "actif@exemple.fr", 400)
    before = len(outbox(client))
    assert sweep(client) == {"avertis": 1, "effaces": 0}
    mail = outbox(client)[-1]
    assert len(outbox(client)) == before + 1 and mail.to == "vieux@exemple.fr"
    assert "seront effacés le" in mail.text and "/connexion" in mail.text
    assert sweep(client) == {"avertis": 0, "effaces": 0}  # once, and not erased yet
    assert sweep(client, at_days=29) == {"avertis": 0, "effaces": 0}  # the month not over
    assert sweep(client, at_days=31) == {"avertis": 0, "effaces": 1}
    assert student(client, "vieux@exemple.fr") is None
    assert student(client, "actif@exemple.fr") is not None


def test_signing_in_cancels_the_warning_and_a_subscriber_is_kept(client) -> None:
    sign_by_link(client, "revient@exemple.fr")
    sign_by_link(client, "abonne@exemple.fr")
    make_old(client, "revient@exemple.fr", 3 * 365)
    make_old(
        client,
        "abonne@exemple.fr",
        4 * 365,
        plan="plus_annuel",
        plan_started_at=now() - timedelta(days=200),
        plan_ends_at=now() + timedelta(days=90),
    )
    assert sweep(client) == {"avertis": 1, "effaces": 0}
    sign_by_link(client, "revient@exemple.fr")
    assert student(client, "revient@exemple.fr").inactive_warned_at is None
    assert sweep(client, at_days=40) == {"avertis": 0, "effaces": 0}


def test_a_session_still_used_is_activity(client) -> None:
    sign_by_link(client, "session@exemple.fr")
    make_old(client, "session@exemple.fr", 4 * 365)

    async def seen(db):
        st = await db.scalar(select(Student).where(Student.email == "session@exemple.fr"))
        for s in (
            await db.scalars(select(AuthSession).where(AuthSession.student_id == st.id))
        ).all():
            s.last_seen_at = now()

    run(client, seen)
    assert sweep(client) == {"avertis": 0, "effaces": 0}


def test_daily_task_only_with_a_database(monkeypatch) -> None:
    from app.config import Settings

    assert inactifs.start(Settings(database_url="")) is None

    # V1: with the inactive accounts off, the task still runs (the kept courses are purged)
    async def started() -> bool:
        task = inactifs.start(Settings(database_url="sqlite+aiosqlite://", inactifs_jours=0))
        assert task is not None
        task.cancel()
        return True

    assert asyncio.run(started())


@pytest.mark.parametrize("name", ["Léa", ""])
def test_warning_text(name) -> None:
    st = Student(id="x", email="e@exemple.fr", display_name=name or None)
    msg = inactifs.warning_message(st, now(), "https://griboard.fr")
    assert msg.text.startswith(f"Bonjour {name}," if name else "Bonjour,")
    assert "https://griboard.fr/connexion" in msg.html and msg.idempotency_key.startswith(
        "inactif-x-"
    )
