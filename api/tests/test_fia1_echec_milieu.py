"""FIA1: a lesson already started that stops by an error of ours (Redouane, 16/12: « en cas
d'échec, aucune minute ne doit être enlevée après le moment de l'erreur »). One test per path:
the next step (POST …/suite/flux: a failed step, a bug, a refused request), a mini-step
(GET …/intervention/etape), a new plan (…/plan/retour, …/entrainement, …/correction), a stop
seen by the browser (…/incident). What was shown before the error stays owed; a step written
again lets the lesson go on (counted from then). Everything simulated: no model, no voice."""

import asyncio
import json
from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.accounts.models import now
from app.db import drain
from app.generation.fil_base import FilError, FilRequestError
from app.routes import generation as routes
from app.routes import temps as temps_routes
from tests.test_b0b_temps import csrf, google, run
from tests.test_b0c_paiement import balance, client, env  # noqa: F401 (the fixtures)
from tests.test_b0f_corrections import _age, lesson_id, start

PLAY = {"morceaux": [{"ms": 120_000, "vitesse": 1, "etat": "actif"}]}


def _report(c, lesson: str, body=PLAY):
    return c.post(f"/temps/lecon/{lesson}", json=body, headers=csrf(c))


def _played(c, minutes: float = 2.0) -> str:
    """A lesson started, `minutes` played (reported), and 3 min served by the server."""
    google(c)  # 30 min offered
    lesson = lesson_id(start(c))
    run(c, lambda db: _age(db, lesson, minutes * 60))
    _report(c, lesson, {"morceaux": [{"ms": minutes * 60_000, "vitesse": 1, "etat": "actif"}]})
    temps_routes._SERVED[lesson] = (0.0, 0.0, 0.0)
    c.portal.call(temps_routes.served, lesson, lambda: 100.0)
    c.portal.call(temps_routes.served, lesson, lambda: 180.0)  # 3 min served in all
    c.portal.call(drain)
    assert balance(c)["minutes"] == pytest.approx(27.0, abs=0.05)  # the server's 3 min
    return lesson


def _fail(c, lesson: str) -> None:
    async def fail() -> None:
        temps_routes.failed(lesson)

    c.portal.call(fail)


def _generator(lesson: str):
    return routes._FIL[lesson][1]


def _next(c, lesson: str) -> dict:
    out = c.post(f"/generation/fil/{lesson}/suite/flux", json={"after": "e1"})
    assert out.status_code == 200, out.text
    lines = [json.loads(x) for x in out.text.splitlines() if x.strip()]
    c.portal.call(drain)
    return lines[-1]


def _stopped_after_error(c, lesson: str) -> None:
    """Only what was shown (2 min reported) is owed; the browser's time after it, nothing."""
    assert temps_routes.stopped_by_error(lesson)
    assert balance(c)["minutes"] == pytest.approx(28.0, abs=0.05)
    run(c, lambda db: _age(db, lesson, 60))  # a report 1 min later, all of it after the error
    temps_routes._FAILED[lesson] = now() - timedelta(seconds=60)
    assert _report(c, lesson).json()["compte"] == 0
    assert balance(c)["minutes"] == pytest.approx(28.0, abs=0.05)


@pytest.mark.parametrize(
    "error", [FilError("plus de modèle"), RuntimeError("bug"), FilRequestError("inconnue")]
)
def test_a_step_that_cannot_be_written_stops_the_minutes(client, monkeypatch, error) -> None:  # noqa: F811
    lesson = _played(client)

    async def broken(*_a, **_k):
        raise error

    monkeypatch.setattr(_generator(lesson), "next_step", broken)
    assert _next(client, lesson)["type"] == "error"
    _stopped_after_error(client, lesson)


def test_the_step_written_again_lets_the_lesson_go_on(client, monkeypatch) -> None:  # noqa: F811
    lesson = _played(client)
    calls: list[int] = []

    async def once_broken(*_a, **_k):
        calls.append(1)
        if len(calls) == 1:
            raise FilError("surcharge")
        return {"type": "last", "after": "e1"}

    monkeypatch.setattr(_generator(lesson), "next_step", once_broken)
    assert _next(client, lesson)["type"] == "error"
    assert temps_routes.stopped_by_error(lesson)
    assert _next(client, lesson)["type"] == "last"  # « Réessayer la suite »
    assert not temps_routes.stopped_by_error(lesson)
    assert lesson in temps_routes._SERVED  # the server counts again, from now
    # the reports count again, from the moment it went on (never the time it was stopped)
    before = balance(client)["minutes"]
    sent = _report(client, lesson, {"morceaux": [{"ms": 600_000, "vitesse": 1, "etat": "actif"}]})
    assert sent.json()["compte"] < 0.2  # 10 min claimed, a few seconds since it went on
    assert balance(client)["minutes"] == pytest.approx(before, abs=0.2)


def test_the_report_flushed_at_the_error_counts_only_the_time_before_it(client) -> None:  # noqa: F811
    lesson = _played(client)
    run(client, lambda db: _age(db, lesson, 90))  # the last report 90 s ago
    _fail(client, lesson)
    temps_routes._FAILED[lesson] = now() - timedelta(seconds=60)  # the error 60 s ago
    client.portal.call(drain)
    out = _report(client, lesson, {"morceaux": [{"ms": 90_000, "vitesse": 1, "etat": "actif"}]})
    assert out.json()["compte"] == pytest.approx(0.5, abs=0.01)  # 30 s before the error
    assert _report(client, lesson).json()["compte"] == 0  # and nothing after


def _mini(lesson: str, work) -> None:
    async def put() -> None:
        routes._MINIS[lesson] = asyncio.ensure_future(work())

    return put


@pytest.mark.parametrize("error", [RuntimeError("bug"), FilRequestError("refusée")])
def test_a_mini_step_that_fails_stops_the_minutes(client, error) -> None:  # noqa: F811
    lesson = _played(client)

    async def broken():
        raise error

    client.portal.call(_mini(lesson, broken))
    out = client.get(f"/generation/fil/{lesson}/intervention/etape")
    assert out.status_code == 200 and out.json()["type"] == "error"
    client.portal.call(drain)
    _stopped_after_error(client, lesson)


def test_a_mini_step_written_lets_a_stopped_lesson_go_on(client) -> None:  # noqa: F811
    lesson = _played(client)
    _fail(client, lesson)

    async def written():
        return {"type": "stale_mini"}

    client.portal.call(_mini(lesson, written))
    assert client.get(f"/generation/fil/{lesson}/intervention/etape").status_code == 200
    client.portal.call(drain)
    assert not temps_routes.stopped_by_error(lesson)


@pytest.mark.parametrize(
    ("route", "method", "body"),
    [
        ("plan/retour", "replan", {"after": "e1", "titres": ["A"]}),
        ("entrainement", "practice", {"after": "e1"}),
        ("correction", "correction", {"after": "e1"}),
    ],
)
def test_a_new_plan_that_fails_stops_the_minutes(client, monkeypatch, route, method, body) -> None:  # noqa: F811
    lesson = _played(client)
    session = routes._FIL[lesson][0]
    if session.header is None:  # its plan not written yet: as if it were
        monkeypatch.setattr(session, "header", SimpleNamespace(plan=[]))

    async def broken(*_a, **_k):
        raise RuntimeError("bug")

    monkeypatch.setattr(_generator(lesson), method, broken)
    out = client.post(f"/generation/fil/{lesson}/{route}", json=body)
    assert out.status_code == 500
    client.portal.call(drain)
    _stopped_after_error(client, lesson)


@pytest.mark.parametrize("kind", ["echec", "preparation", "delai"])
def test_the_card_seen_by_the_browser_stops_the_minutes(client, kind) -> None:  # noqa: F811
    lesson = _played(client)
    body = {"kind": kind, "reason": "suite absente", "step": "e2"}
    assert client.post(f"/generation/fil/{lesson}/incident", json=body).status_code == 204
    client.portal.call(drain)
    _stopped_after_error(client, lesson)


def test_a_retry_or_a_freeze_does_not_stop_the_minutes(client) -> None:  # noqa: F811
    lesson = _played(client)
    for kind in ("relance", "gel"):
        body = {"kind": kind, "reason": "x", "step": ""}
        assert client.post(f"/generation/fil/{lesson}/incident", json=body).status_code == 204
    assert not temps_routes.stopped_by_error(lesson)
    # an unknown lesson is never marked
    body = {"kind": "echec", "reason": "x", "step": ""}
    client.post("/generation/fil/inconnue/incident", json=body)
    assert not temps_routes.stopped_by_error("inconnue")


def test_a_wrong_answer_of_the_student_is_no_error(client) -> None:  # noqa: F811
    """The student's mistakes never stop the minutes: only `error` answers of ours do."""
    lesson = _played(client)
    routes._counted_again(lesson, {"type": "intervention", "verdict": "faux"})
    routes._counted_again(lesson, {"type": "stale"})
    assert not temps_routes.stopped_by_error(lesson)
