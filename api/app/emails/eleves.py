"""A1: the e-mails sent to the students, all laid out by `gabarit` (one template), in the
voice of the site: « tu », warm, short. Never the words the public does not use (« parcours »,
« programme », « carnet », « fiche de révision », « dossier de révision »: `FORBIDDEN`).

- `magic_link`: the sign-in link (B0a);
- `inactive_warning`: the account is erased in a month (B0g);
- `welcome`: once per account, at its creation (Google or a link by e-mail);
- `payment_confirmed`: a subscription or a pass paid (the offer, the minutes, the renewal);
- `minutes_low`: the balance went under LOW_MINUTES (once, never to an admin);
- `cancel_planned` / `subscription_ended`: the subscription canceled, then really over;
- A2, the two reminders (never to an unsubscribed student, `rappels.py`): `minutes_back` (on
  Monday, after a week away) and `resume_lesson` (a lesson left in the middle). Each has the
  one-click unsubscribe link in its footer and the headers List-Unsubscribe and
  List-Unsubscribe-Post (RFC 8058) that Gmail asks of such e-mails.
The alerts to the admin (`[Griboard] …`) are elsewhere and stay plain.
"""

from dataclasses import dataclass
from datetime import datetime

from app.accounts.models import aware
from app.emails.gabarit import Mail, html, text
from app.providers.email import EmailMessage

FORBIDDEN = ("parcours", "programme", "carnet", "fiche de révision", "dossier de révision")
LOW_MINUTES = 5.0


def _url(public_url: str, path: str = "") -> str:
    return public_url.rstrip("/") + path


def _hello(name: str | None) -> str:
    name = (name or "").strip()
    return f"Salut {name} !" if name else "Salut !"


def _day(moment: datetime) -> str:
    return aware(moment).strftime("%d/%m/%Y")


def _minutes(value: float) -> str:
    whole = round(value)
    return f"{whole} minute" if whole == 1 else f"{whole} minutes"


def _message(
    to: str, subject: str, mail: Mail, key: str, headers: tuple[tuple[str, str], ...] = ()
) -> EmailMessage:
    return EmailMessage(
        to=to,
        subject=subject,
        text=text(mail),
        html=html(mail),
        idempotency_key=key[:120],
        headers=headers,
    )


def _short(title: str, limit: int = 70) -> str:
    title = " ".join(title.split())
    return title if len(title) <= limit else title[: limit - 1].rstrip() + "…"


def magic_link(to: str, link: str, minutes: int, request_id: str, public_url: str) -> EmailMessage:
    mail = Mail(
        kind="lien-connexion",
        hello="Salut !",
        lines=[
            "Clique sur le bouton pour te connecter à Griboard. "
            f"Le lien marche une seule fois, pendant {minutes} minutes."
        ],
        button="Me connecter",
        link=link,
        after=["Tu n'as rien demandé ? Ignore ce message : personne ne peut entrer sans ce lien."],
        reason="Tu reçois cet e-mail parce qu'une connexion à Griboard a été demandée "
        "avec cette adresse.",
        site=_url(public_url),
        preheader=f"Ton lien de connexion, valable {minutes} minutes.",
    )
    return _message(to, "Ton lien de connexion à Griboard", mail, f"lien-{request_id[:32]}")


def inactive_warning(
    to: str, name: str | None, erase_on: datetime, public_url: str, student_id: str
) -> EmailMessage:
    day = _day(erase_on)
    mail = Mail(
        kind="compte-inactif",
        hello=f"Bonjour {name.strip()}," if name and name.strip() else "Bonjour,",
        lines=[
            "Tu ne t'es pas connecté à Griboard depuis bientôt 3 ans. Comme le prévoit notre "
            "politique de confidentialité, ton compte et ses données (tableaux, réglages) "
            f"seront effacés le {day}.",
            "Pour les garder, il suffit de te connecter avant cette date.",
        ],
        button="Garder mon compte",
        link=_url(public_url, "/connexion"),
        after=["Tu ne veux plus de ton compte ? Tu n'as rien à faire."],
        reason="Tu reçois cet e-mail parce que ton compte Griboard ne sert plus depuis longtemps.",
        site=_url(public_url),
        preheader=f"Ton compte sera effacé le {day}, sauf si tu te connectes.",
    )
    return _message(
        to,
        "Ton compte Griboard sera bientôt effacé",
        mail,
        f"inactif-{student_id}-{aware(erase_on):%Y%m%d}",
    )


def welcome(
    to: str, name: str | None, offered_min: float, public_url: str, student_id: str
) -> EmailMessage:
    lines = [
        "Ici, Gribou t'explique tes cours et tes exercices **au tableau, à voix haute**, "
        "étape par étape. Et il s'arrête pour te laisser chercher.",
    ]
    if offered_min > 0:
        lines.append(f"**{_minutes(offered_min)} de tableau** t'attendent pour commencer.")
    mail = Mail(
        kind="bienvenue",
        hello=_hello(name),
        lines=lines,
        button="Lancer mon premier tableau",
        link=_url(public_url, "/"),
        after=["Une question, un énoncé, une photo de ton cours : c'est tout ce qu'il faut."],
        reason="Tu reçois cet e-mail parce que tu viens de créer ton compte Griboard.",
        site=_url(public_url),
        preheader="Ton compte est prêt : Gribou t'attend au tableau.",
    )
    return _message(to, "Bienvenue sur Griboard", mail, f"bienvenue-{student_id}")


def payment_confirmed(
    to: str,
    name: str | None,
    offer: str,
    minutes: float,
    renews_on: datetime | None,
    ends_on: datetime | None,
    public_url: str,
    event_id: str,
) -> EmailMessage:
    lines = [f"C'est bon, ton offre **{offer}** est active. Merci !"]
    lines.append(f"**{_minutes(minutes)} de tableau** viennent d'être ajoutées à ton compte.")
    if renews_on is not None:
        lines.append(f"Ton abonnement se renouvelle le {_day(renews_on)}.")
    elif ends_on is not None:
        lines.append(f"Tes minutes de tableau sont valables jusqu'au {_day(ends_on)}.")
    mail = Mail(
        kind="paiement",
        hello=_hello(name),
        lines=lines,
        button="Gérer mon abonnement",
        link=_url(public_url, "/compte"),
        after=["Ton reçu t'est envoyé à part par Stripe, notre prestataire de paiement."],
        reason="Tu reçois cet e-mail parce que tu viens de payer une offre Griboard.",
        site=_url(public_url),
        preheader=f"Ton offre {offer} est active.",
    )
    return _message(to, f"Ton offre {offer} est active", mail, f"paiement-{event_id}")


def minutes_low(
    to: str, name: str | None, left: float, public_url: str, student_id: str, moment: datetime
) -> EmailMessage:
    said = "moins d'une minute" if left < 1 else f"moins de {_minutes(LOW_MINUTES)}"
    mail = Mail(
        kind="minutes",
        hello=_hello(name),
        lines=[
            f"Il te reste **{said}** de tableau. Une leçon commencée va toujours jusqu'au bout, "
            "mais la suivante attendra.",
            "Pour continuer sans attendre, jette un œil aux offres.",
        ],
        button="Voir les offres",
        link=_url(public_url, "/offres"),
        reason="Tu reçois cet e-mail parce que ton solde de minutes de tableau est presque vide.",
        site=_url(public_url),
        preheader=f"Il te reste {said} de tableau.",
    )
    return _message(
        to,
        "Tes minutes de tableau sont bientôt épuisées",
        mail,
        f"minutes-{student_id}-{aware(moment):%Y%m%d%H%M}",
    )


def cancel_planned(
    to: str, name: str | None, ends_on: datetime | None, public_url: str, event_id: str
) -> EmailMessage:
    until = (
        f"Tu gardes ton offre et tes minutes de tableau jusqu'au {_day(ends_on)}, puis tu "
        "reviens à l'offre gratuite."
        if ends_on is not None
        else "Tu gardes ton offre jusqu'à la fin de la période payée, puis tu reviens à "
        "l'offre gratuite."
    )
    mail = Mail(
        kind="resiliation",
        hello=_hello(name),
        lines=[
            "Ton abonnement ne sera pas renouvelé.",
            until,
            "Tu changes d'avis ? Dans « Gérer mon abonnement », choisis « Renouveler » avant "
            "cette date : rien ne s'arrête.",
        ],
        button="Gérer mon abonnement",
        link=_url(public_url, "/compte"),
        reason="Tu reçois cet e-mail parce que ton abonnement Griboard a été résilié.",
        site=_url(public_url),
        preheader="Ton abonnement ne sera pas renouvelé.",
    )
    return _message(to, "Ton abonnement Griboard est résilié", mail, f"resiliation-{event_id}")


def subscription_ended(to: str, name: str | None, public_url: str, event_id: str) -> EmailMessage:
    mail = Mail(
        kind="fin-abonnement",
        hello=_hello(name),
        lines=[
            "Ton abonnement Griboard est arrivé à sa fin. Ton compte et tes tableaux restent "
            "là, avec les minutes de tableau gratuites de chaque semaine.",
            "Merci d'avoir travaillé avec Gribou !",
        ],
        button="Voir les offres",
        link=_url(public_url, "/offres"),
        reason="Tu reçois cet e-mail parce que ton abonnement Griboard vient de se terminer.",
        site=_url(public_url),
        preheader="Ton compte reste là, avec les minutes de tableau gratuites.",
    )
    return _message(to, "Ton abonnement Griboard est terminé", mail, f"fin-{event_id}")


# --- A2: the reminders -----------------------------------------------------------------------


@dataclass(frozen=True)
class Unsubscribe:
    """The two addresses of a reminder's unsubscribe (rappels.links): the page of the site (the
    link in the footer) and the one-click POST of the API (the List-Unsubscribe header)."""

    page: str
    one_click: str

    def headers(self) -> tuple[tuple[str, str], ...]:
        return (
            ("List-Unsubscribe", f"<{self.one_click}>"),
            ("List-Unsubscribe-Post", "List-Unsubscribe=One-Click"),
        )


def minutes_back(
    to: str,
    name: str | None,
    minutes: float,
    public_url: str,
    student_id: str,
    week: str,
    unsubscribe: Unsubscribe,
) -> EmailMessage:
    said = _minutes(minutes)
    mail = Mail(
        kind="minutes-revenues",
        hello=_hello(name),
        lines=[
            f"C'est lundi : tes **{said} de tableau** de la semaine sont là.",
            "Un exercice qui bloque, une notion à revoir ? Gribou t'attend au tableau.",
        ],
        button="Lancer un tableau",
        link=_url(public_url, "/"),
        reason="Tu reçois cet e-mail parce que tu as un compte Griboard et que tu n'es pas "
        "venu depuis une semaine.",
        site=_url(public_url),
        preheader=f"Tes {said} de tableau de la semaine t'attendent.",
        unsubscribe=unsubscribe.page,
    )
    return _message(
        to,
        "Tes minutes de tableau sont revenues",
        mail,
        f"rappel-minutes-{student_id}-{week}",
        unsubscribe.headers(),
    )


def resume_lesson(
    to: str,
    name: str | None,
    title: str,
    step: str,
    number: int,
    link: str,
    public_url: str,
    student_id: str,
    lesson: str,
    unsubscribe: Unsubscribe,
    days: int = 3,
) -> EmailMessage:
    title = _short(title) or "ta leçon"
    lines = [f"Ta leçon **« {title} »** t'attend au tableau, là où tu l'as laissée."]
    if step:
        lines.append(f"Tu t'étais arrêté à l'étape {number} : « {_short(step, 80)} ».")
    elif number:
        lines.append(f"Tu t'étais arrêté à l'étape {number}.")
    mail = Mail(
        kind="reprendre",
        hello=_hello(name),
        lines=lines,
        button="Reprendre",
        link=link,
        after=["Tout ce que tu as déjà vu est gardé : on repart de là."],
        reason=f"Tu reçois cet e-mail parce que tu as laissé une leçon en cours il y a "
        f"{days} jours.",
        site=_url(public_url),
        preheader="Ta leçon t'attend là où tu l'as laissée.",
        unsubscribe=unsubscribe.page,
    )
    return _message(
        to,
        f"On reprend « {_short(title, 50)} » ?",
        mail,
        f"rappel-reprendre-{student_id}-{lesson}",
        unsubscribe.headers(),
    )
