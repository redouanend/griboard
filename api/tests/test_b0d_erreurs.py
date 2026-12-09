"""B0d: the journal of the API errors and its e-mail alert (nothing leaves: fake sender)."""

import asyncio
import json
import logging

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import erreurs
from app.config import Settings
from app.providers.email import EmailMessage


class Clock:
    def __init__(self) -> None:
        self.now = 1_000_000.0

    def __call__(self) -> float:
        return self.now


def _journal(tmp_path, sent: list, clock: Clock, threshold: int = 3) -> erreurs.ErrorJournal:
    async def send(message: EmailMessage) -> str:
        sent.append(message)
        return "ok"

    return erreurs.ErrorJournal(
        str(tmp_path / "journal" / "erreurs.jsonl"),
        threshold=threshold,
        window_s=600,
        pause_s=3600,
        recipients=["admin@exemple.fr"],
        send=send,
        clock=clock,
    )


def _error(name: str = "app.routes.x", text: str = "boom") -> logging.LogRecord:
    try:
        raise ValueError("secret detail of the trace")
    except ValueError:
        import sys

        return logging.LogRecord(name, logging.ERROR, __file__, 1, text, None, sys.exc_info())


async def _drain() -> None:
    for _ in range(5):
        await asyncio.sleep(0)


async def test_errors_are_written_as_json_lines_with_their_trace(tmp_path) -> None:
    sent: list = []
    journal = _journal(tmp_path, sent, Clock())
    journal.emit(_error(text="line one\nline two"))
    journal.close()
    lines = (tmp_path / "journal" / "erreurs.jsonl").read_text(encoding="utf-8").splitlines()
    entry = json.loads(lines[0])
    assert entry["source"] == "app.routes.x" and entry["niveau"] == "ERROR"
    assert entry["message"] == "line one"
    assert entry["exception"] == "ValueError" and "Traceback" in entry["trace"]


async def test_one_alert_beyond_the_threshold_then_a_pause(tmp_path) -> None:
    sent: list[EmailMessage] = []
    clock = Clock()
    journal = _journal(tmp_path, sent, clock)
    for _ in range(2):
        journal.emit(_error())
    await _drain()
    assert sent == []  # under the threshold
    journal.emit(_error())
    await _drain()
    assert len(sent) == 1
    assert sent[0].to == "admin@exemple.fr" and "3 erreurs" in sent[0].subject
    assert "boom" in sent[0].text and "secret detail" not in sent[0].text  # never a trace
    for _ in range(10):  # still in the pause: no second e-mail
        clock.now += 60
        journal.emit(_error())
    await _drain()
    assert len(sent) == 1
    clock.now += 3600  # after the pause, a new burst alerts again
    for _ in range(3):
        journal.emit(_error())
    await _drain()
    assert len(sent) == 2
    journal.close()


async def test_errors_outside_the_window_do_not_add_up(tmp_path) -> None:
    sent: list = []
    clock = Clock()
    journal = _journal(tmp_path, sent, clock)
    for _ in range(10):
        journal.emit(_error())
        clock.now += 301  # two per 10 minutes at most
    await _drain()
    assert sent == []
    journal.close()


async def test_its_own_failures_and_warnings_never_count(tmp_path) -> None:
    sent: list = []
    journal = _journal(tmp_path, sent, Clock(), threshold=1)
    for name, level in (("griboard.erreurs", logging.ERROR), ("app.y", logging.WARNING)):
        journal.handle(logging.LogRecord(name, level, __file__, 1, "x", None, None))
    await _drain()
    assert sent == [] and len(journal.recent) == 0
    journal.close()


def test_recipients_default_to_the_admins() -> None:
    base = Settings(_env_file=None, admin_emails="a@x.fr, b@x.fr")
    assert erreurs.recipients(base) == ["a@x.fr", "b@x.fr"]
    assert erreurs.recipients(base.model_copy(update={"alerte_email": "c@x.fr"})) == ["c@x.fr"]


def test_an_exception_of_a_route_reaches_the_journal_and_the_alert(tmp_path) -> None:
    # the same path as production: uvicorn / Starlette log the exception, the journal counts it
    sent: list[EmailMessage] = []

    async def send(message: EmailMessage) -> str:
        sent.append(message)
        return "ok"

    settings = Settings(
        _env_file=None,
        erreurs_fichier=str(tmp_path / "erreurs.jsonl"),
        alerte_seuil=2,
        admin_emails="admin@exemple.fr",
    )
    app = FastAPI()

    @app.get("/casse")
    async def broken() -> None:
        raise RuntimeError("route broken")

    journal = erreurs.install(settings, send)
    try:
        client = TestClient(app, raise_server_exceptions=False)
        for _ in range(2):
            assert client.get("/casse").status_code == 500
            # TestClient does not log like uvicorn: log as uvicorn.error does
            try:
                raise RuntimeError("route broken")
            except RuntimeError:
                logging.getLogger("uvicorn.error").exception("Exception in ASGI application")
        journal.loop = None
        assert journal.alerts_sent == 1
        lines = (tmp_path / "erreurs.jsonl").read_text(encoding="utf-8").splitlines()
        assert len(lines) == 2 and json.loads(lines[0])["source"] == "uvicorn.error"
    finally:
        erreurs.uninstall(journal)


def test_no_alert_without_threshold_or_recipient(tmp_path) -> None:
    off = Settings(_env_file=None, alerte_seuil=0, admin_emails="a@x.fr")
    journal = erreurs.install(off)
    try:
        assert journal.send is None
    finally:
        erreurs.uninstall(journal)
