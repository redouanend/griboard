"""B0g (DECISIONS 10/12 00 h 50): skipping steps does not save minutes. Each step shown, played
or skipped, counts at least its normal duration at 1x; a lesson costs max(its real active time,
the sum of the normal durations of its steps shown), written by the server. Everything
simulated: no model, no voice, no Stripe."""

from types import SimpleNamespace

import pytest

from app.accounts.models import LessonUsage
from app.db import drain
from app.routes import generation
from app.routes import temps as temps_routes
from tests.test_b0b_temps import csrf, google, run
from tests.test_b0c_paiement import (  # noqa: F401 (the fixtures)
    balance,
    client,
    env,
    fake,
)
from tests.test_b0f_corrections import _age, lesson_id, start


def _report(c, lesson: str, ms: int) -> None:
    sent = c.post(
        f"/temps/lecon/{lesson}",
        json={"morceaux": [{"ms": ms, "vitesse": 2, "etat": "actif"}]},
        headers=csrf(c),
    )
    assert sent.status_code == 200, sent.text


def test_skipped_steps_count_their_normal_duration(client) -> None:  # noqa: F811
    google(client)  # 30 min offered
    lesson = lesson_id(start(client))
    assert balance(client)["minutes"] == pytest.approx(29.0)  # TEMPS_DEPART_MIN
    # the student skips three steps of 3, 4 and 2 min (their voice at 1x) in a few seconds:
    # 30 s of real time at 2x reported, but the steps shown count 9 min
    run(client, lambda db: _age(db, lesson, 60))
    _report(client, lesson, 30_000)
    assert balance(client)["minutes"] == pytest.approx(29.0)
    for step, seconds in (("e1", 180), ("e2", 240), ("e2", 240), ("e3", 120)):
        client.portal.call(temps_routes.step_shown, lesson, step, seconds)  # e2 once only
    client.portal.call(drain)
    assert balance(client)["minutes"] == pytest.approx(30 - 9, abs=0.01)
    assert run(client, lambda db: db.get(LessonUsage, lesson)).normal_min == pytest.approx(9)

    # then the student listens: the real active time goes beyond, only the rest is taken
    run(client, lambda db: _age(db, lesson, 10 * 60))
    _report(client, lesson, 6 * 60_000)  # 6 real min at 2x = 12 min at 1x (+ 1 before)
    assert balance(client)["minutes"] == pytest.approx(30 - 13, abs=0.05)


def test_normal_duration_of_a_step_its_voice_else_its_plan() -> None:
    class Done:
        def __init__(self, value) -> None:
            self.value = value

        def done(self) -> bool:
            return True

        def cancelled(self) -> bool:
            return False

        def exception(self):
            return None

        def result(self):
            return self.value

    plan = [SimpleNamespace(id="e1", dur=45.0), SimpleNamespace(id="e2", dur=60.0)]
    session = SimpleNamespace(
        id="lecon-b0g",
        steps=[SimpleNamespace(id="e1"), SimpleNamespace(id="e2")],
        header=SimpleNamespace(plan=plan),
    )
    voice = SimpleNamespace(
        tasks={"e1": Done({"beats": [{"duration": 12.5}, None, {"duration": 20.0}]})}
    )
    generation._VOICE["lecon-b0g"] = voice
    try:
        assert generation._normal_seconds(session, "e1") == pytest.approx(32.5)  # its voice
        assert generation._normal_seconds(session, "e2") == pytest.approx(60.0)  # its plan
        assert generation._normal_seconds(session, "e9") == 0.0  # not a step of the lesson
    finally:
        generation._VOICE.pop("lecon-b0g", None)


def test_a_step_shown_twice_or_without_duration_counts_once() -> None:
    temps_routes._SHOWN.pop("x-b0g", None)
    assert temps_routes.step_shown("x-b0g", "e1", 0) is None
    first = temps_routes.step_shown("x-b0g", "e1", 90)
    assert temps_routes.step_shown("x-b0g", "e1", 90) is None
    assert first == pytest.approx(1.5)
    assert temps_routes.step_shown("x-b0g", "e2", 10_000) == pytest.approx(1.5 + 10)  # 600 s
    temps_routes._SHOWN.pop("x-b0g", None)


# --- B0g (DECISIONS 10/12 01 h 05): a lesson left open on a step -----------------------------

MIN = 60_000


def test_waiting_on_a_step_without_action_counts_two_minutes_at_most() -> None:
    from app.accounts import temps

    # the step plays 3 min, then the lesson waits 20 min: 3 + 2 counted
    pieces = [
        {"ms": 3 * MIN, "vitesse": 1, "etat": "actif"},
        {"ms": 20 * MIN, "vitesse": 1, "etat": "attente"},
    ]
    total, _, idle = temps.counted(pieces, 23 * MIN, 0, 0)
    assert total == pytest.approx(5 * MIN) and idle >= 2 * MIN
    # the streak goes on over the next report: nothing more while nobody acts
    more, _, idle = temps.counted([{"ms": 5 * MIN, "etat": "attente"}], 5 * MIN, 0, idle)
    assert more == 0
    # an action of the student (a click, a word, a key, the tab shown again) starts it again
    back, _, idle = temps.counted(
        [{"ms": 5 * MIN, "vitesse": 1, "etat": "attente", "action": True}], 5 * MIN, 0, idle
    )
    assert back == pytest.approx(2 * MIN)
    # the lesson playing again starts it again too
    pieces = [{"ms": MIN, "etat": "actif"}, {"ms": 3 * MIN, "etat": "attente"}]
    total, _, _ = temps.counted(pieces, 4 * MIN, 0, idle)
    assert total == pytest.approx(3 * MIN)
    # « action » must be true itself (not a string)
    none, _, _ = temps.counted([{"ms": MIN, "etat": "attente", "action": "oui"}], MIN, 0, 10 * MIN)
    assert none == 0


def test_the_idle_streak_is_kept_by_the_server_between_reports(client) -> None:  # noqa: F811
    google(client)  # 30 min offered
    lesson = lesson_id(start(client))
    run(client, lambda db: _age(db, lesson, 10 * 60))
    _report_pieces(client, lesson, [{"ms": 9 * MIN, "vitesse": 1, "etat": "attente"}])
    assert balance(client)["minutes"] == pytest.approx(30 - 2, abs=0.05)
    run(client, lambda db: _age(db, lesson, 10 * 60))
    _report_pieces(client, lesson, [{"ms": 9 * MIN, "vitesse": 1, "etat": "attente"}])
    assert balance(client)["minutes"] == pytest.approx(30 - 2, abs=0.05)  # nothing more
    assert run(client, lambda db: db.get(LessonUsage, lesson)).idle_ms >= 2 * MIN


def _report_pieces(c, lesson: str, pieces: list[dict]) -> None:
    sent = c.post(f"/temps/lecon/{lesson}", json={"morceaux": pieces}, headers=csrf(c))
    assert sent.status_code == 200, sent.text
