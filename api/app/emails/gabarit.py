"""A1: the one HTML template of the e-mails sent to the students, direction « Le tableau »
(Redouane, 15/12): a black board at the top with its title in chalk and Gribou, then the text
on cream paper, a turquoise pill button, the link in clear, a grey footer. The alerts to the
admin (`[Griboard] …`) stay plain and never use it.

Mail clients are picky, so the page is built the old way: nested tables, every style inline
(the `<style>` block only adds the web font and the dark mode for the clients that read them),
560 px wide at most. Gmail and Outlook show neither the site's fonts nor an SVG: the board is
one PNG per kind of e-mail (`bandeaux.py`, served by the site from /mails/<kind>.png, an
absolute address built from PUBLIC_URL). Its cell keeps the board's colour and its `alt` is the
title in cream: with the images blocked, the title stays readable. The first name is never in
an image: it is the first line of the body. Every e-mail also has its plain text version.

Every value is escaped here: a first name or a link never adds markup. `**word**` in a line is
written in bold (and as the word alone in the plain text).
"""

import re
from dataclasses import dataclass, field
from html import escape

from app.emails import bandeaux

PAPER = "#fbf8f1"
BOARD = "#23403a"
LEDGE = "#8a6a46"
CHALK = "#f5f1e6"
INK = "#1f2a2b"
ACCENT = "#0e8c96"
MUTED = "#6f7a7b"
WIDTH = bandeaux.WIDTH
BANNER_H = bandeaux.HEIGHT
HAND = "Caveat, 'Segoe Print', 'Bradley Hand', 'Comic Sans MS', cursive"
SANS = "Lexend, system-ui, -apple-system, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
SIGNATURE = "Gribou, de Griboard"
_BOLD = r"\*\*(.+?)\*\*"  # **word**
UNSUBSCRIBE = "Tu ne veux plus de rappels ?"  # A2: the reminders' footer
UNSUBSCRIBE_LINK = "Me désinscrire en un clic"


@dataclass(frozen=True)
class Mail:
    """What one e-mail says; `html` and `text` lay it out."""

    kind: str  # its banner (bandeaux.TITLES): web/public/mails/<kind>.png
    hello: str  # « Salut Inès ! » (the first name is never in the image)
    lines: list[str]  # the paragraphs before the button
    button: str  # the label of the button
    link: str  # where the button goes (also written in clear)
    after: list[str] = field(default_factory=list)  # the paragraphs after the button
    reason: str = ""  # the footer: why this e-mail was sent
    site: str = ""  # the public address of the site (banner, footer link)
    preheader: str = ""  # the hidden line most clients show next to the subject
    # A2: the reminders only: the one-click unsubscribe link (signed, no sign-in needed)
    unsubscribe: str = ""

    @property
    def title(self) -> str:
        return bandeaux.TITLES[self.kind]


def banner_url(site: str, kind: str) -> str:
    return f"{site.rstrip('/')}/mails/{kind}.png"


def _rich(line: str) -> str:
    return re.sub(_BOLD, r"<b>\1</b>", escape(line))


def _plain(line: str) -> str:
    return re.sub(_BOLD, r"\1", line)


def _p(line: str, size: int = 16, color: str = INK, margin: str = "0 0 16px") -> str:
    return (
        f'<p style="margin:{margin};font-family:{SANS};font-size:{size}px;'
        f'line-height:1.6;color:{color};">{_rich(line)}</p>'
    )


def _site_label(site: str) -> str:
    return site.removeprefix("https://").removeprefix("http://").rstrip("/")


def html(mail: Mail) -> str:
    link = escape(mail.link, quote=True)
    site = (mail.site or "").rstrip("/")
    title = escape(mail.title)
    font = (
        f"@font-face{{font-family:Lexend;src:url({escape(site, quote=True)}/fonts/"
        "Lexend-Variable.ttf) format('truetype');font-weight:300 700;}"
        if site
        else ""
    )
    image = (
        f'<img src="{escape(banner_url(site, mail.kind), quote=True)}" width="{WIDTH}" '
        f'height="{BANNER_H}" alt="{title}" style="display:block;width:100%;max-width:{WIDTH}px;'
        f"height:auto;border:0;outline:none;text-decoration:none;font-family:{HAND};"
        f'font-size:34px;font-weight:700;line-height:1.3;color:{CHALK};">'
        if site
        else f'<div style="padding:28px;font-family:{HAND};font-size:40px;color:{CHALK};">'
        f"{title}</div>"
    )
    footer_site = (
        f'<a href="{escape(site, quote=True)}" style="color:{MUTED};text-decoration:underline;">'
        f"{escape(_site_label(site))}</a>"
        if site
        else ""
    )
    preheader = (
        '<div style="display:none;max-height:0;overflow:hidden;mso-hide:all;'
        f'font-size:1px;line-height:1px;color:{PAPER};opacity:0;">{escape(mail.preheader)}</div>'
        if mail.preheader
        else ""
    )
    reason = (
        f'<br><span class="gb-muted" style="color:{MUTED};">{escape(mail.reason)}</span>'
        if mail.reason
        else ""
    )
    if mail.unsubscribe:
        reason += (
            f'<br><span class="gb-muted" style="color:{MUTED};">{escape(UNSUBSCRIBE)} '
            f'<a href="{escape(mail.unsubscribe, quote=True)}" style="color:{MUTED};'
            f'text-decoration:underline;">{escape(UNSUBSCRIBE_LINK)}</a></span>'
        )
    return (
        "<!DOCTYPE html>"
        '<html lang="fr"><head>'
        '<meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1">'
        '<meta name="color-scheme" content="light dark">'
        '<meta name="supported-color-schemes" content="light dark">'
        f"<title>{title}</title>"
        # an addition only: every style is inline; the font and the dark mode where read
        f"<style>{font}"
        "@media (prefers-color-scheme: dark){"
        ".gb-bg{background:#121a19 !important;}"
        ".gb-paper{background:#1c2625 !important;}"
        ".gb-ink,.gb-ink p,.gb-ink b{color:#f3efe4 !important;}"
        ".gb-muted,.gb-muted p,.gb-muted a{color:#b4bfbe !important;}"
        "}</style>"
        "</head>"
        f'<body class="gb-bg" style="margin:0;padding:0;background:#ece8df;'
        '-webkit-text-size-adjust:100%;">'
        f"{preheader}"
        '<table role="presentation" class="gb-bg" width="100%" cellpadding="0" '
        'cellspacing="0" border="0" style="background:#ece8df;">'
        '<tr><td align="center" style="padding:24px 10px;">'
        '<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" '
        f'style="max-width:{WIDTH}px;width:100%;border-radius:14px;overflow:hidden;'
        f'background:{PAPER};">'
        # the board (one image; its colour and its alt when images are blocked)
        f'<tr><td bgcolor="{BOARD}" style="background:{BOARD};padding:0;'
        f'border-bottom:0;">{image}</td></tr>'
        # the body, on cream paper
        f'<tr><td class="gb-paper gb-ink" bgcolor="{PAPER}" style="background:{PAPER};'
        'padding:22px 28px 8px;">'
        f"{_p(mail.hello)}{''.join(_p(x) for x in mail.lines)}"
        # the button (a table cell: Outlook keeps its colour)
        '<table role="presentation" cellpadding="0" cellspacing="0" border="0" '
        'style="margin:6px 0 18px;"><tr>'
        f'<td align="center" bgcolor="{ACCENT}" style="border-radius:999px;background:{ACCENT};">'
        f'<a href="{link}" target="_blank" style="display:inline-block;padding:14px 26px;'
        f"font-family:{SANS};font-size:15px;font-weight:600;color:#ffffff;"
        f'text-decoration:none;border-radius:999px;">{escape(mail.button)}</a>'
        "</td></tr></table>"
        # the link in clear (clients that strip the button)
        f'<p class="gb-muted" style="margin:0 0 18px;font-family:{SANS};font-size:12px;'
        f'line-height:1.5;color:{MUTED};">Le bouton ne marche pas ? Copie ce lien :<br>'
        f'<a href="{link}" style="color:{ACCENT};word-break:break-all;">'
        f"{escape(mail.link)}</a></p>"
        f'<div class="gb-muted">{"".join(_p(x, 13, MUTED) for x in mail.after)}</div>'
        "</td></tr>"
        # the footer
        f'<tr><td class="gb-paper gb-muted" bgcolor="{PAPER}" style="background:{PAPER};'
        'padding:4px 28px 24px;">'
        f'<p style="margin:0;font-family:{SANS};font-size:12px;line-height:1.5;color:{MUTED};">'
        f"{escape(SIGNATURE)}{' · ' + footer_site if footer_site else ''}{reason}</p>"
        "</td></tr>"
        "</table></td></tr></table></body></html>"
    )


def text(mail: Mail) -> str:
    """The plain text version (the same words, the link alone on its line)."""
    parts = [mail.hello, *(_plain(x) for x in mail.lines)]
    parts.append(f"{mail.button} :\n{mail.link}")
    parts += [_plain(x) for x in mail.after]
    footer = SIGNATURE + (f" · {_site_label(mail.site)}" if mail.site else "")
    footer += f"\n{mail.reason}" if mail.reason else ""
    if mail.unsubscribe:
        footer += f"\n{UNSUBSCRIBE} {UNSUBSCRIBE_LINK} :\n{mail.unsubscribe}"
    parts.append(footer)
    return "\n\n".join(parts)
