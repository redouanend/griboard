"""E-mail sending (B0a: the magic links), interface, fake implementation and factory.

The only module that sends an e-mail. `resend` posts to Resend's API (key RESEND_API_KEY, sender
EMAIL_FROM); `fake` keeps the messages in memory (tests, e2e: nothing leaves the machine).
Every call goes through `LimitedEmail` (concurrency, timeout, retries of 429/5xx); Resend's
`Idempotency-Key` makes a retried send arrive only once.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

import httpx2 as httpx

from app.config import Settings
from app.providers._http import post_json
from app.providers.errors import ProviderConfigError, UnknownProviderError
from app.providers.limits import CallLimiter


@dataclass(frozen=True)
class EmailMessage:
    to: str
    subject: str
    text: str
    html: str = ""
    # the same key for every attempt of one message (a retry is never sent twice)
    idempotency_key: str = ""
    # A2: headers of the message itself, e.g. List-Unsubscribe (RFC 2369) and
    # List-Unsubscribe-Post (RFC 8058) of the reminders; sent by Resend's `headers`
    headers: tuple[tuple[str, str], ...] = ()


class EmailSender(Protocol):
    name: str

    async def send(self, message: EmailMessage) -> str: ...


@dataclass
class FakeEmail:
    """Keeps the messages (`outbox`), sends nothing."""

    name: str = "fake"
    outbox: list[EmailMessage] = field(default_factory=list)

    async def send(self, message: EmailMessage) -> str:
        self.outbox.append(message)
        return f"fake-{len(self.outbox)}"


class ResendEmail:
    name = "resend"

    def __init__(self, api_key: str, base_url: str, sender: str, timeout_s: float) -> None:
        if not api_key:
            raise ProviderConfigError("EMAIL_PROVIDER=resend needs RESEND_API_KEY")
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.sender = sender
        self.timeout_s = timeout_s

    async def send(self, message: EmailMessage) -> str:
        body = {
            "from": self.sender,
            "to": [message.to],
            "subject": message.subject,
            "text": message.text,
        }
        if message.html:
            body["html"] = message.html
        if message.headers:
            body["headers"] = dict(message.headers)
        headers = {"Authorization": f"Bearer {self.api_key}"}
        if message.idempotency_key:
            headers["Idempotency-Key"] = message.idempotency_key
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            answer = await post_json(client, "resend", f"{self.base_url}/emails", body, headers)
        return str(answer.get("id", ""))


class LimitedEmail:
    """Wraps any EmailSender with the call limits. Every e-mail goes through it."""

    def __init__(self, inner: EmailSender, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    async def send(self, message: EmailMessage) -> str:
        return await self.limiter.call(lambda: self.inner.send(message))


def _resend(settings: Settings) -> EmailSender:
    return ResendEmail(
        settings.resend_api_key,
        settings.resend_base_url,
        settings.email_from,
        settings.provider_timeout_s,
    )


_FACTORIES: dict[str, Callable[[Settings], EmailSender]] = {
    "fake": lambda settings: FakeEmail(),
    "resend": _resend,
}


def build_email(settings: Settings) -> LimitedEmail:
    name = settings.email_provider.strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("email", settings.email_provider, list(_FACTORIES))
    return LimitedEmail(factory(settings), CallLimiter.from_settings("email", settings))
