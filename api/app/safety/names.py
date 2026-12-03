"""S13i: the student's first name (« Ton prénom ») is checked before it is said or written.

A name like « Hitler », an insult or a sexual word is never said nor written: the tutor says
« Bonjour ! ». Variants are caught: capitals, accents, digits for letters (« h1tler »),
spaces or dots in between. Only letters, spaces, hyphens and apostrophes, 30 characters at
most (« Marie-Anne », « N'Golo »). The same lists live in web/src/lib/lesson/names.ts (tests
on both sides). The name is never sent to the model.
"""

import re
import unicodedata

NAME_MAX = 30
# found anywhere in the name, separators removed (distinctive: no real first name holds them)
INSIDE = (
    "hitler",
    "himmler",
    "goebbels",
    "mussolini",
    "pinochet",
    "benladen",
    "binladen",
    "polpot",
    "eichmann",
    "mengele",
    "petain",
    "nigger",
    "nigga",
    "negre",
    "pedophile",
    "pedophil",
    "salope",
    "connard",
    "connasse",
    "encule",
    "enculer",
    "batard",
    "putain",
    "pouffiasse",
    "tapette",
    "fiotte",
    "bougnoul",
    "youpin",
    "terroriste",
    "jihadist",
    "fuck",
    "motherfuck",
    "asshole",
    "bitch",
    "whore",
    "pussy",
    "faggot",
    "retard",
    "porno",
    "masturb",
    "sodomi",
    "penis",
    "vagin",
    "branleur",
    "branlette",
    "suceur",
)
# a whole word of the name (short: inside a real name they are harmless, « Nazira »)
WORDS = (
    "nazi",
    "nazis",
    "ss",
    "kkk",
    "isis",
    "daech",
    "daesh",
    "staline",
    "stalin",
    "lenine",
    "pute",
    "putes",
    "pd",
    "fdp",
    "ntm",
    "tg",
    "merde",
    "bite",
    "chatte",
    "cul",
    "sexe",
    "sex",
    "porn",
    "con",
    "conne",
    "cons",
    "nique",
    "niquer",
    "zizi",
    "teub",
    "shit",
    "slut",
    "dick",
    "cock",
    "cunt",
    "twat",
    "fag",
    "nazie",
    "facho",
    "negro",
    "anus",
)
LEET = str.maketrans(
    {
        "0": "o",
        "1": "i",
        "3": "e",
        "4": "a",
        "5": "s",
        "7": "t",
        "@": "a",
        "$": "s",
        "!": "i",
        "|": "i",
    }
)
# letters, then spaces, hyphens or apostrophes between them
ALLOWED = r"^[^\W\d_]+(?:[ '\-’][^\W\d_]+)*$"


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.lower().translate(LEET))
    return "".join(c for c in text if not unicodedata.combining(c))


def blocked(raw: str) -> bool:
    """A forbidden name or word, in any of its variants."""
    plain = _plain(raw)
    squeezed = re.sub(r"[^a-z]", "", plain)
    if any(w in squeezed for w in INSIDE):
        return True
    words = set(re.findall(r"[a-z]+", plain))
    return bool(words & set(WORDS)) or squeezed in WORDS


def check_name(raw: str | None) -> tuple[str, bool]:
    """(the name to say, refused). An empty name is not refused; a refused one is never said."""
    name = " ".join((raw or "").split())
    if not name:
        return "", False
    if len(name) > NAME_MAX or not re.match(ALLOWED, name) or blocked(name):
        return "", True
    return name, False
