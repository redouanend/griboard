"""Google sign-in (B0a): OAuth 2.0 authorization code with PKCE, interface, fake and factory.

The only module that talks to Google's sign-in. `google` builds the consent address and
exchanges the code (with the PKCE verifier) for an ID token, read without a signature check:
it comes straight from Google's token endpoint over TLS (OpenID Connect Core 3.1.3.7), and its
issuer, audience and expiry are checked. `fake` never leaves the machine: its consent address
is the callback itself, and every code gives GOOGLE_FAKE_EMAIL (tests, e2e).
Every exchange goes through `LimitedOAuth` (concurrency, timeout, retries of 429/5xx).
"""

import base64
import hashlib
import json
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol
from urllib.parse import urlencode

import httpx2 as httpx

from app.config import Settings
from app.providers._http import _raise_for, _translate
from app.providers.errors import ProviderConfigError, ProviderError, UnknownProviderError
from app.providers.limits import CallLimiter

AUTHORIZE_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
ISSUERS = ("https://accounts.google.com", "accounts.google.com")


class OAuthRefused(ProviderError):
    """The code or the identity was refused (not retried): the student starts again."""


@dataclass(frozen=True)
class Identity:
    subject: str
    email: str
    email_verified: bool
    name: str = ""
    given_name: str = ""  # B0g: the first name, prefilled on the account


def challenge(verifier: str) -> str:
    """PKCE S256 challenge of a verifier."""
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode("ascii")


def id_token_claims(token: str) -> dict[str, Any]:
    try:
        payload = token.split(".")[1]
        payload += "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(payload))
    except (IndexError, ValueError) as exc:
        raise OAuthRefused("google: unreadable ID token") from exc
    if not isinstance(claims, dict):
        raise OAuthRefused("google: unreadable ID token")
    return claims


def identity_of(claims: dict[str, Any], client_id: str, now: float | None = None) -> Identity:
    now = time.time() if now is None else now
    if claims.get("iss") not in ISSUERS:
        raise OAuthRefused("google: wrong issuer")
    aud = claims.get("aud")
    if aud != client_id and not (isinstance(aud, list) and client_id in aud):
        raise OAuthRefused("google: wrong audience")
    if not isinstance(claims.get("exp"), int | float) or claims["exp"] < now:
        raise OAuthRefused("google: expired ID token")
    email = claims.get("email")
    if not isinstance(email, str) or not claims.get("sub"):
        raise OAuthRefused("google: no e-mail")
    return Identity(
        subject=str(claims["sub"]),
        email=email,
        email_verified=claims.get("email_verified") is True,
        name=str(claims.get("name") or "")[:80],
        given_name=str(claims.get("given_name") or "")[:80],
    )


class GoogleOAuthProvider(Protocol):
    name: str

    def authorize_url(self, state: str, code_challenge: str, redirect_uri: str) -> str: ...

    async def exchange(self, code: str, verifier: str, redirect_uri: str) -> Identity: ...


@dataclass
class FakeGoogle:
    """No network: the consent page is skipped, every code signs `email` in."""

    email: str = "eleve@exemple.fr"
    name: str = "fake"

    def authorize_url(self, state: str, code_challenge: str, redirect_uri: str) -> str:
        return f"{redirect_uri}?{urlencode({'code': 'fake-code', 'state': state})}"

    async def exchange(self, code: str, verifier: str, redirect_uri: str) -> Identity:
        if code != "fake-code" or not verifier:
            raise OAuthRefused("fake google: wrong code")
        # B0g: a first name, as Google gives one (prefilled in « Ton prénom »)
        return Identity(
            subject="fake-" + self.email,
            email=self.email,
            email_verified=True,
            name="Léa Martin",
            given_name="Léa",
        )


class Google:
    name = "google"

    def __init__(self, client_id: str, client_secret: str, timeout_s: float) -> None:
        if not client_id or not client_secret:
            raise ProviderConfigError(
                "GOOGLE_OAUTH_PROVIDER=google needs GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET"
            )
        self.client_id = client_id
        self.client_secret = client_secret
        self.timeout_s = timeout_s

    def authorize_url(self, state: str, code_challenge: str, redirect_uri: str) -> str:
        query = {
            "client_id": self.client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": "openid email profile",
            "state": state,
            "code_challenge": code_challenge,
            "code_challenge_method": "S256",
            "prompt": "select_account",
        }
        return f"{AUTHORIZE_URL}?{urlencode(query)}"

    async def exchange(self, code: str, verifier: str, redirect_uri: str) -> Identity:
        form = {
            "code": code,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
            "redirect_uri": redirect_uri,
            "grant_type": "authorization_code",
            "code_verifier": verifier,
        }
        async with httpx.AsyncClient(timeout=self.timeout_s) as client:
            try:
                response = await client.post(TOKEN_URL, data=form)
                if response.status_code in (400, 401):  # invalid_grant...: not retried
                    raise OAuthRefused(f"google: code refused ({response.status_code})")
                await _raise_for(response, "google-oauth")
                answer = response.json()
            except httpx.HTTPError as exc:
                raise _translate(exc, "google-oauth") from exc
        token = answer.get("id_token") if isinstance(answer, dict) else None
        if not isinstance(token, str):
            raise OAuthRefused("google: no ID token")
        return identity_of(id_token_claims(token), self.client_id)


class LimitedOAuth:
    """Wraps any GoogleOAuthProvider with the call limits. Every exchange goes through it."""

    def __init__(self, inner: GoogleOAuthProvider, limiter: CallLimiter) -> None:
        self.inner = inner
        self.limiter = limiter
        self.name = inner.name

    def authorize_url(self, state: str, code_challenge: str, redirect_uri: str) -> str:
        return self.inner.authorize_url(state, code_challenge, redirect_uri)

    async def exchange(self, code: str, verifier: str, redirect_uri: str) -> Identity:
        return await self.limiter.call(lambda: self.inner.exchange(code, verifier, redirect_uri))


_FACTORIES: dict[str, Callable[[Settings], GoogleOAuthProvider]] = {
    "fake": lambda settings: FakeGoogle(email=settings.google_fake_email),
    "google": lambda settings: Google(
        settings.google_client_id, settings.google_client_secret, settings.provider_timeout_s
    ),
}


def build_google_oauth(settings: Settings) -> LimitedOAuth:
    name = settings.google_oauth_provider.strip().lower()
    factory = _FACTORIES.get(name)
    if factory is None:
        raise UnknownProviderError("google_oauth", settings.google_oauth_provider, list(_FACTORIES))
    return LimitedOAuth(factory(settings), CallLimiter.from_settings("oauth", settings))
