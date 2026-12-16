"""P2: what the window of the time pill says (the weekly rule, the renewal), from GET /temps."""

from datetime import UTC, datetime, timedelta

from app.accounts import temps
from app.accounts.models import Student
from app.config import Settings
from app.grille import grille
from tests.test_b0b_temps import client, env, google  # noqa: F401  (fixtures)


def _student(**values) -> Student:
    base = {
        "offered_min": 0.0,
        "week_key": "",
        "week_used": 0.0,
        "period_key": "",
        "period_used": 0.0,
    }
    return Student(id="s", email="e@x.fr", declared_age=16, **(base | values))


def test_free_minutes_come_back_next_monday_paris() -> None:
    settings = Settings()
    s = _student(offered_min=0.0)
    # Wednesday 16/12/2026: next Monday is the 21st
    out = temps.refill(s, settings, datetime(2026, 12, 16, 12, tzinfo=UTC))
    assert out == {
        "minutes_periode": settings.temps_semaine_min,
        "recharge": "2026-12-21",
        "fin": None,
    }
    # Sunday 20/12 23 h 30 in Paris is already Monday 21 there: the week after
    late = temps.refill(s, settings, datetime(2026, 12, 20, 23, 30, tzinfo=UTC))
    assert late["recharge"] == "2026-12-28"


def test_subscription_minutes_and_renewal() -> None:
    settings = Settings()
    start = datetime(2026, 1, 31, 9, tzinfo=UTC)
    ends = datetime(2027, 1, 31, 9, tzinfo=UTC)
    s = _student(plan="plus_annuel", plan_started_at=start, plan_ends_at=ends)
    out = temps.refill(s, settings, datetime(2026, 2, 20, tzinfo=UTC))
    assert out["minutes_periode"] == grille()["plus_annuel"].minutes
    assert out["recharge"] == "2026-02-28"  # the monthly anniversary (31st held to month's end)
    assert out["fin"] == "2027-01-31"


def test_pass_has_an_end_and_no_refill() -> None:
    settings = Settings()
    start = datetime(2026, 12, 10, 9, tzinfo=UTC)
    p = _student(plan="pass", plan_started_at=start)
    out = temps.refill(p, settings, start + timedelta(days=2))
    assert out["recharge"] is None and out["fin"] == "2026-12-17"


def test_route_gives_the_rule(client) -> None:  # noqa: F811
    body = client.get("/temps").json()
    assert body["semaine"] == 10.0 and "recharge" not in body  # without an account
    google(client)
    body = client.get("/temps").json()
    assert body["semaine"] == 10.0 and body["minutes_periode"] == 10.0
    assert body["recharge"] and body["fin"] is None
