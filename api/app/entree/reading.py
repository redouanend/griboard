"""S09: the reading of a photo or PDF of an exercise by the model (prompt docs/PROMPT_LECTURE.md).

- ROLE_LECTURE (Haiku) reads; ROLE_ESCALADE (Sonnet, low effort) reads again only when Haiku
  has a doubt (`doubt.flag`), or when its answer is unusable (not the JSON `Reading`, or a
  formula refused by the LaTeX whitelist), or when its call failed.
- The pages go in one user message: their images first, then the extracted text between
  `<document>` tags. Everything in the document is data: the prompt says so, the text cannot
  close its tag, and the answer is only a JSON of exercises (never acted upon).
- Each call is a `CallRecord` (role `lecture`, step `lecture`, attempt `lecture:<pages>p:<images>i`)
  that joins the cost of the lesson. Nothing of the content is logged.
"""

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field, replace
from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, ValidationError

from app.entree.files import Document
from app.generation.journal import CallRecord
from app.providers.llm import LLMMessage, LLMResponse, request_for
from app.providers.registry import ModelSpec, Usage, cost
from app.scenario.tex import inline_formulas, tex_errors

PROMPT_FILE = Path(__file__).resolve().parents[3] / "docs" / "PROMPT_LECTURE.md"
READING_MARK = "Tu lis la photo, le scan ou le PDF d'un exercice"  # the simulated LLM knows it
READ_MAX_TOKENS = 6000


class Exercise(BaseModel):
    title: str = Field(default="Exercice", max_length=120)
    statement: str = Field(min_length=1, max_length=20000)
    data: list[str] = Field(default_factory=list, max_length=60)
    figures: list[str] = Field(default_factory=list, max_length=20)


class Doubt(BaseModel):
    flag: bool = False
    reason: str = Field(default="", max_length=400)


class Reading(BaseModel):
    exercises: list[Exercise] = Field(min_length=1, max_length=20)
    doubt: Doubt = Field(default_factory=Doubt)


def lesson_statement(ex: Exercise) -> str:
    """The statement given to the lesson: the text, its data and its figures described."""
    parts = [ex.statement.strip()]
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


def reading_message(doc: Document) -> LLMMessage:
    """One user message: the page images, then the extracted text (data, in tags)."""
    lines = [f"Document : {len(doc.pages)} page(s), {doc.images} en image."]
    texts = [p for p in doc.pages if p.text]
    if texts:
        lines.append("<document>")
        for p in texts:
            lines.append(f"[page {p.number}]")
            lines.append(p.text.replace("</document>", "</ document>"))
        lines.append("</document>")
    lines.append("Recopie l'énoncé selon tes règles. Réponds par le JSON seul.")
    images = tuple(p.image for p in doc.pages if p.image is not None)
    return LLMMessage("user", "\n".join(lines), images=images)


def parse_reading(text: str) -> Reading:
    """The JSON of an answer (code fences and text around it tolerated)."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object")
    try:
        return Reading.model_validate(json.loads(text[start : end + 1]))
    except (json.JSONDecodeError, ValidationError) as exc:
        raise ValueError(str(exc)[:300]) from exc


def latex_problems(reading: Reading) -> list[str]:
    out: list[str] = []
    for ex in reading.exercises:
        for text in [ex.statement, *ex.data, *ex.figures]:
            formulas, errors = inline_formulas(text)
            out += errors
            for f in formulas:
                out += [f"{e} in ${f[:40]}$" for e in tex_errors(f)]
    return out


@dataclass
class ReadResult:
    reading: Reading
    records: list[CallRecord] = field(default_factory=list)
    escalated: bool = False
    reason: str = ""  # why the escalation model read again

    @property
    def cost_usd(self) -> float:
        return round(sum(r.cost_usd for r in self.records), 6)


class ReadingError(Exception):
    """No model gave a usable reading."""


LLMFor = Callable[[ModelSpec], Any]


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
        self, lesson: str, spec: ModelSpec, doc: Document
    ) -> tuple[Reading | None, str, list[CallRecord]]:
        """One reading: (the reading or None, the problem: "" / doute / format / latex /
        erreur, its record)."""
        assert self.llm_for is not None
        request = request_for(spec, reading_prompt(), [reading_message(doc)])
        request = replace(request, max_tokens=min(request.max_tokens, READ_MAX_TOKENS))
        try:
            resp = await self.llm_for(spec).complete(request)
        except Exception as exc:  # noqa: BLE001 - a failed call is escalated, then reported
            return (
                None,
                "erreur",
                [self._record(lesson, spec, doc, None, "erreur", type(exc).__name__)],
            )
        try:
            reading = parse_reading(resp.text)
        except ValueError as exc:
            return (
                None,
                "format",
                [self._record(lesson, spec, doc, resp, "invalide", "", [str(exc)])],
            )
        problems = latex_problems(reading)
        if problems:
            return (
                reading,
                "latex",
                [self._record(lesson, spec, doc, resp, "invalide", "", problems)],
            )
        if reading.doubt.flag:
            return reading, "doute", [self._record(lesson, spec, doc, resp, "doute")]
        return reading, "", [self._record(lesson, spec, doc, resp, "valide")]

    async def read(self, doc: Document, lesson: str = "") -> ReadResult:
        reading, problem, records = await self._once(lesson, self.spec, doc)
        if not problem or self.fallback is None:
            if reading is None:
                raise ReadingError(problem)
            return ReadResult(reading, records)
        records[-1].escalation_reason = records[-1].escalation_reason or problem
        second, problem2, more = await self._once(lesson, self.fallback, doc)
        records += more
        if second is not None and problem2 in ("", "doute"):
            return ReadResult(second, records, True, problem)
        # neither is clean: a reading with a doubt or a refused formula still makes a lesson
        # (step 1 says the statement again on the board: the student sees a mistake)
        best = reading if reading is not None else second
        if best is None:
            raise ReadingError(problem2 or problem)
        return ReadResult(best, records, True, problem)


def exercise_titles(reading: Reading) -> list[str]:
    return [re.sub(r"\s+", " ", ex.title).strip() or "Exercice" for ex in reading.exercises]
