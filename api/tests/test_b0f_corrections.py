"""B0f: the blocking findings of the review of B0 (docs/revue/B0.md), one test (or more) per
scenario: C1 (simulated providers in production), I6 (deployment, /health), C2 (minutes debited
by the server, the daily cap for everyone), I1 (a database out of reach at the start), I2 (one
subscription per account, a pass during a plan), I3 (refund = end of the offer, older payment,
grace period). Everything simulated: no call to Stripe, Google nor Resend."""

import json
import os
import re
import shutil
import subprocess
import sys
import time
from datetime import timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.accounts import temps
from app.accounts.models import aware, now
from app.config import Settings, get_settings, production
from app.db import GUARD, drain
from app.grille import grille
from app.main import app
from app.providers.check import (
    SimulatedInProduction,
    check_production,
    production_problems,
    simulation_allowed,
)
from app.providers.payments import event, fake_invoice, fake_subscription
from app.routes import temps as temps_routes
from tests.test_b0b_temps import _clear, csrf, edit_student, google, me, run
from tests.test_b0c_paiement import (  # noqa: F401 (the fixtures)
    balance,
    buy,
    client,
    env,
    fake,
    post_event,
    subscribed,
)

ROOT = Path(__file__).resolve().parents[2]
LESSON = {"statement": "Calcule 2 + 2."}


def start(c: TestClient):
    return c.post("/generation/fil", json=LESSON)


def lesson_id(answer) -> str:
    return answer.text.split('"id": "', 1)[1].split('"', 1)[0]


# --- C1: simulated providers on the public site ------------------------------------------------


def test_production_is_https_on_a_real_domain_or_env() -> None:
    def prod(**values) -> bool:
        return production(Settings(_env_file=None, **values))

    assert prod(public_url="https://griboard.fr")
    assert prod(public_url="https://www.griboard.fr/")
    assert prod(env="production", public_url="http://localhost:3000")
    for url in (
        "http://localhost:3000",
        "http://griboard.fr",  # never served in http: not the public site
        "https://localhost:3000",
        "https://127.0.0.1",
        "https://griboard.test",  # the tests, the smoke test (RFC 2606 / 6761)
        "https://exemple.example",
        "https://site.localhost",
    ):
        assert not prod(public_url=url), url


def test_api_refuses_to_start_in_production_with_a_simulated_provider(env) -> None:  # noqa: F811
    env.setenv("PUBLIC_URL", "https://griboard.fr")
    _clear()
    # every one of the three left to its default (`fake`) would let anyone in, or buy for free
    problems = production_problems(get_settings())
    assert [p.split("=")[0] for p in problems] == [
        "GOOGLE_OAUTH_PROVIDER",
        "STRIPE_PROVIDER",
        "EMAIL_PROVIDER",
    ]
    with pytest.raises(SimulatedInProduction), TestClient(app):
        pass
    env.delenv("PUBLIC_URL")
    env.setenv("ENV", "production")
    _clear()
    with pytest.raises(SimulatedInProduction), TestClient(app):
        pass
    # the real ones: no problem (checked by name only, nothing is called)
    for var, name in (
        ("GOOGLE_OAUTH_PROVIDER", "google"),
        ("STRIPE_PROVIDER", "stripe"),
        ("EMAIL_PROVIDER", "resend"),
    ):
        env.setenv(var, name)
    _clear()
    check_production(get_settings())
    _clear()


def test_simulated_doors_closed_on_the_public_site(client, env) -> None:  # noqa: F811
    assert simulation_allowed(get_settings(), "fake")
    assert not simulation_allowed(get_settings(), "google")
    google(client)
    answer = client.post(
        "/paiement/checkout", json={"offre": "plus_mensuel", "cgv": True}, headers=csrf(client)
    )
    session_id = answer.json()["url"].rsplit("/", 1)[1]
    # the same API, now told it is the public site (a .env changed under a running API)
    env.setenv("ENV", "production")
    get_settings.cache_clear()
    assert client.get(f"/paiement/simule/{session_id}", follow_redirects=False).status_code == 404
    assert balance(client)["abonne"] is False
    hint = {"age": "18", "cgu": "1", "email_simule": "admin@exemple.fr"}
    start_google = client.get("/auth/google", params=hint, follow_redirects=False)
    assert start_google.status_code in (302, 303, 307)
    from urllib.parse import parse_qs, urlsplit

    query = {k: v[0] for k, v in parse_qs(urlsplit(start_google.headers["location"]).query).items()}
    client.get("/auth/google/callback", params=query, follow_redirects=False)
    # signed in as the fake provider's account, never as the address asked
    assert client.get("/auth/moi").json().get("email") != "admin@exemple.fr"
    env.delenv("ENV")
    get_settings.cache_clear()


# --- I6: deployment, /health -------------------------------------------------------------------


def test_health_checks_the_database(env) -> None:  # noqa: F811
    _clear()
    with TestClient(app) as c:
        body = c.get("/health").json()
        assert body["status"] == "ok" and body["base"] == "ok"
    # a Postgres that does not answer (nothing listens on port 1)
    env.setenv("DATABASE_URL", "postgresql+psycopg://griboard:x@127.0.0.1:1/griboard")
    env.setenv("DB_CREATE_ALL", "false")
    _clear()
    with TestClient(app) as c:
        answer = c.get("/health")
        assert answer.status_code == 503
        assert answer.json()["status"] == "erreur" and answer.json()["base"] == "erreur"
    env.setenv("DATABASE_URL", "")
    _clear()
    with TestClient(app) as c:
        assert c.get("/health").json()["base"] == "aucune"  # accounts off: still healthy
    _clear()


def test_deploy_workflow_asks_a_precise_version() -> None:
    text = (ROOT / ".github/workflows/deploy.yml").read_text(encoding="utf-8")
    inputs = text.split("inputs:", 1)[1].split("concurrency:", 1)[0]
    assert "default:" not in inputs
    assert "^sha-[0-9a-f]{7,40}$" in text


DOCKER_STUB = r"""
import json, os, sys
state_path = os.environ["STUB_STATE"]
state = json.load(open(state_path))
args = sys.argv[1:]
reg = state["registry"]
def save():
    json.dump(state, open(state_path, "w"))
if args[:2] == ["image", "tag"]:
    if args[2] not in state["tags"]:
        sys.exit(1)
    state["tags"][args[3]] = state["tags"][args[2]]
elif args[:2] == ["image", "ls"]:
    print("\n".join(state["tags"]))
elif args[:2] == ["image", "rm"]:
    for name in args[2:]:
        state["tags"].pop(name, None)
elif args[0] == "compose":
    rest = args[1:]
    while rest and rest[0] in ("--project-directory", "-f"):
        rest = rest[2:]
    version = os.environ.get("GRIBOARD_VERSION", "")
    if rest[0] == "pull":
        image = state["pulls"].pop(0)
        for s in ("api", "web"):
            state["tags"][f"{reg}/griboard-{s}:{version}"] = image
    elif rest[:2] == ["up", "-d"] and "api" in rest:
        state["running"] = state["tags"].get(f"{reg}/griboard-api:{version}")
save()
"""

CURL_STUB = r"""
import json, os, sys
state = json.load(open(os.environ["STUB_STATE"]))
running = state.get("running") or ""
if not running or running.startswith("broken"):
    sys.exit(22)
print('{"status":"ok","base":"ok"}')
"""


@pytest.mark.skipif(os.name == "nt" or not shutil.which("bash"), reason="bash (the VPS)")
def test_deploying_the_same_tag_again_keeps_the_rollback(tmp_path) -> None:
    """I6: `main` deployed twice: prev == new, the old images lost their tag and the rollback was
    skipped. The images in service are now kept under `precedente` before the pull."""
    work, bin_dir = tmp_path / "srv", tmp_path / "bin"
    (work / "scripts").mkdir(parents=True)
    bin_dir.mkdir()
    for name in ("deploie.sh", "commun.sh"):
        shutil.copy(ROOT / "deploiement/scripts" / name, work / "scripts" / name)
    (work / "scripts/sauvegarde.sh").write_text("#!/usr/bin/env bash\nexit 0\n")
    for name, body in (("docker", DOCKER_STUB), ("curl", CURL_STUB)):
        (bin_dir / name).write_text(f"#!{sys.executable}\n{body}")
    (bin_dir / "sleep").write_text("#!/usr/bin/env bash\nexit 0\n")
    for path in [*bin_dir.iterdir(), *(work / "scripts").iterdir()]:
        path.chmod(0o755)
    (work / ".env").write_text("POSTGRES_PASSWORD=x\nGRIBOARD_REGISTRY=reg.test/x\n")
    state = tmp_path / "state.json"
    state.write_text(
        json.dumps({"registry": "reg.test/x", "tags": {}, "pulls": ["good-1", "broken-2"]})
    )
    environ = {
        **os.environ,
        "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}",
        "GRIBOARD_DIR": str(work),
        "STUB_STATE": str(state),
        "HEALTH_TRIES": "1",
    }
    environ.pop("GRIBOARD_VERSION", None)

    def deploy(version: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            ["bash", str(work / "scripts/deploie.sh"), version],
            env=environ,
            capture_output=True,
            text=True,
            timeout=60,
        )

    first = deploy("sha-aaaaaaa")
    assert first.returncode == 0, first.stdout + first.stderr
    again = deploy("sha-aaaaaaa")  # its new pull is broken
    assert again.returncode == 1
    assert "rollback ok: sha-aaaaaaa" in again.stdout, again.stdout + again.stderr
    found = json.loads(state.read_text())
    assert found["running"] == "good-1"
    assert found["tags"]["reg.test/x/griboard-api:sha-aaaaaaa"] == "good-1"
    assert re.search(r"^GRIBOARD_VERSION=sha-aaaaaaa$", (work / ".env").read_text(), re.M)


# --- C2: the minutes debited by the server -----------------------------------------------------


def test_lessons_without_any_report_still_cost_minutes(client) -> None:  # noqa: F811
    """C2: 0.5 min left, lessons started and never reported: before, 6 starts in a row."""
    google(client)
    edit_student(client, offered_min=0.5, week_key=temps.week_key(now()), week_used=20.0)
    first = start(client)
    assert first.status_code == 200, first.text
    # the start's minimum is taken by the server: the balance is used up
    assert balance(client)["minutes"] == 0
    assert me(client).offered_min == 0 and me(client).week_used == pytest.approx(20.5)
    second = start(client)
    assert second.status_code == 402 and second.json()["code"] == "solde"


def test_reports_and_server_time_are_counted_once(client) -> None:  # noqa: F811
    google(client)  # 30 min offered
    lesson = lesson_id(start(client))
    assert balance(client)["minutes"] == pytest.approx(29.0)  # TEMPS_DEPART_MIN
    # the browser's first half-minute: within the start's minimum, nothing more
    run(client, lambda db: _age(db, lesson, 60))
    sent = client.post(
        f"/temps/lecon/{lesson}",
        json={"morceaux": [{"ms": 30_000, "vitesse": 1, "etat": "actif"}]},
        headers=csrf(client),
    )
    assert sent.json()["compte"] == pytest.approx(0.5)
    assert balance(client)["minutes"] == pytest.approx(29.0)
    # then the reports stop (blocked); the server serves its steps: each gap counts, 2 min at
    # most (a long pause is not counted)
    temps_routes._SERVED[lesson] = (0.0, 0.0, 0.0)
    client.portal.call(temps_routes.served, lesson, lambda: 100.0)
    client.portal.call(temps_routes.served, lesson, lambda: 100.0 + 20 * 60)  # 20 min later
    client.portal.call(drain)
    served = (100 + temps.SERVED_GAP_S) / 60  # 3.67 min served
    assert balance(client)["minutes"] == pytest.approx(30 - served, abs=0.05)

    # the browser reports again: only what goes beyond what was taken
    assert run(client, lambda db: _age(db, lesson, 5 * 60)) == pytest.approx(served, abs=0.01)
    client.post(
        f"/temps/lecon/{lesson}",
        json={"morceaux": [{"ms": 4 * 60_000, "vitesse": 1, "etat": "actif"}]},
        headers=csrf(client),
    )
    assert balance(client)["minutes"] == pytest.approx(30 - 4.5, abs=0.05)


async def _age(db, lesson: str, seconds: float) -> float:
    """The last report of `lesson` was `seconds` ago; what it already took."""
    from app.accounts.models import LessonUsage

    row = await db.get(LessonUsage, lesson)
    row.last_event_at = now() - timedelta(seconds=seconds)
    return row.debited


def test_a_refused_request_costs_nothing(client) -> None:  # noqa: F811
    google(client)
    assert client.post("/generation/fil", json={"statement": " "}).status_code == 422
    assert balance(client)["minutes"] == 30


# --- I1: the database out of reach at the start -------------------------------------------------


def test_journal_breaker_no_longer_opens_the_starts(env) -> None:  # noqa: F811
    """I1: a failed write of the costs set the database aside; any `gb_session` then started a
    lesson without a read of the account."""
    env.setenv("TEMPS_SANS_COMPTE_MIN", "0")  # B0e: no lesson without an account
    _clear()
    with TestClient(app, base_url="https://testserver") as c:
        c.get("/auth/moi")
        _journal_down_start(c)
    _clear()


def _journal_down_start(c: TestClient) -> None:
    GUARD.failed(RuntimeError("a journal write failed"))
    try:
        c.cookies.set("gb_session", "made-up")
        answer = start(c)
        assert answer.status_code == 401 and answer.json()["code"] == "compte"
    finally:
        GUARD.reset()


def test_database_down_refuses_the_start(client, monkeypatch) -> None:  # noqa: F811
    google(client)

    async def down(*_args, **_kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(temps_routes, "_who_may_start", down)
    try:
        answer = start(client)
        assert answer.status_code == 503 and answer.json()["code"] == "base"
        assert not temps_routes.START_GUARD.available()  # then refused without trying
        assert start(client).json()["code"] == "base"
    finally:
        temps_routes.START_GUARD.reset()


def test_database_down_after_a_slow_start_stops_the_lesson(client, monkeypatch) -> None:  # noqa: F811
    google(client)

    async def down(*_args, **_kwargs):
        raise OSError("connection refused")

    monkeypatch.setattr(temps_routes, "START_DB_WAIT_S", 0.0)  # every read is « too slow »
    monkeypatch.setattr(temps_routes, "_who_may_start", down)
    try:
        answer = start(client)
        assert answer.status_code == 200 and '"controle": "differe"' in answer.text
        lesson = lesson_id(answer)
        for _ in range(50):
            state = client.get(f"/temps/lecon/{lesson}/controle").json()
            if state["pret"]:
                break
            time.sleep(0.05)
        assert state["arret"]["code"] == "base"
    finally:
        temps_routes.START_GUARD.reset()


# --- I2: one subscription per account -----------------------------------------------------------


def checkout(c: TestClient, offer: str):
    return c.post("/paiement/checkout", json={"offre": offer, "cgv": True}, headers=csrf(c))


def test_two_checkouts_open_only_the_last_can_be_paid(client) -> None:  # noqa: F811
    google(client)
    first = checkout(client, "plus_mensuel").json()["url"].rsplit("/", 1)[1]
    second = checkout(client, "plus_annuel").json()["url"].rsplit("/", 1)[1]
    assert fake().sessions[first].expired and not fake().sessions[second].expired
    client.get(f"/paiement/simule/{first}", follow_redirects=False)  # the old tab: nothing
    assert fake().subscriptions == {}
    client.get(f"/paiement/simule/{second}", follow_redirects=False)
    assert len(fake().subscriptions) == 1 and me(client).plan == "plus_annuel"


def test_checkout_refused_while_stripe_holds_a_subscription(client) -> None:  # noqa: F811
    """A payment failing: the offer ended on the site, the subscription still retried."""
    student = subscribed(client)
    fake().subscriptions[student.stripe_subscription_id]["status"] = "past_due"
    edit_student(client, plan_ends_at=now() - timedelta(days=3), payment_failed_at=now())
    assert balance(client)["abonne"] is False
    answer = checkout(client, "plus_mensuel")
    assert answer.status_code == 409 and answer.json()["code"] == "abonne"
    assert checkout(client, "pass").status_code == 409


def test_a_second_subscription_is_canceled_and_refunded(client) -> None:  # noqa: F811
    student = subscribed(client)
    kept = student.stripe_subscription_id
    plans = client.portal.call(fake().prices)
    at = int(time.time())
    meta = {"student_id": student.id, "plan": "plus_annuel"}
    fake().subscriptions["sub_extra"] = fake_subscription(
        "sub_extra", student.stripe_customer_id, plans["plus_annuel"], meta, at, at + 365 * 86400
    )
    invoice = fake_invoice(
        "sub_extra", student.stripe_customer_id, plans["plus_annuel"], at, at + 365 * 86400
    )
    answer = post_event(client, event("invoice.paid", invoice, at))
    assert answer.json()["resultat"] == "doublon"
    assert fake().subscriptions["sub_extra"]["status"] == "canceled"
    assert fake().refunds == [invoice["payment_intent"]]
    after = me(client)
    assert after.stripe_subscription_id == kept and after.plan == "plus_mensuel"
    # the refund made here comes back as an event: the account's offer is not touched
    charge = {
        "amount": 9999,
        "amount_refunded": 9999,
        "customer": student.stripe_customer_id,
        "payment_intent": invoice["payment_intent"],
        "created": at,
    }
    refunded = post_event(client, event("charge.refunded", charge, at, {"amount_refunded": 0}))
    assert refunded.json()["resultat"] == "doublon"
    assert balance(client)["abonne"] is True


def test_a_pass_paid_during_an_annual_plan_adds_its_minutes(client) -> None:  # noqa: F811
    student = subscribed(client, "plus_annuel")
    ends = me(client).plan_ends_at
    session = {
        "id": "cs_old",
        "mode": "payment",
        "customer": student.stripe_customer_id,
        "payment_status": "paid",
        "metadata": {"student_id": student.id, "plan": "pass"},
    }
    answer = post_event(client, event("checkout.session.completed", session, int(time.time())))
    assert answer.json()["resultat"] == "pass_ajoute"
    after = me(client)
    assert after.plan == "plus_annuel" and after.plan_ends_at == ends
    assert balance(client)["minutes"] == grille()["plus_annuel"].minutes + grille()["pass"].minutes


def test_erasing_cancels_every_subscription(client) -> None:  # noqa: F811
    student = subscribed(client)
    plans = client.portal.call(fake().prices)
    fake().subscriptions["sub_extra"] = fake_subscription(
        "sub_extra", student.stripe_customer_id, plans["plus_mensuel"], {}, 0, 1
    )
    erased = client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))
    assert erased.status_code == 200
    statuses = {k: v["status"] for k, v in fake().subscriptions.items()}
    assert statuses == {student.stripe_subscription_id: "canceled", "sub_extra": "canceled"}


# --- I3: refunds, grace period -------------------------------------------------------------------


def refund(c: TestClient, student, amount: int, part: int, created: int):
    charge = {
        "amount": amount,
        "amount_refunded": part,
        "customer": student.stripe_customer_id,
        "payment_intent": "pi_x",
        "created": created,
    }
    return post_event(c, event("charge.refunded", charge, int(time.time()), {"amount_refunded": 0}))


def test_any_refund_ends_the_offer_and_the_subscription(client) -> None:  # noqa: F811
    student = subscribed(client)
    answer = refund(client, student, 1499, 100, int(time.time()))  # partial
    assert answer.json()["resultat"] == "rembourse"
    assert fake().subscriptions[student.stripe_subscription_id]["status"] == "canceled"
    after = me(client)
    assert after.stripe_subscription_id is None
    assert balance(client)["abonne"] is False  # now, without a grace period


def test_refund_of_an_older_payment_keeps_the_current_period(client) -> None:  # noqa: F811
    student = subscribed(client)
    edit_student(client, plan_started_at=now() - timedelta(days=40), period_used=100.0)
    month_ago = int((now() - timedelta(days=38)).timestamp())
    answer = refund(client, student, 1499, 1499, month_ago)
    assert answer.json()["resultat"] == "ancien"
    assert balance(client)["abonne"] is True
    assert fake().subscriptions[student.stripe_subscription_id]["status"] == "active"


def test_grace_period_while_the_renewal_is_paid(client) -> None:  # noqa: F811
    student = subscribed(client)
    full = grille()["plus_mensuel"].minutes
    edit_student(client, plan_ends_at=now() - timedelta(hours=1), period_used=full - 20.0)
    body = balance(client)
    assert body["abonne"] is True and body["minutes"] == 20  # the period paid goes on
    # the renewal arrives: a new month
    start_ts = int(aware(me(client).plan_ends_at).timestamp())
    plans = client.portal.call(fake().prices)
    invoice = fake_invoice(
        student.stripe_subscription_id,
        student.stripe_customer_id,
        plans["plus_mensuel"],
        start_ts,
        start_ts + 30 * 86400,
        "subscription_cycle",
    )
    post_event(client, event("invoice.paid", invoice, int(time.time())))
    assert balance(client)["minutes"] == full
    # more than 24 h without a payment: back to the free offer
    edit_student(client, plan_ends_at=now() - timedelta(hours=25))
    assert balance(client)["abonne"] is False


def test_no_grace_after_a_failed_payment(client) -> None:  # noqa: F811
    student = subscribed(client)
    edit_student(client, plan_ends_at=now() - timedelta(hours=1))
    assert balance(client)["abonne"] is True
    failed = {
        "id": "in_x",
        "customer": student.stripe_customer_id,
        "parent": {"subscription_details": {"subscription": student.stripe_subscription_id}},
    }
    post_event(client, event("invoice.payment_failed", failed, int(time.time())))
    assert balance(client)["abonne"] is False
