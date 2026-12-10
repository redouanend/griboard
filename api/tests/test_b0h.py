"""B0h: the full /admin page (reserved, right figures on simulated data), the simulated customer
portal (feedback 27) and the grid in one place. All simulated: no call to Stripe, nor to any
model."""

import json
import time
from datetime import timedelta

import pytest
from sqlalchemy import select

from app import grille
from app.accounts.models import LessonUsage, Payment, Student, now
from app.config import Settings, get_settings
from app.generation.journal import LlmCall
from app.providers.payments import LOOKUP_KEYS, event, fake_catalogue
from tests.test_b0b_temps import (
    csrf,
    edit_student,
    env,  # noqa: F401 (the fixture)
    google,
    me,
    run,
)
from tests.test_b0c_paiement import buy, fake, post_event
from tests.test_b0c_paiement import client as paying  # noqa: F401 (the fixture)

ADMIN = "eleve@exemple.fr"  # the account of the fake Google sign-in


@pytest.fixture
def client(env, paying):  # noqa: F811
    env.setenv("ADMIN_EMAILS", f"prof@exemple.fr, {ADMIN.upper()}")
    get_settings.cache_clear()
    return paying


def _cost(c, lesson: str, dollars: float, days_ago: float = 0) -> None:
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
                created_at=now() - timedelta(days=days_ago),
            )
        )

    run(c, go)


def _lesson(c, lesson: str, student_id: str, debited: float, days_ago: float = 0) -> None:
    async def go(db):
        db.add(
            LessonUsage(
                id=lesson,
                student_id=student_id,
                started_at=now() - timedelta(days=days_ago),
                minutes=debited,
                debited=debited,
            )
        )

    run(c, go)


def _other(c) -> str:
    """A second student, written directly (the fake Google sign-in has one e-mail)."""

    async def go(db):
        other = Student(id="autre0000000000000000000000000001", email="autre@exemple.fr")
        db.add(other)
        old = now() - timedelta(days=40)  # always a previous month
        db.add(
            Payment(
                id="cs:old",
                student_id=other.id,
                plan="pass",
                kind="paiement",
                amount_cents=999,
                currency="eur",
                payment_intent="pi_old",
                created_at=old,
            )
        )
        db.add(
            Payment(
                id="re:old",
                student_id=other.id,
                plan="pass",
                kind="remboursement",
                amount_cents=-300,
                currency="eur",
                payment_intent="pi_old",
                created_at=old,
            )
        )
        return other.id

    return run(c, go)


# --- /admin: reserved ----------------------------------------------------------------------------


def test_admin_board_is_reserved(paying) -> None:  # noqa: F811
    assert paying.get("/admin/tableau").status_code == 401
    google(paying)  # an account, not in ADMIN_EMAILS
    assert paying.get("/admin/tableau").status_code == 403


def test_admin_board_figures(client) -> None:
    google(client)
    buy(client, "plus_mensuel")  # its price today (app.grille), through the webhook
    paid = grille.grille()["plus_mensuel"].facture_cents / 100
    student = me(client)
    other = _other(client)
    _lesson(client, "L1", student.id, 10.0)
    _lesson(client, "L2", student.id, 5.0, days_ago=40)
    _lesson(client, "L3", other, 20.0)
    _cost(client, "L1", 0.20)
    _cost(client, "L2", 0.10, days_ago=40)
    _cost(client, "L3", 0.30)
    _cost(client, "hors", 0.05)
    answer = client.get("/admin/tableau")
    assert answer.status_code == 200
    body = answer.json()

    ca = body["chiffre_affaires"]
    assert ca["recettes"] == {"jour": paid, "mois": paid, "total": pytest.approx(paid + 9.99)}
    assert ca["remboursements"] == {"jour": 0.0, "mois": 0.0, "total": 3.0}
    assert ca["net"]["total"] == pytest.approx(paid + 6.99)
    assert ca["par_offre"]["plus_mensuel"]["total"] == paid
    assert ca["par_offre"]["pass"]["total"] == pytest.approx(6.99)
    assert ca["par_offre"]["pass"]["mois"] == 0.0
    assert ca["paiements"] == 2
    assert body["abonnes"] == {"total": 1, "par_offre": {"plus_mensuel": 1}}

    cost = body["cout"]
    assert cost["usd"]["total"] == pytest.approx(0.65)
    assert cost["usd"]["jour"] == pytest.approx(0.55)
    assert cost["hors_lecons_usd"]["total"] == pytest.approx(0.05)
    assert cost["minutes"] == {"jour": 30.0, "mois": 30.0, "total": 35.0}
    assert cost["par_minute_usd"]["jour"] == pytest.approx(0.55 / 30, abs=1e-4)
    assert cost["par_minute_usd"]["total"] == pytest.approx(0.65 / 35, abs=1e-4)

    rows = {r["email"]: r for r in body["eleves"]}
    mine = rows[ADMIN]
    assert mine["offre"] == "plus_mensuel" and mine["offre_nom"] == "Plus mensuel"
    assert mine["fin"] is not None and mine["resiliation"] is False
    assert mine["cout_usd"] == {"jour": 0.2, "mois": 0.2, "total": 0.3}
    assert mine["minutes_total"] == 15.0 and mine["minutes_mois"] == 10.0
    assert mine["minutes_restantes"] == grille.grille()["plus_mensuel"].minutes
    assert mine["lecons"] == 2
    assert mine["ca_eur"] == paid
    fees = paid * 0.015 + 0.25
    assert mine["marge_eur"] == pytest.approx(paid - fees - paid * 0.278 - 0.30 * 0.94, abs=0.01)
    assert mine["visite"] is not None and mine["inscrit"] is not None
    theirs = rows["autre@exemple.fr"]
    assert theirs["offre"] == "gratuit" and theirs["ca_eur"] == pytest.approx(6.99)
    assert theirs["cout_usd"]["total"] == pytest.approx(0.30)


def test_payments_and_refunds_are_written_by_the_webhook(client) -> None:
    google(client)
    buy(client, "plus_mensuel")
    student = me(client)
    cents = grille.grille()["plus_mensuel"].facture_cents
    intent = fake().invoices[-1]["payment_intent"]
    charge = {
        "id": "ch_1",
        "amount": cents,
        "amount_refunded": 500,
        "customer": student.stripe_customer_id,
        "payment_intent": intent,
        "created": int(time.time()),
        "currency": "eur",
    }
    refund = event("charge.refunded", charge, int(time.time()), {"amount_refunded": 0})
    assert post_event(client, refund).json()["resultat"] == "rembourse"
    post_event(client, refund)  # replayed: written once

    async def rows(db):
        return [(p.plan, p.kind, p.amount_cents) for p in await db.scalars(select(Payment))]

    assert sorted(run(client, rows)) == [
        ("plus_mensuel", "paiement", cents),
        ("plus_mensuel", "remboursement", -500),
    ]
    # erased account: the payments stay, without the account
    client.post("/compte/effacer", json={"confirmer": True}, headers=csrf(client))

    async def owners(db):
        return {p.student_id for p in await db.scalars(select(Payment))}

    assert run(client, owners) == {None}


def test_pass_payment_is_written(client) -> None:
    google(client)
    buy(client, "pass")

    async def rows(db):
        return [(p.plan, p.amount_cents) for p in await db.scalars(select(Payment))]

    assert run(client, rows) == [("pass", 999)]


# --- the simulated portal (feedback 27) ----------------------------------------------------------


def _portal_path(c) -> str:
    url = c.post("/paiement/portail", json={"suite": "/compte"}, headers=csrf(c)).json()["url"]
    assert url.startswith("https://griboard.test/api/paiement/portail-simule/bps_fake")
    return url.removeprefix("https://griboard.test/api")


def test_simulated_portal_cancel_and_reactivate(client) -> None:
    google(client)
    buy(client, "plus_mensuel")
    path = _portal_path(client)
    page = client.get(path)
    assert page.status_code == 200 and "simulé" in page.text
    assert "se renouvelle" in page.text and "12,99 €" in page.text  # the simulated bill
    assert "https://griboard.test/compte" in page.text  # back to the site
    done = client.post(f"{path}/resilier", follow_redirects=False)
    assert done.status_code == 303
    assert me(client).cancel_at_period_end is True
    assert "prend fin le" in client.get(path).text
    row = next(r for r in client.get("/admin/tableau").json()["eleves"] if r["email"] == ADMIN)
    assert row["resiliation"] is True and row["offre"] == "plus_mensuel"  # the period paid goes on
    assert client.get("/temps").json()["abonne"] is True
    client.post(f"{path}/reactiver", follow_redirects=False)
    assert me(client).cancel_at_period_end is False
    assert "se renouvelle" in client.get(path).text
    # nothing else: an unknown action or portal
    assert client.post(f"{path}/rembourser", follow_redirects=False).status_code == 404
    assert client.get("/paiement/portail-simule/bps_fakenope").status_code == 404


def test_simulated_portal_closed_on_the_public_site(client, env) -> None:  # noqa: F811
    google(client)
    buy(client, "plus_mensuel")
    path = _portal_path(client)
    env.setenv("ENV", "production")
    get_settings.cache_clear()
    assert client.get(path).status_code == 404
    assert client.post(f"{path}/resilier", follow_redirects=False).status_code == 404
    env.delenv("ENV")
    get_settings.cache_clear()
    assert me(client).cancel_at_period_end is False


def test_real_portal_update_event(client) -> None:
    """The real portal's `customer.subscription.updated`, sent by Stripe."""
    google(client)
    buy(client, "plus_mensuel")
    student = me(client)
    sub = dict(fake().subscriptions[student.stripe_subscription_id], cancel_at_period_end=True)
    answer = post_event(client, event("customer.subscription.updated", sub, int(time.time())))
    assert answer.json()["resultat"] == "resiliation_prevue"
    other = dict(sub, id="sub_other")
    answer = post_event(client, event("customer.subscription.updated", other, int(time.time())))
    assert answer.json()["resultat"] == "ignore"


# --- the grid ------------------------------------------------------------------------------------


def test_grid_has_three_offers_in_three_periods_and_the_pass() -> None:
    # T1 (DECISIONS 10/12 3 h 30): the values are read in app.grille, never written here
    g = grille.grille("")
    assert set(g) == {f"{o}_{p}" for o in grille.OFFRES for p in grille.PERIODES} | {"pass"}
    assert "etudiant" not in g and len(grille.SUBSCRIPTIONS) == 9
    assert list(grille.ORDER) == [*grille.SUBSCRIPTIONS, "pass"]
    for offre in grille.OFFRES:
        periods = [g[f"{offre}_{p}"] for p in grille.PERIODES]
        assert [o.mois for o in periods] == [1, 3, 12]
        assert len({o.minutes for o in periods}) == 1  # the minutes per month never change
        assert all(o.facture_cents == o.cents * o.mois for o in periods)
        # longer: cheaper per month
        assert periods[0].cents > periods[1].cents > periods[2].cents
        assert {o.en_avant for o in periods} == {offre == "plus"}  # Plus is framed
        assert {o.offre for o in periods} == {offre}
    minutes = [g[f"{o}_mensuel"].minutes for o in grille.OFFRES]
    assert minutes == sorted(minutes) and len(set(minutes)) == 3
    assert g["pass"].mois == 0 and g["pass"].jours > 0 and g["pass"].periode == ""
    assert grille.full_name("plus_annuel") == f"{g['plus_annuel'].nom} annuel"
    assert grille.full_name("pass") == g["pass"].nom


def test_lookup_keys_follow_offer_and_period() -> None:
    assert LOOKUP_KEYS == {
        **{f"griboard_{plan}": plan for plan in grille.SUBSCRIPTIONS},
        "griboard_pass_revision": "pass",
    }
    assert all(len(plan) <= 32 for plan in grille.ORDER)  # students.plan, payments.plan


def test_grid_setting_and_a_wrong_one() -> None:
    changed = grille.grille(json.dumps({"plus_mensuel": {"cents": 1499, "minutes": 420}}))
    assert changed["plus_mensuel"].cents == 1499 and changed["plus_mensuel"].minutes == 420
    assert changed["plus_annuel"] == grille.DEFAULT["plus_annuel"]  # the others unchanged
    for wrong in ("[1]", '{"gold": {}}', '{"plus_mensuel": {"minutes": -1}}', "{"):
        assert grille.grille(wrong) == grille.DEFAULT
    # the fake provider sells the grid
    assert fake_catalogue(json.dumps({"pass": {"facture_cents": 1499}}))["pass"].amount == 1499


def test_offers_served_to_the_site(client, env) -> None:  # noqa: F811
    body = client.get("/offres").json()
    assert [o["id"] for o in body["offres"]] == list(grille.ORDER)
    settings = get_settings()
    assert body["gratuit"] == {
        "offertes": settings.temps_offert_min,
        "semaine": settings.temps_semaine_min,
    }
    assert settings.temps_semaine_min == 10.0  # T1: DECISIONS 10/12 3 h 30
    assert body["minutes_par_lecon"] == 8.0
    env.setenv("GRILLE", '{"essentiel_annuel": {"cents": 399}}')
    get_settings.cache_clear()
    offres = client.get("/offres").json()["offres"]
    assert next(o for o in offres if o["id"] == "essentiel_annuel")["cents"] == 399


def test_web_copy_of_the_grid_is_up_to_date() -> None:
    assert grille.WEB_COPY.read_text(encoding="utf-8") == grille.web_copy(), (
        "cd api; uv run python -m app.grille --write"
    )
    # the free minutes of the site's default copy are those of the settings
    offers_ts = (grille.WEB_COPY.parent / "offers.ts").read_text(encoding="utf-8")
    defaults = Settings.model_fields
    free = (defaults["temps_offert_min"].default, defaults["temps_semaine_min"].default)
    assert f"gratuit: {{ offertes: {free[0]:g}, semaine: {free[1]:g} }}" in offers_ts


def test_subscription_minutes_fall_back_on_the_grid(client) -> None:
    google(client)
    edit_student(client, plan="intensif_trimestriel", plan_started_at=now(), plan_ends_at=None)
    minutes = grille.grille()["intensif_trimestriel"].minutes
    assert client.get("/temps").json()["minutes"] == minutes
