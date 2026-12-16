"""A1: `python -m app.scenario.cli mails --apercu`: every e-mail to the students written as HTML
(and its plain text) in docs/recette/mails/ (ignored by git), to be opened in a browser. Made
with sample values: nothing is sent, no database is read."""

import shutil
from datetime import UTC, datetime, timedelta
from pathlib import Path

from app.emails import bandeaux, eleves
from app.providers.email import EmailMessage

REPO = Path(__file__).resolve().parents[3]
OUT_DIR = REPO / "docs" / "recette" / "mails"
SITE = "https://griboard.fr"
WHEN = datetime(2026, 12, 15, 21, 0, tzinfo=UTC)


def samples(site: str = SITE, offered: float = 30.0) -> dict[str, EmailMessage]:
    """Every e-mail to the students, with sample values (the name of each file)."""
    to = "eleve@exemple.fr"
    link = f"{site}/connexion?jeton=exemple-de-jeton-tres-long-0123456789abcdef"
    return {
        "lien-connexion": eleves.magic_link(to, link, 15, "apercu", site),
        "bienvenue": eleves.welcome(to, "Inès", offered, site, "apercu"),
        "paiement-abonnement": eleves.payment_confirmed(
            to, "Inès", "Plus mensuel", 360, WHEN + timedelta(days=31), None, site, "evt_apercu"
        ),
        "paiement-pass": eleves.payment_confirmed(
            to, "Inès", "Pass révision", 280, None, WHEN + timedelta(days=7), site, "evt_apercu2"
        ),
        "minutes-bientot-epuisees": eleves.minutes_low(to, "Inès", 4.2, site, "apercu", WHEN),
        "resiliation": eleves.cancel_planned(
            to, "Inès", WHEN + timedelta(days=20), site, "evt_apercu3"
        ),
        "fin-abonnement": eleves.subscription_ended(to, "Inès", site, "evt_apercu4"),
        "compte-inactif": eleves.inactive_warning(
            to, "Inès", WHEN + timedelta(days=30), site, "apercu"
        ),
        # A2: the two reminders (the unsubscribe link with a sample token)
        "rappel-minutes-revenues": eleves.minutes_back(
            to, "Inès", 10, site, "apercu", "2026-12-14", _unsubscribe(site)
        ),
        "rappel-reprendre": eleves.resume_lesson(
            to,
            "Inès",
            "Chute libre d'une bille lâchée de 45 m",
            "Temps de chute",
            4,
            f"{site}/lecon/nouvelle?enonce=Chute%20libre&mode=exercise&session=exemple",
            site,
            "apercu",
            "exemple",
            _unsubscribe(site),
        ),
    }


def _unsubscribe(site: str) -> eleves.Unsubscribe:
    signed = "exemple.0123456789abcdef0123456789abcdef"
    return eleves.Unsubscribe(
        page=f"{site}/rappels?jeton={signed}",
        one_click=f"{site}/api/rappels/desinscription?jeton={signed}",
    )


def _local(page: str, site: str) -> str:
    """The banners and the font read from the copies next to the preview (the site is not
    needed to look at it)."""
    site = site.rstrip("/")
    page = page.replace(f"{site}/mails/", "images/")
    return page.replace(f"{site}/fonts/", "images/")


def write(out: Path = OUT_DIR, site: str = SITE, offered: float = 30.0) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    images = out / "images"
    images.mkdir(exist_ok=True)
    for kind in bandeaux.TITLES:
        source = bandeaux.OUT_DIR / f"{kind}.png"
        if source.exists():
            shutil.copyfile(source, images / source.name)
    font = bandeaux.PUBLIC / "fonts" / "Lexend-Variable.ttf"
    if font.exists():
        shutil.copyfile(font, images / font.name)
    paths: list[Path] = []
    rows = []
    for name, message in samples(site, offered).items():
        page = out / f"{name}.html"
        page.write_text(_local(message.html, site), encoding="utf-8")
        (out / f"{name}.txt").write_text(
            f"Objet : {message.subject}\n\n{message.text}\n", encoding="utf-8"
        )
        paths.append(page)
        rows.append(f'<li><a href="{name}.html">{name}</a> : {message.subject}</li>')
    index = out / "index.html"
    index.write_text(
        '<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><title>E-mails Griboard</title>'
        f"<h1>E-mails aux élèves</h1><ul>{''.join(rows)}</ul></html>",
        encoding="utf-8",
    )
    return [index, *paths]
