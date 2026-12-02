"""S09 / S09b: the reading of a photo or PDF of an exercise (prompt docs/PROMPT_LECTURE.md).

S09b: the text the code extracted from a PDF page is never rewritten by the model. It goes
into the statement as it is (spaces and hyphenated line breaks cleaned). The model only:
- transcribes the pages sent as images (photo, scan, formulas badly extracted) into `pages`;
- cuts the document into exercises with markers (`start` / `end`: a few words copied from the
  text), and the correction of each exercise when the document has one (kept apart, never
  shown to the student);
- describes the figures, lists the data.
S09c: the model classes each block of the document (`blocks`, by markers): `exercice` (a
statement to solve), `cours` (notions, definitions, the teacher's slides), `correction` (the
solution of one exercise, joined to it) or `autre` (credits, page numbers...). Only the
`exercice` blocks become exercises (and the choice card); the `cours` blocks are the course of
the document, given to the lessons « Mon exercice » as their source. Coverage is computed on
every block.
The code then assembles the text of the document (extracted pages + transcriptions) and cuts it
at the markers (`assemble`). Coverage: the final text must hold at least COVERAGE_MIN of the
characters extracted by the code (headers and page numbers aside).

Calls (`Reader.read`): ROLE_LECTURE (Haiku) reads. A refused formula (after `latex.convert`),
an answer that is not the JSON, or a coverage too low: one more Haiku try with the error
message. Then ROLE_ESCALADE (Sonnet, low effort) reads, with exactly the same pages, only if
Haiku had a doubt, its call failed, or its second try still has a refused formula or no JSON.
A coverage still too low: the raw extracted text is the statement (`fallback`).
Everything in the document is data: the text cannot close its `<document>` tag and the answer
is only a JSON (never acted upon). Each call is a `CallRecord` (role `lecture` /
`lecture:escalade`, attempt `lecture:<pages>p:<images>i`). Nothing of the content is logged.
"""

import json
import re
import unicodedata
from bisect import bisect_left
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import Any, Literal

from pydantic import AliasChoices, BaseModel, Field, ValidationError

from app.entree.files import Document, Page
from app.entree.latex import convert
from app.generation.journal import CallRecord
from app.providers.llm import LLMMessage, LLMResponse, request_for
from app.providers.registry import ModelSpec, Usage, cost
from app.scenario.tex import inline_formulas, tex_errors

PROMPT_FILE = Path(__file__).resolve().parents[3] / "docs" / "PROMPT_LECTURE.md"
READING_MARK = "Tu lis la photo, le scan ou le PDF d'un exercice"  # the simulated LLM knows it
READ_MAX_TOKENS = 6000
TRANSCRIBE = (
    "photo",
    "scan",
    "formules",
    "image",
)  # S10: "image" embedded in Word / slides  # pages whose text the model writes from the image
COVERAGE_MIN = 0.95
SOURCE_MAX = 40000  # characters of a course document given to a lesson « Une notion »
CONTEXT_MAX = 1500  # characters before the first exercise added to its statement


# --- the model's answer --------------------------------------------------------------------------


class Span(BaseModel):
    start: str = Field(default="", max_length=600)
    end: str = Field(default="", max_length=600)


class PageText(BaseModel):
    page: int
    text: str = Field(default="", max_length=20000)


KINDS = ("exercice", "cours", "correction", "autre")


class Marks(BaseModel):
    """S09c: one block of the document (an old answer without `kind`: an exercise)."""

    kind: Literal["exercice", "cours", "correction", "autre"] = "exercice"
    title: str = Field(default="Exercice", max_length=120)
    start: str = Field(default="", max_length=600)
    end: str = Field(default="", max_length=600)
    data: list[str] = Field(default_factory=list, max_length=60)
    figures: list[str] = Field(default_factory=list, max_length=20)
    correction: Span | None = None  # an exercise: the span of its correction (S09b)
    exercise: int | None = None  # a correction block: the number of its exercise (1, 2…)


class Doubt(BaseModel):
    flag: bool = False
    reason: str = Field(default="", max_length=400)


class Answer(BaseModel):
    pages: list[PageText] = Field(default_factory=list, max_length=20)
    blocks: list[Marks] = Field(
        min_length=1, max_length=40, validation_alias=AliasChoices("blocks", "exercises")
    )
    doubt: Doubt = Field(default_factory=Doubt)


# --- the reading the lesson gets -----------------------------------------------------------------


class Exercise(BaseModel):
    title: str = Field(default="Exercice", max_length=120)
    statement: str = Field(min_length=1)
    data: list[str] = Field(default_factory=list)
    figures: list[str] = Field(default_factory=list)
    correction: str = ""  # S09b: kept apart, never shown to the student


class Reading(BaseModel):
    exercises: list[Exercise] = Field(min_length=1)
    doubt: Doubt = Field(default_factory=Doubt)
    context: str = ""  # text before the first block (general instructions...)
    course: str = ""  # S09c: the `cours` blocks, source of the lessons « Mon exercice »
    text: str = ""  # the whole text of the document (source of a lesson « Une notion »)
    coverage: float = 1.0  # part of the extracted characters kept in the exercises
    fallback: bool = False  # the raw extracted text, the cut failed


def lesson_statement(ex: Exercise, context: str = "") -> str:
    """The statement given to the lesson: the text, its data and its figures described (the
    general instructions before the exercises too, when short)."""
    parts = [context.strip()] if context.strip() and len(context) <= CONTEXT_MAX else []
    parts.append(ex.statement.strip())
    if ex.data:
        parts.append("Données : " + " ; ".join(d.strip() for d in ex.data if d.strip()))
    for fig in ex.figures:
        if fig.strip():
            parts.append(f"Figure (décrite) : {fig.strip()}")
    return "\n\n".join(parts)


@lru_cache
def reading_prompt(path: Path = PROMPT_FILE) -> str:
    text = path.read_text(encoding="utf-8").replace("\r\n", "\n")
    _, sep, body = text.partition("\n---\n")
    return (body if sep else text).strip() + "\n"


def to_transcribe(page: Page) -> bool:
    return page.image is not None and page.reason in TRANSCRIBE


KIND_NAMES = {  # S10
    "image": "photo",
    "pdf": "PDF",
    "docx": "document Word",
    "pptx": "diapositives",
    "texte": "texte",
    "web": "page web",
    "video": "résumé d'une vidéo",
}


def reading_message(doc: Document) -> LLMMessage:
    """One user message: the page images, then every page (extracted text, data in tags)."""
    images = [p for p in doc.pages if p.image is not None]
    write = [p.number for p in doc.pages if to_transcribe(p)]
    kept = [p.number for p in doc.pages if p.text and not to_transcribe(p)]
    lines = [f"Document : {KIND_NAMES.get(doc.kind, 'document')}, {len(doc.pages)} page(s)."]
    if images:
        lines.append("Images, dans l'ordre : pages " + ", ".join(str(p.number) for p in images))
    if kept:
        lines.append(
            "Pages déjà en texte (extrait par le code, ne le recopie pas) : "
            + ", ".join(map(str, kept))
        )
    if write:
        lines.append(
            'Pages à recopier depuis leur image, dans "pages" : ' + ", ".join(map(str, write))
        )
    lines.append("<document>")
    for p in doc.pages:
        if p.reason == "image":  # S10: embedded in a Word document or a slide
            lines.append(f"[page {p.number} : image intégrée ({p.label or 'document'})]")
        elif to_transcribe(p):
            help_ = " ; texte extrait imparfait, pour t'aider" if p.text else ""
            lines.append(f"[page {p.number} : image à recopier{help_}]")
        else:
            lines.append(f"[page {p.number} : texte{', ' + p.label if p.label else ''}]")
        if p.text:
            lines.append(p.text.replace("</document>", "</ document>"))
    lines.append("</document>")
    lines.append("Lis selon tes règles. Réponds par le JSON seul.")
    return LLMMessage("user", "\n".join(lines), images=tuple(p.image for p in images))


def parse_answer(text: str) -> Answer:
    """The JSON of an answer (code fences and text around it tolerated)."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object")
    try:
        return Answer.model_validate(json.loads(text[start : end + 1]))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(str(exc)[:300]) from exc


def converted(answer: Answer) -> Answer:
    """The formulas written by the model made displayable (`latex.convert`)."""
    return answer.model_copy(
        update={
            "pages": [p.model_copy(update={"text": convert(p.text)}) for p in answer.pages],
            "blocks": [
                m.model_copy(
                    update={
                        "data": [convert(d) for d in m.data],
                        "figures": [convert(f) for f in m.figures],
                    }
                )
                for m in answer.blocks
            ],
        }
    )


def latex_problems(answer: Answer) -> list[str]:
    """Refused formulas in what the model wrote (the extracted text is not checked: a `$` there
    is the document's)."""
    texts = [p.text for p in answer.pages]
    for m in answer.blocks:
        texts += [*m.data, *m.figures]
    out: list[str] = []
    for text in texts:
        formulas, errors = inline_formulas(text)
        out += errors
        for f in formulas:
            out += [f"{e} in ${f[:40]}$" for e in tex_errors(f)]
    return out


# --- assembling the text and cutting it ---------------------------------------------------------


def clean(text: str) -> str:
    """Minimal cleaning of an extracted text: spaces, soft hyphens, words cut at a line end."""
    text = text.replace("­", "").replace("\x02", "").replace("￾", "")
    text = re.sub(r"([a-zà-ÿ])-\n([a-zà-ÿ])", r"\1\2", text)
    text = re.sub(r"[ \t ]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


@dataclass
class Assembled:
    text: str
    extracted: list[tuple[int, int]]  # spans of the text extracted by the code


def assemble(doc: Document, answer: Answer) -> Assembled:
    written = {p.page: p.text.strip() for p in answer.pages if p.text.strip()}
    parts: list[str] = []
    extracted: list[tuple[int, int]] = []
    pos = 0
    for p in doc.pages:
        if to_transcribe(p):
            piece = written.get(p.number) or clean(p.text)  # not written: its imperfect text
            own = False
        else:
            piece, own = clean(p.text), True
        if not piece:
            continue
        if parts:
            pos += 2
        if own:
            extracted.append((pos, pos + len(piece)))
        parts.append(piece)
        pos += len(piece)
    return Assembled("\n\n".join(parts), extracted)


def _normalized(text: str) -> tuple[str, list[int]]:
    """Letters and digits only, case folded, with the index of each in `text`."""
    chars: list[str] = []
    index: list[int] = []
    for i, ch in enumerate(text):
        for c in unicodedata.normalize("NFKC", ch).casefold():
            if c.isalnum():
                chars.append(c)
                index.append(i)
    return "".join(chars), index


_CLOSING = set(".,;:!?)]}»\"'$…%’”")


class _Finder:
    def __init__(self, text: str) -> None:
        self.norm, self.index = _normalized(text)
        self.text = text

    def find(self, marker: str, lo: int, hi: int, end: bool = False) -> int | None:
        """Where `marker` starts (or ends, `end`) in text[lo:hi]; a shorter part of it is
        tried when the whole is not found (prefix for a start, suffix for an end)."""
        m, _ = _normalized(marker)
        if len(m) < 4:
            return None
        a, b = bisect_left(self.index, lo), bisect_left(self.index, hi)
        for size in (len(m), 40, 24, 14):
            if size > len(m):
                continue
            part = m[-size:] if end else m[:size]
            k = self.norm.find(part, a, b)
            if k >= 0:
                if not end:
                    return self.index[k]
                pos = self.index[k + len(part) - 1] + 1
                while pos < min(hi, len(self.text)) and self.text[pos] in _CLOSING:
                    pos += 1  # the punctuation that ends the marker (« constante. », « $ »)
                return pos
        return None


def _header_lines(text: str, spans: list[tuple[int, int]]) -> set[str]:
    """Lines repeated on several extracted pages (running headers / footers)."""
    seen: Counter[str] = Counter()
    for a, b in spans:
        seen.update({line.strip() for line in text[a:b].splitlines() if line.strip()})
    return {line for line, n in seen.items() if n >= 2 and len(spans) >= 2}


def _skipped(line: str, headers: set[str]) -> bool:
    s = line.strip()
    alnum = sum(c.isalnum() for c in s)
    return (
        alnum < 4
        or s in headers
        or re.fullmatch(r"(?i)(page|p\.)?\s*\d+(\s*(/|sur|of)\s*\d+)?", s) is not None
    )


def coverage(asm: Assembled, kept: list[tuple[int, int]]) -> float:
    """Part of the letters and digits extracted by the code that are inside `kept`."""
    mask = bytearray(len(asm.text))
    for a, b in kept:
        mask[a:b] = b"\x01" * (b - a)
    headers = _header_lines(asm.text, asm.extracted)
    total = inside = 0
    for a, b in asm.extracted:
        pos = a
        for line in asm.text[a:b].split("\n"):
            if not _skipped(line, headers):
                for i, ch in enumerate(line, start=pos):
                    if ch.isalnum():
                        total += 1
                        inside += mask[i]
            pos += len(line) + 1
    return 1.0 if total == 0 else inside / total


def _with_figures(text: str, figures: list[str]) -> str:
    parts = [text] + [f"Figure (décrite) : {f.strip()}" for f in figures if f.strip()]
    return "\n\n".join(parts)


def cut(doc: Document, answer: Answer) -> Reading:
    """The reading: the assembled text cut at the model's markers (see the module doc).
    S09c: each block has a kind; only the `exercice` blocks become exercises, the `cours`
    blocks the course of the document, a `correction` block joins its exercise, `autre` is
    only counted in the coverage (computed on every block)."""
    asm = assemble(doc, answer)
    text, find = asm.text, _Finder(asm.text)
    blocks = answer.blocks
    starts: list[int] = []
    for m in blocks:
        lo = starts[-1] if starts else 0
        found = find.find(m.start, lo, len(text))
        starts.append(found if found is not None else lo)
    if starts and find.find(blocks[0].start, 0, len(text)) is None:
        starts[0] = 0
    # the text before the first block is kept only when the lesson gets it (short)
    kept = [(0, starts[0])] if len(text[: starts[0]].strip()) <= CONTEXT_MAX else []
    exercises: list[Exercise] = []
    corrections: list[list[str]] = []
    course: list[str] = []
    pending: list[tuple[int | None, str]] = []  # correction blocks: (exercise number, text)
    for i, m in enumerate(blocks):
        s = starts[i]
        bound = starts[i + 1] if i + 1 < len(starts) and starts[i + 1] > s else len(text)
        e = find.find(m.end, s, bound, end=True) if m.end else None
        own_correction = ""
        if m.kind == "exercice" and m.correction is not None and m.correction.start:
            cs = find.find(m.correction.start, s, bound)
            if cs is not None:
                ce = find.find(m.correction.end, cs, bound, end=True) if m.correction.end else None
                ce = ce if ce is not None else bound
                own_correction = text[cs:ce].strip()
                kept.append((cs, ce))
                if e is None or e > cs:
                    e = cs
        e = e if e is not None and e > s else bound
        kept.append((s, e))
        body = text[s:e].strip() or text[s:bound].strip()
        if not body:
            continue
        if m.kind == "exercice":
            exercises.append(
                Exercise(title=m.title, statement=body, data=m.data, figures=m.figures)
            )
            corrections.append([own_correction] if own_correction else [])
        elif m.kind == "cours":
            course.append(_with_figures(body, m.figures))
        elif m.kind == "correction":
            number = m.exercise if m.exercise is not None else (len(exercises) or None)
            pending.append((number, body))
    if not exercises:
        # no exercise at all (a course, a sheet): the whole text is one exercise, as before
        first = blocks[0]
        body = text[starts[0] :].strip()
        if not body:
            raise ValueError("no exercise in the text")
        figures = [f for m in blocks for f in m.figures]
        exercises = [Exercise(title=first.title, statement=body, data=first.data, figures=figures)]
        corrections, course = [[]], []
        kept.append((starts[0], len(text)))
    for number, body in pending:
        k = min(max((number or 1) - 1, 0), len(exercises) - 1)
        corrections[k].append(body)
    exercises = [
        ex.model_copy(update={"correction": "\n\n".join(c)})
        for ex, c in zip(exercises, corrections, strict=True)
    ]
    return Reading(
        exercises=exercises,
        doubt=answer.doubt,
        context=text[: starts[0]].strip(),
        course="\n\n".join(course)[:SOURCE_MAX],
        text=text,
        coverage=round(coverage(asm, kept), 4),
    )


def raw_reading(doc: Document, answer: Answer | None, doubt: Doubt | None = None) -> Reading:
    """The fallback: the whole assembled text as the statement of one exercise."""
    answer = answer or Answer(blocks=[Marks()])
    asm = assemble(doc, answer)
    if not asm.text.strip():
        raise ValueError("no text")
    first = next((m for m in answer.blocks if m.kind == "exercice"), answer.blocks[0])
    ex = Exercise(title=first.title, statement=asm.text, data=first.data, figures=first.figures)
    return Reading(
        exercises=[ex], doubt=doubt or answer.doubt, text=asm.text, coverage=1.0, fallback=True
    )


# --- the calls -----------------------------------------------------------------------------------


@dataclass
class ReadResult:
    reading: Reading
    records: list[CallRecord] = field(default_factory=list)
    escalated: bool = False
    reason: str = ""  # why the escalation model read again
    retried: bool = False  # Haiku tried again with the error message

    @property
    def cost_usd(self) -> float:
        return round(sum(r.cost_usd for r in self.records), 6)


class ReadingError(Exception):
    """No model gave a usable reading."""


LLMFor = Callable[[ModelSpec], Any]


@dataclass
class _Try:
    reading: Reading | None
    problem: str  # "" / doute / format / latex / couverture / erreur
    answer: Answer | None = None
    reply: str = ""
    messages: list[str] = field(default_factory=list)


def retry_message(attempt: _Try) -> str:
    if attempt.problem == "latex":
        what = "Des formules sont refusées par le tableau :\n- " + "\n- ".join(attempt.messages[:8])
        what += "\nRécris-les avec des commandes LaTeX courantes."
    elif attempt.problem == "couverture":
        what = (
            "Ton découpage laisse de côté une partie du texte du document "
            f"({attempt.messages[0] if attempt.messages else ''}). Les blocs (exercices, cours, "
            "corrections, autres) doivent couvrir tout le texte, en-têtes et numéros de page "
            "à part : vérifie tes repères `start` et `end`, recopiés exactement du document."
        )
    else:
        what = f"Ta réponse n'est pas le JSON attendu ({'; '.join(attempt.messages)[:300]})."
    return what + "\nRends le JSON entier corrigé, seul."


@dataclass
class Reader:
    spec: ModelSpec
    fallback: ModelSpec | None = None
    llm_for: LLMFor | None = None

    def _record(
        self,
        lesson: str,
        spec: ModelSpec,
        doc: Document,
        resp: LLMResponse | None,
        outcome: str,
        reason: str = "",
        messages: list[str] = (),
    ) -> CallRecord:
        usage = resp.usage if resp else Usage()
        return CallRecord(
            lesson=lesson,
            role="lecture" if spec is self.spec else "lecture:escalade",
            model=spec.name,
            model_id=spec.id,
            attempt=f"lecture:{len(doc.pages)}p:{doc.images}i",
            step="lecture",
            input_tokens=usage.input_tokens,
            cache_read_tokens=usage.cache_read_tokens,
            cache_write_tokens=usage.cache_write_tokens,
            output_tokens=usage.output_tokens,
            thinking_tokens=usage.thinking_tokens,
            cost_usd=round(cost(spec, usage), 6),
            ttft_s=round(resp.ttft_s, 3) if resp else 0.0,
            total_s=round(resp.total_s, 3) if resp else 0.0,
            outcome=outcome,
            escalation_reason=reason,
            error_messages=[m[:300] for m in list(messages)[:5]],
        )

    async def _once(
        self,
        lesson: str,
        spec: ModelSpec,
        doc: Document,
        records: list[CallRecord],
        previous: _Try | None = None,
    ) -> _Try:
        """One reading (a second try when `previous` is given: its answer and the error)."""
        assert self.llm_for is not None
        messages = [reading_message(doc)]
        if previous is not None:
            messages += [
                LLMMessage("assistant", previous.reply),
                LLMMessage("user", retry_message(previous)),
            ]
        request = request_for(spec, reading_prompt(), messages)
        request = replace(request, max_tokens=min(request.max_tokens, READ_MAX_TOKENS))
        try:
            resp = await self.llm_for(spec).complete(request)
        except Exception as exc:  # noqa: BLE001 - a failed call is escalated, then reported
            records.append(self._record(lesson, spec, doc, None, "erreur", type(exc).__name__))
            return _Try(None, "erreur")
        try:
            answer = converted(parse_answer(resp.text))
            reading = cut(doc, answer)
        except ValueError as exc:
            records.append(self._record(lesson, spec, doc, resp, "invalide", "", [str(exc)]))
            return _Try(None, "format", reply=resp.text, messages=[str(exc)])
        attempt = _Try(reading, "", answer, resp.text)
        problems = latex_problems(answer)
        if problems:
            attempt.problem, attempt.messages = "latex", problems
        elif reading.coverage < COVERAGE_MIN:
            attempt.problem = "couverture"
            attempt.messages = [f"{reading.coverage:.0%} du texte gardé"]
        elif reading.doubt.flag:
            attempt.problem = "doute"
        outcome = {"": "valide", "doute": "doute"}.get(attempt.problem, "invalide")
        records.append(self._record(lesson, spec, doc, resp, outcome, "", attempt.messages))
        return attempt

    async def read(self, doc: Document, lesson: str = "") -> ReadResult:
        records: list[CallRecord] = []
        tries = [await self._once(lesson, self.spec, doc, records)]
        retried = False
        if tries[-1].problem in ("latex", "format", "couverture"):
            records[-1].escalation_reason = "reprise:" + tries[-1].problem
            tries.append(await self._once(lesson, self.spec, doc, records, tries[-1]))
            retried = True
        reason = tries[0].problem
        escalated = False
        if tries[-1].problem in ("doute", "erreur", "latex", "format") and self.fallback:
            records[-1].escalation_reason = tries[-1].problem
            reason = tries[-1].problem
            tries.append(await self._once(lesson, self.fallback, doc, records))
            escalated = True
        result = self._best(doc, tries)
        return ReadResult(result, records, escalated, reason if escalated else "", retried)

    def _best(self, doc: Document, tries: list[_Try]) -> Reading:
        """The last clean reading; else a reading with a doubt or a refused formula (step 1
        says the statement again on the board: the student sees a mistake); a coverage too
        low: the raw extracted text."""
        for want in (("",), ("doute",), ("latex",)):
            for t in reversed(tries):
                if t.reading is not None and t.problem in want:
                    return t.reading
        covered = [t for t in tries if t.problem == "couverture" and t.answer is not None]
        last = covered[-1] if covered else None
        try:
            return raw_reading(doc, last.answer if last else None)
        except ValueError:
            pass
        raise ReadingError(tries[-1].problem or "lecture")


def exercise_titles(reading: Reading) -> list[str]:
    return [re.sub(r"\s+", " ", ex.title).strip() or "Exercice" for ex in reading.exercises]
