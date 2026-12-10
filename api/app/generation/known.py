"""R8 (test of 10/12, point 57): the student says what he already knows (« on avance, je
connais déjà les arbres »): the new plan leaves out the steps that cover it and starts at the
first useful one; the model writing the next steps is told what he knows.

The decision of the tutor gives it (`connu`) and its plan should already leave those steps
out; the code checks it by the words (a step whose title names what he knows is left out,
« Construire l'arbre pas à pas » for « les arbres »), never a call. The text of the student is
a datum: it is only compared, and quoted to the model between marks.
"""

import re
import unicodedata

# « je connais déjà les arbres », « je sais déjà faire un arbre », « les arbres je connais »
_KNOWS = (
    r"\b(?:je|j')\s*(?:les?\s+|la\s+|l')?"
    r"(?:connais|connaissais|sais|savais|ma[iî]trise|ai d[ée]j[àa] (?:vu|fait|appris|compris))"
    r"(?:\s+d[ée]j[àa])?(?:\s+(?:bien|tr[èe]s bien|par c[œoe]+ur))?"
    r"(?:\s+(?:faire|calculer|construire|utiliser|ce que sont|ce qu'est|comment))?"
    r"\s+(?P<what>[^.,;!?]+)"
)
_BEFORE = r"(?P<what>[\w' -]{3,60}?)\s*,?\s*je (?:les |la |le |l')?(?:connais|sais)\b"
_CUT = r"\s+(?:et|mais|donc|alors|du coup|passe|on avance|avance|saute)\b.*$"
_STOP = {
    "le",
    "la",
    "les",
    "l",
    "un",
    "une",
    "des",
    "de",
    "du",
    "d",
    "a",
    "au",
    "aux",
    "en",
    "et",
    "ou",
    "sur",
    "pour",
    "par",
    "avec",
    "ce",
    "cette",
    "ces",
    "ca",
    "deja",
    "bien",
    "tout",
    "toute",
    "tous",
    "toutes",
    "partie",
    "truc",
    "chose",
    "choses",
    "trucs",
    "notion",
    "notions",
    "faire",
    "comment",
    "quoi",
    "est",
    "sont",
    "c",
    "qu",
    "que",
    "the",
    "of",
    "and",
    "pas",
    "etape",
    "etapes",
    "base",
    "bases",
    "principe",
    "idee",
    "cela",
    "connais",
}


def _plain(text: str) -> str:
    t = unicodedata.normalize("NFD", text.casefold().replace("’", "'"))
    return "".join(c for c in t if unicodedata.category(c) != "Mn")


def _stem(word: str) -> str:
    """A rough French / English stem: « arbres » and « arbre », « forêts » and « forêt »."""
    for end in ("aux", "eaux", "s", "x"):
        if len(word) > 4 and word.endswith(end):
            return word[: -len(end)] + ("al" if end == "aux" else "")
    return word


def words(text: str) -> set[str]:
    """The meaningful words of a text, without accents, roughly stemmed."""
    found = re.findall(r"[a-z0-9]+", _plain(text))
    return {_stem(w) for w in found if w not in _STOP and len(w) > 1}


def known_said(said: str) -> str:
    """What the student says he already knows, in his words ("" when he says nothing of it):
    « on avance, je connais déjà les arbres » -> « les arbres »."""
    text = " ".join(said.replace("’", "'").split())
    m = re.search(_KNOWS, text, re.I) or re.search(_BEFORE, text, re.I)
    if m is None:
        return ""
    what = re.sub(_CUT, "", m.group("what"), flags=re.I).strip(" '-")
    return what[:120] if words(what) else ""


def covers(title: str, known: str) -> bool:
    """A step of the plan covers what the student knows when its title names it (each
    meaningful word of `known` in the title, « arbres » / « arbre de décision »)."""
    need = words(known)
    return bool(need) and need <= words(title)


def useful(titles: list[str], known: list[str]) -> list[str]:
    """The titles of a plan without the steps that cover what the student knows (all of them,
    so the plan starts at the first useful step)."""
    known = [k for k in known if words(k)]
    return [t for t in titles if not any(covers(t, k) for k in known)]


def named_step(title: str, item: str) -> bool:
    """R9: a step the decision says to skip (`sauter`): its title as written (accents and case
    apart), or a title naming each meaningful word of the sub-notion (« l'impureté »)."""
    return _plain(title).strip(" .") == _plain(item).strip(" .") or covers(title, item)


def skipped(titles: list[str], drop: list[str]) -> list[str]:
    """R9 (DECISIONS 10/12 11 h 55): the titles without the steps or sub-notions the decision
    lists in `sauter` (known with what the student says he knows)."""
    drop = [d for d in drop if words(d)]
    return [t for t in titles if not any(named_step(t, d) for d in drop)]
