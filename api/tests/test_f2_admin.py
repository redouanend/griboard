"""F2: the starts refused counted on /admin (`suivi`, today and the last 7 days), read from the
journal of the calls. R26: the time lost is no longer estimated from the calls (exact times:
`start_delays`, test_r26_suivis.py): none kept here, none shown."""

from datetime import timedelta

from app.accounts.models import now
from app.generation.journal import LlmCall
from tests.test_b0b_temps import env, google, run  # noqa: F401 (the fixture)
from tests.test_b0h import client, paying  # noqa: F401 (the fixtures)


def test_admin_counts_the_starts_refused_and_the_time_lost(client) -> None:  # noqa: F811
    google(client)

    async def go(db):
        rows = [
            # L1: refused header, a header call, then step 1 and one repair of it
            ("L1", "debut", "", "invalide", 5.3, 0),
            ("L1", "debut:entete", "", "invalide", 4.0, 0),
            ("L1", "debut:nouvelle_tentative", "", "valide", 9.0, 0),
            ("L1", "debut", "s1", "valide", 0.0, 0),
            ("L1", "s2", "s2", "valide", 3.0, 0),  # a later step: not the start
            # L2: a start with no refusal
            ("L2", "debut", "s1", "valide", 5.0, 0),
            # L3: refused step 1, three days ago, one repair of step 1
            ("L3", "debut", "s1", "invalide", 6.0, 3),
            ("L3", "s1:reprise_1", "s1", "valide", 2.5, 3),
            # L4: older than 7 days
            ("L4", "debut", "", "invalide", 5.0, 20),
        ]
        for lesson, attempt, step, outcome, secs, days in rows:
            db.add(
                LlmCall(
                    lesson=lesson,
                    role="scenario",
                    model="m",
                    model_id="m",
                    attempt=attempt,
                    step=step,
                    outcome=outcome,
                    total_s=secs,
                    created_at=now() - timedelta(days=days, seconds=-len(attempt)),
                )
            )

    run(client, go)
    suivi = client.get("/admin/tableau").json()["suivi"]
    day, week = suivi["jour"], suivi["semaine"]
    assert (day["departs"], day["departs_refuses"], day["part_departs_refuses"]) == (2, 1, 0.5)
    assert (week["departs"], week["departs_refuses"]) == (3, 2)
    for w in (day, week):  # R26: no exact time kept for these starts: no estimate either
        assert w["temps_perdu_departs_s"] == 0.0 and w["temps_perdu_mesures"] == 0
        assert w["temps_perdu_par_refus_s"] is None
