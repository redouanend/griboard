"""S08j « Réessayer la suite »: a live lesson that stopped early goes on from its missing step."""

import json
from typing import Any

import pytest

from app.generation.progressive import ProgressiveGenerator, ResumeInvalid, check_resume
from app.providers.simulated import ScriptedLLM
from tests.test_generation import HAIKU, RAW, REQUEST, dumps, limited


def _start(n: int) -> dict[str, Any]:
    return {"header": RAW["header"], "steps": RAW["steps"][:n]}


async def _events(replies: list[str], resume: dict) -> tuple[list[dict], ScriptedLLM]:
    script = ScriptedLLM(replies=replies)
    llm = limited(script)
    g = ProgressiveGenerator([HAIKU], llm_for=lambda spec: llm, system="SYSTEM")
    events = [e async for e in g.events(REQUEST, lesson="R", resume=check_resume(resume))]
    return events, script


async def test_resume_writes_only_the_missing_steps() -> None:
    # the model copies back the header and one step already written: both are skipped
    reply = {"header": RAW["header"], "steps": RAW["steps"][2:]}
    events, script = await _events([dumps(reply)], _start(3))
    ids = [e["step"]["id"] for e in events if e["type"] == "step"]
    assert ids == [s["id"] for s in RAW["steps"][3:]]
    assert not [e for e in events if e["type"] == "header"]
    end = events[-1]
    assert end["status"] == "valide" and end["steps"] == len(RAW["steps"])
    messages = script.requests[0].messages
    assert [m.role for m in messages] == ["user", "assistant", "user"]
    done = ", ".join(s["id"] for s in RAW["steps"][:3])
    assert done in messages[2].content and RAW["steps"][3]["id"] in messages[2].content
    assert json.loads(messages[1].content)["steps"][-1]["id"] == RAW["steps"][2]["id"]


async def test_resume_that_stops_again_is_partial() -> None:
    events, _ = await _events(
        ['{"header": ' + json.dumps(RAW["header"]) + ', "steps": ['], _start(2)
    )
    end = events[-1]
    assert end["status"] == "partiel" and end["steps"] == 2


@pytest.mark.parametrize(
    "raw",
    [
        None,
        {"header": RAW["header"], "steps": []},
        {"header": {"title": 3}, "steps": RAW["steps"][:1]},
        {"header": RAW["header"], "steps": [{"id": "s1"}]},
        {"header": RAW["header"], "steps": RAW["steps"]},  # already complete
    ],
)
def test_resume_is_checked_again(raw: Any) -> None:
    with pytest.raises(ResumeInvalid):
        check_resume(raw)


def test_resume_route_refuses_a_broken_start(monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from app.config import get_settings
    from app.main import app

    monkeypatch.setenv("LLM_PROVIDER", "simule")
    monkeypatch.setenv("DATABASE_URL", "")
    get_settings.cache_clear()
    try:
        res = TestClient(app).post(
            "/generation/lecon",
            json={"statement": "x", "resume": {"header": RAW["header"], "steps": []}},
        )
        assert res.status_code == 422
    finally:
        get_settings.cache_clear()
