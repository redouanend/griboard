"""S13n: a stop reported by the browser is logged; silent writing is capped."""

import logging

from fastapi.testclient import TestClient

from app.main import app
from app.scenario.clock import MUTE_MAX_S, with_writing


def test_incident_is_logged_on_one_line(caplog) -> None:
    with caplog.at_level(logging.WARNING):
        res = TestClient(app).post(
            "/generation/fil/abc/incident",
            json={"kind": "preparation", "reason": "préparation 200 :\nligne", "step": "s1"},
        )
    assert res.status_code == 204
    line = [r.getMessage() for r in caplog.records if "lesson stopped" in r.getMessage()]
    assert line and "(preparation) at s1: préparation 200 : ligne" in line[0]


def test_incident_reason_is_bounded() -> None:
    res = TestClient(app).post(
        "/generation/fil/abc/incident", json={"kind": "gel", "reason": "x" * 600}
    )
    assert res.status_code == 422


def test_silent_writing_is_capped() -> None:
    assert with_writing(2.0, 2.8) == 2.8  # a little longer than the voice: kept
    assert with_writing(2.0, 40.0) == 2.0 + MUTE_MAX_S  # a table: 1.5 s of silence at most
    assert with_writing(3.0, 1.0) == 3.0
