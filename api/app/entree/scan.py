"""D1: what the code finds in a document by itself, before (or without) any model call.

- `is_poll` / `strip_polls`: live polls of a lecture (Wooclap, Vevox, Mentimeter, Slido,
  Kahoot, « Let's vote », vote codes) are never exercises, and their raw text is never shown.
- `number_of`: the number an exercise carries in the document (« Exercice 6 » -> "6"), never
  its rank; `said_name`: how the tutor names it.
- `find_exercises`: the numbered exercise headings of a document with text (a TD), with their
  pages: the choice card is shown at once and only the pages of the chosen exercise (and the
  page before it: its notations) are read by the model.
- `notion_of`: the notion a request names (« c'est quoi le bagging ? » -> "bagging");
  `notion_pages`: the pages of a course about it (and the page before each run: what it
  depends on); `outline`: the other notions of the course (the end card).
- `subset`: a document reduced to some pages (copies: the whole stays available).
Nothing here is logged.
"""

import re
import unicodedata
from dataclasses import dataclass, field, replace

from app.entree.files import Document

# --- live polls ----------------------------------------------------------------------------------

POLL = (
    r"(?i)wooclap|vevox|mentimeter|menti\.com|slido|kahoot|socrative|klaxoon|"
    r"let'?s vote|participants? (?:have|has) already answered|"
    r"% (?:of|des) participants|(?:use|enter|utilise[zr]?|entre[zr]?) (?:the|le) code|"
    r"code (?:de vote|de participation|d'événement)|vote[zr]? (?:sur|on|at)\b|"
    r"qcm de (?:séance|cours en direct)|sondage en direct"
)


def is_poll(text: str) -> bool:
    """A live poll of a lecture (its statement or title), not an exercise."""
    return re.search(POLL, text or "") is not None


def strip_polls(text: str) -> str:
    """The text without the lines of a live poll (never shown nor given as a source)."""
    if not is_poll(text):
        return text
    kept = [line for line in text.split("\n") if not is_poll(line)]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(kept)).strip()


# --- exercise numbers ----------------------------------------------------------------------------

NUMBER = (
    r"(?i)\b(?:exercices?|exercises?|exos?|ex\.|probl[eè]mes?|problems?)\s*"
    r"(?:n\s*[°ºo]\.?\s*)?(\d{1,3}[a-z]?)\b"
)
HEADING = r"(?i)^\s*(?:exercice|exercise|exo|probl[eè]me|problem)\s*(?:n\s*[°ºo]\.?\s*)?(\d{1,3})\b"


def number_of(title: str, statement: str = "") -> str:
    """The number written in the document (« Exercice 6 » -> "6"; "" when there is none)."""
    for text in (title, (statement or "").strip().split("\n", 1)[0]):
        m = re.search(NUMBER, text or "")
        if m:
            return m.group(1)
    return ""


def said_name(title: str, number: str, rank: int) -> str:
    """How the tutor names the exercise: its number in the document, else its title, else
    its rank (the last resort, 1-based)."""
    if number:
        return f"l'exercice {number}"
    clean = re.sub(r"\s+", " ", title or "").strip()
    if clean and clean.lower() not in ("exercice", "exercise"):
        return f"l'exercice « {clean[:60]} »"
    return f"l'exercice {rank + 1}"


@dataclass
class Found:
    """An exercise heading found by the code (`find_exercises`)."""

    number: str
    title: str
    page: int  # the page of its heading
    pages: list[int] = field(default_factory=list)  # its pages (heading page first)
    start: str = ""  # its first characters (the choice card)

    def public(self, index: int) -> dict:
        return {"index": index, "title": self.title, "start": self.start, "number": self.number}


TEXT_KINDS = ("pdf", "docx", "pptx", "texte", "web")
START_CHARS = 180


def find_exercises(doc: Document) -> list[Found]:
    """The numbered exercises of a document with text, in page order (one per number; a page
    listing three headings or more with little text is a table of contents: skipped). Fewer
    than two: [] (nothing to choose)."""
    if doc.kind not in TEXT_KINDS:
        return []
    heads: list[tuple[int, int, str, str, str]] = []  # (page, line rank, number, title, start)
    for page in doc.pages:
        lines = [line.strip() for line in (page.text or "").split("\n") if line.strip()]
        here = []
        for rank, line in enumerate(lines):
            m = re.match(HEADING, line)
            if m:
                rest = " ".join(lines[rank + 1 : rank + 6])
                here.append((page.number, rank, m.group(1), line[:120], rest[:START_CHARS]))
        letters = sum(len(line) for line in lines)
        if len(here) >= 3 and letters < 120 * len(here):  # a table of contents
            continue
        heads += here
    seen: set[str] = set()
    unique = []
    for head in heads:
        if head[2] not in seen:
            seen.add(head[2])
            unique.append(head)
    if len(unique) < 2:
        return []
    numbers = [p.number for p in doc.pages]
    out: list[Found] = []
    for i, (page, _, number, title, start) in enumerate(unique):
        if i + 1 < len(unique):
            nxt_page, nxt_rank = unique[i + 1][0], unique[i + 1][1]
            last = nxt_page if nxt_rank > 2 else max(page, nxt_page - 1)
        else:
            last = page + 2
        pages = [n for n in numbers if page <= n <= last][:4] or [page]
        out.append(Found(number, title, page, pages, start))
    return out


def exercise_pages(found: Found, doc: Document) -> list[int]:
    """The pages read for the chosen exercise: its own and the page before (its notations)."""
    numbers = {p.number for p in doc.pages}
    before = [found.page - 1] if found.page - 1 in numbers else []
    return before + found.pages


# --- a notion of a course ------------------------------------------------------------------------

ASK = (
    r"(?i)^\s*(?:dis[- ]moi\s+)?(?:"
    r"c'?\s*est\s+quoi|qu'?\s*est[- ]ce\s+qu[e']?|qu'?est[- ]ce\s+qu[e']?|"
    r"explique[sz]?(?:[- ]moi)?|r[ée]-?explique[sz]?(?:[- ]moi)?|"
    r"d[ée]finis|d[ée]finition\s+(?:de\s+la|de\s+l'|du|des|de|d')|"
    r"comment\s+(?:marche|fonctionne(?:nt)?)|"
    r"je\s+(?:ne\s+)?comprends?\s+pas|aide[- ]moi\s+(?:à|a)\s+comprendre|"
    r"what\s+is|what\s+are|explain(?:\s+me)?|how\s+does"
    r")\s+(.+)$"
)
LEADING = (
    r"(?i)^(?:(?:ce\s+que\s+c'est\s+que|ce\s+qu'est)\s+)?"
    r"(?:les|le|la|l'|l’|une|un|des|du|de\s+la|de\s+l'|de|d'|the|an|a)(?:\s+|(?<=['’]))"
)
TRAILING = (
    r"(?i)\s*(?:dans|du|de|in|from)\s+(?:ce|le|mon|the|my|this)\s+(?:cours|document|pdf|course|"
    r"chapitre|chapter|poly)\b.*$|\s*(?:stp|svp|please|s'il te pla[iî]t)\b.*$|[\s?!.:;,]+$"
)
NOTION_MAX = 80


def notion_of(request: str) -> str:
    """The notion a request names (« c'est quoi le bagging ? » -> "bagging"), "" when the
    request is not about one notion (« fais l'exercice 6 », a statement)."""
    text = re.sub(r"\s+", " ", request or "").strip()
    if not text or len(text) > 200 or re.search(NUMBER, text):
        return ""
    m = re.match(ASK, text)
    if not m:
        return ""
    notion = re.sub(TRAILING, "", m.group(1)).strip()
    notion = re.sub(LEADING, "", notion, count=1).strip()
    notion = re.sub(TRAILING, "", notion).strip(" «»\"'")
    if len(notion) < 2 or len(notion) > NOTION_MAX:
        return ""
    return notion


STOP = {
    "les",
    "des",
    "une",
    "the",
    "and",
    "for",
    "with",
    "dans",
    "pour",
    "par",
    "sur",
    "avec",
    "est",
    "que",
    "qui",
    "aux",
    "son",
    "ses",
    "how",
    "what",
    "this",
    "that",
    "cours",
}


def _plain(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    return "".join(c for c in text if not unicodedata.combining(c))


def _words(notion: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", _plain(notion))
    out = [w for w in words if len(w) >= 3 and w not in STOP] or words
    return [_singular(w) for w in out]


def _singular(word: str) -> str:
    """A plural brought back to a prefix of its singular (the match is by prefix): « forêts »
    -> « foret », R9: « réseaux » -> « reseau », « normaux » -> « norma » (normal), « jeux »."""
    if len(word) > 4 and word.endswith("s"):
        return word[:-1]
    if len(word) > 4 and word.endswith(("eaux", "eux")):
        return word[:-1]
    if len(word) > 4 and word.endswith("aux"):
        return word[:-2]
    return word


def _mentions(text: str, words: list[str]) -> bool:
    plain = _plain(text)
    return bool(words) and all(re.search(r"\b" + re.escape(w), plain) for w in words)


PART_MAX_PAGES = 12  # pages read for one notion (the course runs about it, the page before)


def notion_variants(notion: str) -> list[str]:
    """R3: the ways a notion may be named in its course: as written, then the term in
    parentheses (« Forêts aléatoires (random forests) »: the course's own term), then the
    words outside them."""
    out = [notion]
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", notion)
    if m:
        out += [m.group(2).strip(), m.group(1).strip()]
    return [v for v in dict.fromkeys(out) if v]


def notion_pages(doc: Document, notion: str) -> list[int]:
    """The pages of a course about `notion` (its text names it), with the page before each
    run of such pages (what it depends on), PART_MAX_PAGES at most (the longest runs kept
    first); [] when no page names it. R3: a notion « French (English) » is looked for under
    each of its names (`notion_variants`)."""
    for variant in notion_variants(notion):
        found = _notion_pages(doc, variant)
        if found:
            return found
    return []


def _notion_pages(doc: Document, notion: str) -> list[int]:
    words = _words(notion)
    numbers = [p.number for p in doc.pages]
    core = [p.number for p in doc.pages if p.text and _mentions(p.text, words)]
    if not core:
        return []
    runs: list[list[int]] = []
    for n in core:
        if runs and numbers.index(n) == numbers.index(runs[-1][-1]) + 1:
            runs[-1].append(n)
        else:
            runs.append([n])
    chosen: set[int] = set()
    for run in sorted(runs, key=len, reverse=True):
        k = numbers.index(run[0])
        piece = ([numbers[k - 1]] if k > 0 else []) + run
        if len(chosen | set(piece)) > PART_MAX_PAGES:
            if not chosen:
                chosen = set(piece[:PART_MAX_PAGES])
            continue
        chosen |= set(piece)
    return [n for n in numbers if n in chosen]


def first_pages(doc: Document, names: list[str], pages: list[int], n: int) -> list[int]:
    """C4: the start of a notion's part, read before the rest: its first `n` pages that name
    the notion (under any of `names`: the request's words, the course's term) and the pages
    between them; the page before the notion (what it depends on) goes with the rest. All the
    pages when `n` <= 0 or when at most one page would be left (nothing to gain)."""
    if n <= 0:
        return list(pages)
    by = {p.number: p for p in doc.pages}
    words = [_words(v) for name in names if name for v in notion_variants(name)]
    words = [w for w in words if w]

    def names_it(number: int) -> bool:
        page = by.get(number)
        return bool(page and page.text and any(_mentions(page.text, w) for w in words))

    out: list[int] = []
    seen = 0
    for number in pages:
        if names_it(number):
            seen += 1
        elif not seen:
            continue  # the page before: read with the rest
        out.append(number)
        if seen >= n:
            break
    if not seen:  # found by its titles only (another language): the first pages by place
        out = list(pages[: n + 1])
    if len(pages) - len(out) <= 1:
        return list(pages)
    return out


GENERIC = {
    "definition",
    "formal definition",
    "rationale",
    "limitations",
    "limites",
    "advantages",
    "avantages",
    "disadvantages",
    "inconvenients",
    "exemple",
    "exemples",
    "example",
    "examples",
    "introduction",
    "conclusion",
    "sommaire",
    "plan",
    "summary",
    "outline",
    "credits",
    "references",
    "bibliographie",
    "questions",
    "rappel",
    "rappels",
    "objectifs",
    "exercice",
    "exercices",
    "exercise",
    "exercises",
    "annexe",
    "merci",
    "thank you",
}
OUTLINE_MAX = 5


def _title_lines(text: str) -> list[str]:
    lines = [re.sub(r"\s+", " ", line).strip() for line in (text or "").split("\n")]
    lines = [line for line in lines if line]
    return [
        line
        for line in lines[:2]
        if 3 <= len(line) <= 40
        and len(line.split()) <= 5
        and re.search(r"[=<>{}()\[\]|]|\d", line) is None
        and re.search(r"\b(?:and|et|de|of|the|des|du)$", line, re.IGNORECASE) is None
        and not is_poll(line)
    ]


def _titles(doc: Document, notion: str) -> tuple[dict[str, tuple[int, str]], dict[str, int]]:
    """The title lines of the pages (generic ones and the notion's own apart): key -> (first
    page, title as written), and key -> how many pages it heads."""
    words = {w for v in notion_variants(notion) for w in _words(v)}
    first: dict[str, tuple[int, str]] = {}
    count: dict[str, int] = {}
    for p in doc.pages:
        for line in _title_lines(p.text):
            key = _plain(line).strip(" ?!.:")
            if key in GENERIC or set(_words(line)) <= words:
                continue
            count[key] = count.get(key, 0) + 1
            first.setdefault(key, (p.number, line.strip(" :")))
    return first, count


CANDIDATES_MAX = 40  # R3: titles given to the model that names the notions of the course


def outline_candidates(doc: Document, notion: str) -> list[str]:
    """R3: every title of the course's pages, in the course's order, with the number of pages
    it heads when more than one (« Bagging (3 pages) »): the model picks the real notions."""
    first, count = _titles(doc, notion)
    ordered = sorted(first.items(), key=lambda kv: kv[1][0])[:CANDIDATES_MAX]
    return [
        title + (f" ({count[key]} pages)" if count[key] > 1 else "") for key, (_, title) in ordered
    ]


def outline(doc: Document, notion: str, near: list[int]) -> list[str]:
    """Other notions of the course (titles of its pages: those heading two pages or more
    first, a lone title when there are too few), the closest to the pages `near` first,
    OUTLINE_MAX at most: offered on the end card of a notion lesson (R3: until the model
    names them, `app.entree.notions`)."""
    numbers = [p.number for p in doc.pages]
    first, count = _titles(doc, notion)
    if not first:
        return []
    anchor = [numbers.index(n) for n in near if n in numbers] or [0]

    def distance(item: tuple[int, str]) -> int:
        k = numbers.index(item[0])
        return min(abs(k - a) for a in anchor)

    repeated = [v for k, v in first.items() if count[k] >= 2]
    pool = repeated if len(repeated) >= 3 else list(first.values())
    ranked = sorted(pool, key=distance)
    return [title for _, title in ranked[:OUTLINE_MAX]]


# --- a part of a document ------------------------------------------------------------------------


def subset(doc: Document, pages: list[int]) -> Document:
    """The document reduced to `pages` (page copies: the whole document stays as it is)."""
    wanted = set(pages)
    kept = [replace(p) for p in doc.pages if p.number in wanted]
    return replace(
        doc,
        pages=kept,
        text_only=[n for n in doc.text_only if n in wanted],
        note="",
    )
