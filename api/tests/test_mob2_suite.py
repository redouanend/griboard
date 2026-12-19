"""MOB2 (trial of 19/12: a long « Je prépare la suite… » between step 1 and step 2): step 2
is written as soon as step 1 is whole, during the opening, without waiting for the site to
ask it when step 1 starts playing; the site's call then joins that very writing (one call to
the model, not two). Simulated model: no call to any paid API."""

import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.routes import generation as gen
from tests.test_a3_fin import client, env  # noqa: F401 - fixtures
from tests.test_b0b_temps import csrf
from tests.test_b0e_legal import google


def _start(c: TestClient) -> str:
    google(c)
    body = {"statement": "Un réservoir conique se remplit.", "fil_mode": "interactif"}
    with c.stream("POST", "/generation/fil", json=body) as res:
        text = "".join(res.iter_text())
    events = [json.loads(line[5:]) for line in text.splitlines() if line.startswith("data:")]
    return events[0]["id"]


def _written_after(c: TestClient, sid: str, after: str) -> bool:
    session, _ = gen._FIL[sid]
    for _ in range(100):
        written = session.written.get(after)
        if written is not None:
            return True
        c.portal.call(asyncio.sleep, 0.02)
    return False


@pytest.mark.parametrize("on", [True, False])
def test_step_2_written_as_soon_as_step_1_is(client, env, on) -> None:  # noqa: F811
    env.setenv("SUITE_DES_ETAPE1", "1" if on else "0")
    from app.config import get_settings

    get_settings.cache_clear()
    try:
        sid = _start(client)
        session, generator = gen._FIL[sid]
        first = session.steps[0].id
        assert _written_after(client, sid, first) is on
        if not on:
            return
        for _ in range(250):  # the writing ahead done
            if sid not in gen._AHEAD:
                break
            client.portal.call(asyncio.sleep, 0.02)
        assert sid not in gen._AHEAD
        calls = len(generator.records)
        # the site asks it when step 1 starts playing: the same writing, no second call
        body = {"after": first, "events": [], "voix_active": True, "attendu": False}
        out = client.post(f"/generation/fil/{sid}/suite", json=body, headers=csrf(client))
        assert out.status_code == 200 and out.json()["type"] == "step"
        assert len(generator.records) == calls  # joined: the model was not asked again
    finally:
        get_settings.cache_clear()
