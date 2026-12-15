"""A1: sending an e-mail to a student without ever breaking the request that asks for it.

Every e-mail goes through the e-mail adapter (`app.providers.email`, its limiter included); a
failure is written in the journal and the request goes on. `later` sends in the background
(from code that cannot wait, such as a debit of minutes); `drain` waits for those sends (tests,
the end of a command).
"""

import asyncio
import logging

from app.providers.email import EmailMessage, LimitedEmail

log = logging.getLogger(__name__)
_PENDING: set[asyncio.Task] = set()


def sender() -> LimitedEmail:
    from app.routes.comptes import email_sender

    return email_sender()


async def send(message: EmailMessage, kind: str, via: LimitedEmail | None = None) -> bool:
    """True once sent; a failure is logged (never the address), never raised."""
    try:
        await (via or sender()).send(message)
    except Exception as exc:  # noqa: BLE001 - an e-mail never breaks the request
        log.warning("e-mail « %s » not sent: %s", kind, type(exc).__name__)
        return False
    log.info("e-mail « %s » sent", kind)
    return True


def later(message: EmailMessage, kind: str) -> None:
    """Sends in the background (no running loop: logged and dropped)."""
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        log.warning("e-mail « %s » not sent: no event loop", kind)
        return
    task = loop.create_task(send(message, kind))
    _PENDING.add(task)
    task.add_done_callback(_PENDING.discard)


async def drain() -> None:
    while _PENDING:
        await asyncio.gather(*list(_PENDING), return_exceptions=True)
