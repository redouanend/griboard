"""B0d: the journal of the API errors, and an e-mail alert beyond a threshold.

Every record of level ERROR or more (an exception of a route logged by uvicorn, a `log.error`
or `log.exception` of the app) is:
- written as one JSON line to `ERREURS_FICHIER` (production: /data/journal/erreurs.jsonl, a
  volume; 5 MB per file, 3 old files kept; empty: no file, the records stay in `docker logs`);
- counted: when `ALERTE_SEUIL` errors happen within `ALERTE_FENETRE_MIN` minutes, one e-mail
  goes to `ALERTE_EMAIL` (empty: the addresses of `ADMIN_EMAILS`) through the e-mail adapter
  (app/providers/email.py, `EMAIL_PROVIDER`), then no other one for `ALERTE_PAUSE_MIN` minutes.
  `ALERTE_SEUIL=0`: no alert.
The e-mail gives the count and the sources and first lines of the last errors, never a
traceback (those stay in the file). A failure of this module never breaks a request.
"""

import asyncio
import json
import logging
import time
from collections import deque
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path

from app.config import Settings
from app.providers.email import EmailMessage, build_email

log = logging.getLogger("griboard.erreurs")

FILE_MAX_BYTES = 5_000_000
FILE_BACKUPS = 3
MESSAGE_MAX = 300
TRACE_MAX = 4000
SHOWN_IN_ALERT = 10
# the loggers it listens to: the root (the app's loggers) and uvicorn's when uvicorn stops its
# propagation (its default logging: `uvicorn.error` does not reach the root then)
LISTENED = ("", "uvicorn")


def _listened() -> list[logging.Logger]:
    root, uv = logging.getLogger(LISTENED[0]), logging.getLogger(LISTENED[1])
    return [root] if uv.propagate else [root, uv]


Send = Callable[[EmailMessage], Awaitable[object]]


def _entry(record: logging.LogRecord) -> dict:
    message = record.getMessage().strip().splitlines()
    entry = {
        "t": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="seconds"),
        "niveau": record.levelname,
        "source": record.name,
        "message": (message[0] if message else "")[:MESSAGE_MAX],
    }
    if record.exc_info and record.exc_info[0] is not None:
        entry["exception"] = record.exc_info[0].__name__
        entry["trace"] = logging.Formatter().formatException(record.exc_info)[-TRACE_MAX:]
    return entry


class _JsonLines(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        return json.dumps(_entry(record), ensure_ascii=False)


class ErrorJournal(logging.Handler):
    def __init__(
        self,
        path: str,
        threshold: int,
        window_s: float,
        pause_s: float,
        recipients: list[str],
        send: Send | None,
        clock: Callable[[], float] = time.time,
    ) -> None:
        super().__init__(level=logging.ERROR)
        self.file: RotatingFileHandler | None = None
        if path:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
            self.file = RotatingFileHandler(
                path, maxBytes=FILE_MAX_BYTES, backupCount=FILE_BACKUPS, encoding="utf-8"
            )
            self.file.setFormatter(_JsonLines())
        self.threshold = threshold
        self.window_s = window_s
        self.pause_s = pause_s
        self.recipients = recipients
        self.send = send
        self.clock = clock
        self.recent: deque[tuple[float, dict]] = deque()
        self.last_alert: float | None = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.alerts_sent = 0

    def emit(self, record: logging.LogRecord) -> None:
        if record.levelno < self.level or record.name.startswith(log.name):
            return  # its own failures never count
        try:
            if self.file is not None:
                self.file.emit(record)
            entry = _entry(record)
            entry.pop("trace", None)
            now = self.clock()
            self.recent.append((now, entry))
            while self.recent and self.recent[0][0] < now - self.window_s:
                self.recent.popleft()
            if self._alert_due(now):
                self.last_alert = now
                self._alert(now)
        except Exception:  # noqa: BLE001 - the journal never breaks a request
            self.handleError(record)

    def _alert_due(self, now: float) -> bool:
        if self.threshold <= 0 or self.send is None or not self.recipients:
            return False
        if len(self.recent) < self.threshold:
            return False
        return self.last_alert is None or now - self.last_alert >= self.pause_s

    def _alert(self, now: float) -> None:
        count = len(self.recent)
        minutes = round(self.window_s / 60)
        lines = [
            f"{e['t']}  {e['source']}  {e.get('exception', '')}  {e['message']}".rstrip()
            for _, e in list(self.recent)[-SHOWN_IN_ALERT:]
        ]
        text = (
            f"{count} erreurs de l'API Griboard en {minutes} min (seuil : {self.threshold}).\n\n"
            "Dernières erreurs :\n" + "\n".join(lines) + "\n\n"
            "Détails (traces) : /data/journal/erreurs.jsonl dans le conteneur api, "
            "ou `docker compose logs api` (docs/DEPLOIEMENT.md, « Erreurs »).\n"
            f"Prochaine alerte au plus tôt dans {round(self.pause_s / 60)} min."
        )
        sends = [
            EmailMessage(
                to=to,
                subject=f"[Griboard] {count} erreurs de l'API en {minutes} min",
                text=text,
                idempotency_key=f"griboard-alerte-{int(now)}-{i}",
            )
            for i, to in enumerate(self.recipients)
        ]
        self.alerts_sent += 1
        for message in sends:
            self._schedule(message)

    def _schedule(self, message: EmailMessage) -> None:
        loop = self.loop
        if loop is None:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                log.warning("error alert not sent: no event loop")
                return
        loop.call_soon_threadsafe(lambda: loop.create_task(self._send(message)))

    async def _send(self, message: EmailMessage) -> None:
        assert self.send is not None
        try:
            await self.send(message)
        except Exception as err:  # noqa: BLE001 - logged under griboard.erreurs: not counted
            log.warning("error alert not sent: %s", type(err).__name__)

    def close(self) -> None:
        if self.file is not None:
            self.file.close()
        super().close()


def recipients(settings: Settings) -> list[str]:
    raw = settings.alerte_email or settings.admin_emails
    return [a.strip() for a in raw.split(",") if a.strip()]


def install(settings: Settings, send: Send | None = None) -> ErrorJournal:
    """Attach the journal to the loggers (at startup, inside the event loop)."""
    if send is None and settings.alerte_seuil > 0:
        try:
            send = build_email(settings).send
        except Exception as err:  # noqa: BLE001 - a bad e-mail setting must not stop the API
            log.warning("error alerts off: %s", err)
    journal = ErrorJournal(
        settings.erreurs_fichier,
        settings.alerte_seuil,
        settings.alerte_fenetre_min * 60,
        settings.alerte_pause_min * 60,
        recipients(settings),
        send,
    )
    try:
        journal.loop = asyncio.get_running_loop()
    except RuntimeError:
        journal.loop = None
    for logger in _listened():
        logger.addHandler(journal)
    return journal


def uninstall(journal: ErrorJournal) -> None:
    for name in LISTENED:  # wherever it was attached
        logging.getLogger(name).removeHandler(journal)
    journal.close()
