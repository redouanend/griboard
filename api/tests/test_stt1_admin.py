"""STT1: the minutes of audio sent to the speech recognition on /admin (`suivi`), read from the
journal of the calls (role "stt": streams and recordings)."""

from datetime import timedelta

from app.accounts.models import now
from app.generation.journal import LlmCall
from tests.test_b0b_temps import env, google, run  # noqa: F401 (the fixture)
from tests.test_b0h import client, paying  # noqa: F401 (the fixtures)


def test_admin_counts_the_minutes_sent(client) -> None:  # noqa: F811
    google(client)

    async def go(db):
        rows = [
            ("flux", 30.0, 0.001, 0),
            ("transcription", 30.0, 0.0017, 0),
            ("flux", 60, 0.002, 3),
        ]
        rows.append(("flux", 600.0, 0.02, 20))  # older than 7 days
        for attempt, secs, usd, days in rows:
            db.add(
                LlmCall(
                    lesson="L1",
                    role="stt",
                    model="soniox",
                    model_id="soniox",
                    attempt=attempt,
                    outcome="stt",
                    total_s=secs,
                    cost_usd=usd,
                    created_at=now() - timedelta(days=days),
                )
            )

    run(client, go)
    suivi = client.get("/admin/tableau").json()["suivi"]
    assert suivi["jour"]["stt_minutes_envoyees"] == 1.0
    assert suivi["semaine"]["stt_minutes_envoyees"] == 2.0
    assert suivi["semaine"]["jetons_par_role"]["stt"]["cout_usd"] == 0.0047
