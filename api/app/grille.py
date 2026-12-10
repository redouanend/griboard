"""B0h: the grid of the offers, in ONE place (T1: DECISIONS 10/12 3 h 30, « Grille à trois
offres »).

The prices and minutes of each offer are written here only; the API serves them to the site
(`GET /offres`: the window « Passer à Major », the legal pages) and the fake payment provider
sells them. Setting GRILLE (JSON) changes some values without touching the code, e.g.
`{"plus_mensuel": {"cents": 1499, "minutes": 420}}`. The minutes CREDITED to a student stay those of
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

# T1 (DECISIONS 10/12 3 h 30, « Grille à trois offres »): three offers, each billed per month,
# per quarter or per year; the id of a plan is `<offre>_<periode>` (its Stripe lookup key:
# `griboard_<offre>_<periode>`), the pass stays `pass`. The Étudiant offer is gone.
OFFRES = ("essentiel", "plus", "intensif")
PERIODES = ("mensuel", "trimestriel", "annuel")
MONTHS = {"mensuel": 1, "trimestriel": 3, "annuel": 12}
SUBSCRIPTIONS = tuple(f"{o}_{p}" for o in OFFRES for p in PERIODES)
ORDER = (*SUBSCRIPTIONS, "pass")


class Offre(BaseModel):
    nom: str = Field(min_length=1, max_length=40)  # « Plus » (the period apart)
    offre: str = Field(default="", max_length=16)  # "essentiel", "plus", "intensif", "pass"
    periode: str = Field(default="", max_length=16)  # "mensuel", "trimestriel", "annuel", ""
    # the price shown: per month for a subscription, the whole price for the pass (cents)
    cents: int = Field(ge=0)
    # what one payment costs (a subscription billed every `mois` months; the pass: `cents`)
    facture_cents: int = Field(ge=0)
    mois: int = Field(ge=0, le=12)  # months per payment (0: the pass, paid once)
    minutes: float = Field(gt=0)  # per month, or for the whole pass
    jours: int = Field(default=0, ge=0, le=366)  # the pass: its days
    en_avant: bool = False  # the card put forward (framed)


def _sub(offre: str, nom: str, minutes: float, prices: tuple[int, int, int], top: bool) -> dict:
    """The three periods of an offer; `prices`: per month, in cents (monthly, quarterly, yearly)."""
    return {
        f"{offre}_{periode}": Offre(
            nom=nom,
            offre=offre,
            periode=periode,
            cents=cents,
            facture_cents=cents * MONTHS[periode],
            mois=MONTHS[periode],
            minutes=minutes,
            en_avant=top,
        )
        for periode, cents in zip(PERIODES, prices, strict=True)
    }


DEFAULT: dict[str, Offre] = {
    **_sub("essentiel", "Essentiel", 120, (699, 599, 499), False),
    **_sub("plus", "Plus", 360, (1299, 1149, 1049), True),
    **_sub("intensif", "Intensif", 800, (2499, 2249, 1999), False),
    "pass": Offre(
        nom="Pass révision",
        offre="pass",
        cents=999,
        facture_cents=999,
        mois=0,
        minutes=280,
        jours=7,
    ),
}


def lookup_key(plan: str) -> str:
    """The Stripe lookup key of a plan: `griboard_<offre>_<periode>`, `griboard_pass_revision`."""
    return "griboard_pass_revision" if plan == "pass" else f"griboard_{plan}"


def full_name(plan: str, raw: str | None = None) -> str:
    """« Plus mensuel », « Pass révision » (the admin page, the simulated portal)."""
    found = grille(raw).get(plan)
    if found is None:
        return plan
    return f"{found.nom} {found.periode}".strip()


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


def mismatch(plan: str, price: Any, raw: str | None = None) -> str:
    """C1 (review I1): how the Stripe price of `plan` differs from the grid ("" when it agrees):
    the amount of one payment (cents, in euros), the minutes of the product's metadata and, for
    the pass, its days. A price that differs is never sold (the site shows the grid)."""
    offre = grille(raw).get(plan)
    if offre is None:
        return "offre absente de la grille"
    wrong: list[str] = []
    currency = str(getattr(price, "currency", "eur") or "eur").lower()
    if currency != "eur":
        wrong.append(f"devise {currency} au lieu de eur")
    if int(price.amount) != offre.facture_cents:
        wrong.append(f"montant {price.amount} au lieu de {offre.facture_cents} centimes")
    if abs(float(price.minutes) - offre.minutes) > 1e-6:
        wrong.append(f"minutes {price.minutes:g} au lieu de {offre.minutes:g}")
    if offre.jours and int(getattr(price, "days", 0) or 0) != offre.jours:
        wrong.append(f"jours {getattr(price, 'days', 0)} au lieu de {offre.jours}")
    return ", ".join(wrong)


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
