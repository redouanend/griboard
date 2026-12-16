"""A lesson stopped by an error of ours (Redouane, 16/12): no minute is taken after the error;
only what was shown before it is owed (never the start's minimum, nor the server's time)."""

import pytest

from app.accounts import temps
from app.db import drain
from app.routes import temps as temps_routes
from tests.test_b0b_temps import csrf, google, run
from tests.test_b0c_paiement import balance, client, env  # noqa: F401 (the fixtures)
from tests.test_b0f_corrections import _age, lesson_id, start


def _fail(c, lesson: str) -> None:
    async def fail() -> None:
        temps_routes.failed(lesson)

    c.portal.call(fail)
    c.portal.call(drain)


def test_a_lesson_that_fails_at_its_start_costs_nothing(client) -> None:  # noqa: F811
    google(client)  # 30 min offered
    lesson = lesson_id(start(client))
    assert balance(client)["minutes"] == pytest.approx(29.0)  # the start's minimum
    _fail(client, lesson)
    assert balance(client)["minutes"] == pytest.approx(30.0)


def test_only_what_was_shown_before_the_error_is_owed(client) -> None:  # noqa: F811
    google(client)
    lesson = lesson_id(start(client))
    run(client, lambda db: _age(db, lesson, 60))
    client.post(
        f"/temps/lecon/{lesson}",
        json={"morceaux": [{"ms": 30_000, "vitesse": 1, "etat": "actif"}]},
        headers=csrf(client),
    )
    _fail(client, lesson)
    assert balance(client)["minutes"] == pytest.approx(29.5)


def test_the_server_time_after_the_error_is_not_taken(client) -> None:  # noqa: F811
    google(client)
    lesson = lesson_id(start(client))
    temps_routes._SERVED[lesson] = (0.0, 0.0, 0.0)
    _fail(client, lesson)
    # the server would have counted 3 min more: the lesson is no longer served
    assert client.portal.call(temps_routes.served, lesson, lambda: 180.0) is None
    client.portal.call(drain)
    assert balance(client)["minutes"] == pytest.approx(30.0)


def test_credit_gives_the_week_back_first(env) -> None:  # noqa: F811
    from app.accounts.models import Student, now

    moment = now()
    student = Student(id="x", email="x@exemple.fr", offered_min=0.0)
    student.week_key, student.week_used = temps.week_key(moment), 4.0
    temps._credit(student, 6.0, moment)
    assert student.week_used == 0.0 and student.offered_min == pytest.approx(2.0)


def test_the_admin_gives_minutes_back(env, client) -> None:  # noqa: F811
    from app.config import get_settings

    google(client)  # eleve@exemple.fr, 30 min offered
    lesson_id(start(client))
    assert balance(client)["minutes"] == pytest.approx(29.0)
    url, body = "/admin/minutes", {"email": "ELEVE@exemple.fr", "minutes": 1}
    assert client.post(url, json=body, headers=csrf(client)).status_code == 403
    env.setenv("ADMIN_EMAILS", "eleve@exemple.fr")
    get_settings.cache_clear()
    assert client.post(url, json=body).status_code == 403  # no CSRF header
    given = client.post(url, json=body, headers=csrf(client))
    assert given.status_code == 200, given.text
    assert balance(client)["minutes"] == pytest.approx(30.0)
    unknown = {"email": "personne@exemple.fr", "minutes": 1}
    assert client.post(url, json=unknown, headers=csrf(client)).status_code == 404
