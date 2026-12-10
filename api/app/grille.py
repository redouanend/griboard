"""B0h: the grid of the offers, in ONE place (DECISIONS 10/12 2 h 55, « Grille de la bêta,
révisée », minutes ajustées).

The prices and minutes of each offer are written here only; the API serves them to the site
(`GET /offres`: the window « Passer à Major », the legal pages) and the fake payment provider
sells them. Setting GRILLE (JSON) changes some values without touching the code, e.g.
`{"mensuel": {"cents": 1499, "minutes": 420}}`. The minutes CREDITED to a student stay those of
the metadata of the Stripe product (`minutes`, `days`): this grid is only their fallback.

The site keeps a copy of the default values (`web/src/lib/offers/grille.json`, written by
`python -m app.grille --write`, checked by the tests) to show before the API answers.
"""

import json
import logging
import sys
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

log = logging.getLogger(__name__)

ORDER = ("pass", "mensuel", "trimestriel", "annuel", "etudiant")
SUBSCRIPTIONS = ("mensuel", "trimestriel", "annuel", "etudiant")


class Offre(BaseModel):
    nom: str = Field(min_length=1, max_length=40)
    # the price shown: per month for a subscription, the whole price for the pass (cents)
    cents: int = Field(ge=0)
    # what one payment costs (a subscription billed every `mois` months; the pass: `cents`)
    facture_cents: int = Field(ge=0)
    mois: int = Field(ge=0, le=12)  # months per payment (0: the pass, paid once)
    minutes: float = Field(gt=0)  # per month, or for the whole pass
    jours: int = Field(default=0, ge=0, le=366)  # the pass: its days
    en_avant: bool = False  # the card put forward (« Le plus choisi »)


DEFAULT: dict[str, Offre] = {
    "pass": Offre(nom="Pass révision", cents=999, facture_cents=999, mois=0, minutes=280, jours=7),
    "mensuel": Offre(
        nom="Mensuel", cents=1299, facture_cents=1299, mois=1, minutes=320, en_avant=True
    ),
    "trimestriel": Offre(nom="Trimestriel", cents=1199, facture_cents=3597, mois=3, minutes=320),
    "annuel": Offre(nom="Annuel", cents=999, facture_cents=11988, mois=12, minutes=320),
    "etudiant": Offre(nom="Étudiant", cents=699, facture_cents=699, mois=1, minutes=180),
}

WEB_COPY = Path(__file__).resolve().parents[2] / "web" / "src" / "lib" / "offers" / "grille.json"


@lru_cache(maxsize=8)
def _parse(raw: str) -> dict[str, Offre]:
    out = dict(DEFAULT)
    if not raw.strip():
        return out
    try:
        changes = json.loads(raw)
        if not isinstance(changes, dict):
            raise ValueError("not an object")
        for plan, values in changes.items():
            if plan not in DEFAULT or not isinstance(values, dict):
                raise ValueError(f"unknown offer {plan!r}")
            out[plan] = Offre.model_validate(DEFAULT[plan].model_dump() | values)
    except (ValueError, ValidationError) as exc:
        # a wrong setting never changes the prices: the default grid, and the error logged
        log.error("GRILLE ignored: %s", str(exc)[:200])
        return dict(DEFAULT)
    return out


def grille(raw: str | None = None) -> dict[str, Offre]:
    """The grid: the default values, or GRILLE over them."""
    if raw is None:
        from app.config import get_settings

        raw = get_settings().grille
    return _parse(raw)


def minutes(plan: str, raw: str | None = None) -> float:
    found = grille(raw).get(plan)
    return found.minutes if found else 0.0


def public(raw: str | None = None, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    """What the site reads (`GET /offres`), in the order of the cards."""
    offers = grille(raw)
    body: dict[str, Any] = {"offres": [{"id": k, **offers[k].model_dump()} for k in ORDER]}
    return body | (extra or {})


def web_copy() -> str:
    return json.dumps(public(""), ensure_ascii=False, indent=2) + "\n"


def main(argv: list[str]) -> int:
    if "--write" in argv:
        WEB_COPY.write_text(web_copy(), encoding="utf-8")
        print(f"written: {WEB_COPY}")
        return 0
    if "--check" in argv:
        same = WEB_COPY.exists() and WEB_COPY.read_text(encoding="utf-8") == web_copy()
        print("up to date" if same else f"out of date: python -m app.grille --write ({WEB_COPY})")
        return 0 if same else 1
    print(web_copy(), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
