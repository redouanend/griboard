"""SEC1: what the public site never serves (ENV=production, see `config.production`).

- No `/docs`, `/redoc` nor `/openapi.json`: the list of the routes is not public.
- The development and bench routes answer 404 (`DEV_ONLY`), as an unknown route. They stay open
  in dev, in the tests and in the local e2e (the `/dev/*` pages of the site use them).

Each route kept in production is one the site calls (docs/revue/SEC1.md, « Routes gardées »).
"""

from typing import Any
from urllib.parse import urlsplit

from fastapi import Depends, HTTPException
from fastapi.responses import JSONResponse

from app.config import Settings, get_settings, production


def dev_only() -> None:
    """A route dependency: 404 on the public site (development, bench, e2e doors)."""
    if production(get_settings()):
        raise HTTPException(404, "Not Found")


DEV_ONLY = [Depends(dev_only)]


def docs_urls(settings: Settings) -> dict[str, Any]:
    """The arguments of `FastAPI(...)`: no documentation nor schema on the public site."""
    if production(settings):
        return {"docs_url": None, "redoc_url": None, "openapi_url": None}
    return {}


WRITES = frozenset({"POST", "PUT", "PATCH", "DELETE"})


def public_origin(settings: Settings) -> str:
    parts = urlsplit(settings.public_url.strip())
    return f"{parts.scheme}://{parts.netloc}".lower() if parts.scheme and parts.netloc else ""


class SameOrigin:
    """SEC1 (defence in depth, besides SameSite=Lax and the CSRF token of the account routes):
    on the public site, a request that writes and says it comes from another site (`Origin`,
    sent by every browser on a POST) is refused, 403. Without `Origin` (Stripe's webhook, curl):
    the route's own checks apply. Never in dev, the tests or the local e2e."""

    def __init__(self, inner) -> None:
        self.inner = inner

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and scope.get("method") in WRITES:
            settings = get_settings()
            if production(settings):
                sent = next((v for k, v in scope.get("headers", []) if k == b"origin"), None)
                mine = public_origin(settings)  # unknown (no PUBLIC_URL): never refuses all
                if sent is not None and mine and sent.decode("latin-1").lower() != mine:
                    response = JSONResponse(
                        {"detail": "Requête refusée (origine)."}, status_code=403
                    )
                    await response(scope, receive, send)
                    return
        await self.inner(scope, receive, send)
