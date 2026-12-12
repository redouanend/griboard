"""R19 (DECISIONS 11/12 02 h 10): the simple orders carried out by the code, without the model.

A sentence of the student is an order only when the WHOLE sentence, cleaned (lower case, no
accents nor punctuation, politeness and hesitation words taken out), is one of the orders
below, in 6 words at most: « efface le tableau », « plus lentement », « recommence l'étape 2 »…
Anything else (« Pourquoi tu as effacé l'étape 2 ? ») goes to the decision as before.

The browser has the same list (`web/src/lib/lesson/orders.ts`); both are tested on the same
table of cases (`tests/fixtures/ordres.json`). The browser acts on the final words only (never
on provisional ones), then tells the API (POST /generation/fil/{id}/ordre), which reads the
sentence again here (never trusts the name sent) and keeps its own state up to date.
"""

from __future__ import annotations

import re
import statistics
import unicodedata
from typing import Any

MAX_WORDS = 6
UNDO_WINDOW_MS = 10_000  # « remets » this soon after a direct order: maybe a false positive

# politeness and hesitation, taken out (longest first); the tutors' names too
FILLERS = (
    "est ce que tu pourrais",
    "est ce que tu peux",
    "s il vous plait",
    "s il te plait",
    "s te plait",
    "si te plait",
    "tu pourrais",
    "pourrais tu",
    "vous pouvez",
    "pouvez vous",
    "c est bon",
    "tu peux",
    "peux tu",
    "d accord",
    "vas y",
    "allez y",
    "un peu",
    "stp",
    "svp",
    "euhh",
    "euh",
    "heu",
    "hum",
    "hmm",
    "bon",
    "ben",
    "bah",
    "allez",
    "merci",
    "okay",
    "ok",
    "alors",
    "please",
    "oh",
    "ah",
    "dis",
    "hey",
    "maintenant",
    "lea",
    "hugo",
    "ines",
    "samuel",
    "gribou",
)

NUMBERS = {
    "un": 1,
    "une": 1,
    "deux": 2,
    "trois": 3,
    "quatre": 4,
    "cinq": 5,
    "six": 6,
    "sept": 7,
    "huit": 8,
    "neuf": 9,
    "dix": 10,
    "premiere": 1,
    "premier": 1,
    "1ere": 1,
    "1er": 1,
    "deuxieme": 2,
    "seconde": 2,
    "second": 2,
    "2e": 2,
    "2eme": 2,
    "troisieme": 3,
    "3e": 3,
    "3eme": 3,
    "quatrieme": 4,
    "4e": 4,
    "4eme": 4,
    "cinquieme": 5,
    "5e": 5,
    "5eme": 5,
    "sixieme": 6,
    "6e": 6,
    "6eme": 6,
    "septieme": 7,
    "7e": 7,
    "huitieme": 8,
    "8e": 8,
    "neuvieme": 9,
    "9e": 9,
    "dixieme": 10,
    "10e": 10,
}
_NUM = r"(?:\d{1,2}|un|une|deux|trois|quatre|cinq|six|sept|huit|neuf|dix)"
_ORD = (
    r"(?:premiere|premier|1ere|1er|deuxieme|seconde|second|2e|2eme|troisieme|3e|3eme|"
    r"quatrieme|4e|4eme|cinquieme|5e|5eme|sixieme|6e|6eme|septieme|7e|huitieme|8e|"
    r"neuvieme|9e|dixieme|10e)"
)
_GO = (
    r"(?:recommence|recommencer|reprends|reprend|refais|refaire|retourne|retourner|reviens|"
    r"revenir|va|vas|aller|on reprend|on recommence|on retourne|on revient|on va|repars)"
)

# R25 (test of 11/12, « Recommence la vallée »): « recommence / refais / réécris / redessine »
# followed by what to write again (1 to 4 words after an article): the code finds that element
# on the board and plays it again in place (web: `redrawTarget`); none: the step being played.
# A request for something new or different (« refais-le autrement », « refais un exemple »,
# « pourquoi on recommence ? ») is no order: it goes to the tutor's decision.
_REDO = (
    r"(?:recommence|recommencer|recommences|refais|refaire|refait|reecris|reecrire|reecrit|"
    r"redessine|redessiner|redessines|retrace|retracer)"
)
_NOT_REDO = (
    r"autrement|differemment|pourquoi|comment|avec|sans|mais|pas|plus|jamais|quoi|exemple|"
    r"etape|tout|depuis|debut|encore|autre|nouveau|nouvelle"
)
_REDRAW = (
    rf"(?!.*\b(?:{_NOT_REDO})\b){_REDO}(?: moi| nous)? "
    r"(?:le|la|l|les|ce|cet|cette|ces|ton|ta|tes|ma|mon|mes) "
    r"(?P<cible>[a-z0-9]+(?: [a-z0-9]+){0,3})"
)

# (order, value, pattern): the first one that matches the whole cleaned sentence; the same
# patterns, in the same order, in web/src/lib/lesson/orders.ts
PATTERNS: tuple[tuple[str, str, str], ...] = (
    (
        "effacer_schema",
        "",
        r"(?:efface|effacer|effaces|enleve|enlever|retire|retirer)(?: moi| nous)? "
        r"(?:le|la|ce|cette|ton|ta) (?:schema|dessin|figure|graphique|croquis)",
    ),
    (
        "effacer_tableau",
        "",
        r"(?:efface|effacer|effaces)(?: moi| nous)?(?: tout| ca| tout ca| le tableau| tout le "
        r"tableau| le tableau entier| ton tableau)?|(?:nettoie|nettoyer|vide|vider)(?: moi| nous)? "
        r"(?:le|ton|tout le) tableau|on efface(?: tout| le tableau| tout le tableau)?",
    ),
    (
        "sous_titres",
        "non",
        r"(?:enleve|enlever|retire|retirer|cache|cacher|coupe|couper|desactive|desactiver|"
        r"supprime|vire)(?: les| des)? sous titres?|(?:pas de|sans) sous titres?|sous titres? non",
    ),
    (
        "sous_titres",
        "oui",
        r"(?:(?:mets|met|remets|affiche|afficher|active|activer|montre)(?: les| des)? )?"
        r"sous titres?(?: oui)?",
    ),
    (
        "plein_ecran",
        "non",
        r"(?:quitte|quitter|sors|sortir|enleve|enlever|retire|ferme|desactive|coupe)(?: le| du)? "
        r"plein ecran|pas de plein ecran|plein ecran non",
    ),
    (
        "plein_ecran",
        "oui",
        r"(?:(?:mets|met|passe|passer|active|activer|ouvre)(?: le| en)? )?(?:en )?plein ecran",
    ),
    (
        "etape",
        "",
        # R32 (trial of 12/12): « l'étape numéro une », « la une », « la première »
        _GO
        + r"(?: a| au)?(?: l| la)? etape(?: numero| n)? "
        + _NUM
        + r"(?: depuis le debut| du debut)?|"
        + _GO
        + r"(?: a| au)? la "
        + _ORD
        + r"(?: etape)?(?: depuis le debut| du debut)?|"
        + _GO
        + r"(?: a| au)? la "
        + _NUM
        + r"(?: depuis le debut| du debut)?|"
        r"(?:recommence|recommencer|refais|refaire|reprends|reprend)(?: l| cette| la meme) etape"
        r"(?: depuis le debut| du debut)?|"
        r"(?:recommence|recommencer)(?: depuis le debut| du debut)?",
    ),
    ("redessiner", "", _REDRAW),
    (
        "precedente",
        "",
        r"(?:(?:reviens|revenir|retourne|retourner|va|vas|on revient|on retourne|repasse|recule)"
        r"(?: a)?(?: l| la)? (?:etape precedente|etape d avant|precedente))|etape precedente|"
        r"l etape d avant|precedent|precedente",
    ),
    (
        "suivante",
        "",
        r"(?:(?:passe|passons|passer|on passe|va|vas|aller|allons|on va)(?: a)?(?: l| la)? "
        r"(?:etape suivante|suite|suivante))|etape suivante|suivant|suivante|la suite",
    ),
    (
        "remettre",
        "",
        r"(?:remets|remet|remettre|remettez|annule|annuler|annulez|defais|defaire)(?: le| la| les|"
        r" ca| tout| moi ca| le tableau| comme avant| tout comme avant| ce que tu as efface)?",
    ),
    (
        "ralentir",
        "",
        r"ralentis|ralentir|ralentit|ralentissez|(?:parle |va |vas |explique )?(?:plus "
        r"(?:lentement|doucement|lent)|moins vite|lentement|doucement)|(?:tu )?(?:vas|va|parles|"
        r"parle) trop vite|trop vite",
    ),
    (
        "accelerer",
        "",
        r"accelere|accelerer|accelerez|(?:parle |va |vas |explique )?(?:plus vite|plus "
        r"rapidement|plus rapide|moins lentement)|(?:tu )?(?:vas|va|parles|parle) trop lentement|"
        r"trop lent|trop lentement",
    ),
    (
        "pause",
        "",
        r"pause|stop|arrete|arrete toi|arretez|attends|attend|attendez|(?:fais|faites|on fait|"
        r"mets|met) (?:une |en )?pause|mets toi en pause|une seconde|deux secondes|une minute",
    ),
    (
        "reprendre",
        "",
        r"reprends|reprend|reprendre|reprenez|continue|continuer|continuez|on reprend|"
        r"on continue|on y va|tu continues",
    ),
    (
        "repeter",
        "",
        r"repete|repeter|repetes|repetez|redis|redire|redis le|redis ca|repete ca|repete le|"
        r"repete la phrase|repete la derniere phrase|encore une fois|une autre fois",
    ),
)
NAMES = (
    "effacer_tableau",
    "effacer_schema",
    "remettre",
    "ralentir",
    "accelerer",
    "pause",
    "reprendre",
    "etape",
    "redessiner",
    "suivante",
    "precedente",
    "repeter",
    "plein_ecran",
    "sous_titres",
)


def clean(text: str) -> str:
    """Lower case, no accents nor punctuation, no politeness nor hesitation words."""
    low = unicodedata.normalize("NFD", (text or "").lower().replace("œ", "oe"))
    low = "".join(c for c in low if not unicodedata.combining(c))
    low = " ".join(re.sub(r"[^a-z0-9]+", " ", low).split())
    padded = f" {low} "
    for filler in FILLERS:
        while f" {filler} " in padded:
            padded = padded.replace(f" {filler} ", " ")
    return " ".join(padded.split())


def match(text: str) -> dict[str, Any] | None:
    """The order the whole sentence gives ({"ordre", "etape"?, "valeur"?}), or None."""
    words = clean(text)
    if not words or len(words.split()) > MAX_WORDS:
        return None
    for name, value, src in PATTERNS:
        found = re.fullmatch(f"(?:{src})", words)  # a pattern of ours (re caches it)
        if not found:
            continue
        out: dict[str, Any] = {"ordre": name}
        if name == "redessiner":
            out["cible"] = found.group("cible")
        if name == "etape":
            out["etape"] = next(
                (_number(w) for w in words.split() if _number(w) is not None), 0
            )  # 0: the step being played
        if value:
            out["valeur"] = value
        return out
    return None


def _number(word: str) -> int | None:
    if word.isdigit():
        return int(word)
    return NUMBERS.get(word)


def summary(orders: list[dict], to_model: int) -> dict[str, Any]:
    """`/cout`: the direct orders, the interventions sent to the model, the time from the end
    of the speech to the action, and « remets » within 10 s of a direct order."""
    times = [o["delai_ms"] for o in orders if isinstance(o.get("delai_ms"), int)]
    by: dict[str, int] = {}
    for o in orders:
        by[o["ordre"]] = by.get(o["ordre"], 0) + 1
    return {
        "ordres_directs": len(orders),
        "ordres_par_nom": by,
        "interventions_modele": to_model,
        "ordre_delai_ms": int(statistics.median(times)) if times else None,
        "ordre_delai_max_ms": max(times) if times else None,
        "remis_apres_ordre": sum(1 for o in orders if o.get("remis_apres_ordre")),
    }
