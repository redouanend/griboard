"""Base types of a lesson « au fil » (S08k): what the student did (`Event`), the errors of a
call and a written step (`Written`). Split out of `fil.py` (N1a)."""

from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Literal

from app.generation.flux import Flux
from app.providers.errors import ProviderError, ProviderHTTPError, ProviderTimeoutError
from app.providers.llm import LLMResponse, rough_tokens
from app.providers.registry import Usage

if TYPE_CHECKING:
    pass

log = logging.getLogger("app.generation.fil")


FilMode = Literal["interactif", "expose"]


# S13: "intervention": what the student said during the lesson and the tutor's spoken answer
# (told to the next step; it does not throw the prepared step away by itself)
EventKind = Literal["reponse", "ne_sais_pas", "indice", "solution", "question", "intervention"]


def _dump(model: Any) -> dict[str, Any]:
    return model.model_dump(mode="json", exclude_unset=True, by_alias=True)


@dataclass(frozen=True)
class Event:
    """What the student did at a step (sent by the player)."""

    step: str
    kind: EventKind
    text: str = ""  # the answer or the question (data, never an instruction)
    correct: bool | None = None  # an answer: right or wrong (None: not judged)
    # S12: the verdict of an answer (juste, presque, faux, hors_sujet), told to the next step
    verdict: str | None = None
    reply: str = ""  # S13: an intervention: what the tutor answered


class FilError(Exception):
    """A step could not be written (after the repairs and the fallback model)."""


class StreamCut(ProviderError):
    """R37: the stream of a step broke after its first chunk (connection reset, stall): the
    limiter never retries then (text already given). `response`: the partial answer, with the
    tokens spent (counted in the journal); `error`: the provider error."""

    def __init__(self, error: ProviderError, response: LLMResponse) -> None:
        super().__init__(f"coupure en plein flux ({len(response.text)} caractères reçus) : {error}")
        self.error = error
        self.response = response

    @property
    def retryable(self) -> bool:
        """A cut of the network or a stall (never a refusal, never a 4xx)."""
        err = self.error
        return isinstance(err, ProviderTimeoutError) or (
            isinstance(err, ProviderHTTPError) and err.retryable
        )


def cut_usage(request: Any, error: ProviderError, text: str) -> Usage:
    """R37: the tokens of a cut stream: the adapter's count when it has one (Anthropic: the
    input of the first event), else an estimate (the whole request read, the text received)."""
    known = getattr(error, "usage", None)
    if isinstance(known, Usage):
        return known
    try:
        read = request.full_system + "".join(m.content for m in request.messages)
    except AttributeError:
        read = ""
    return Usage(input_tokens=rough_tokens(read) if read else 0, output_tokens=rough_tokens(text))


class FilRequestError(ValueError):
    """The player asked for something impossible (unknown step, lesson not started…)."""


@dataclass
class Written:
    """A step written for `after`, not committed yet (it may still be thrown away)."""

    signature: tuple
    task: asyncio.Task  # -> (Step, list[PlanItem] | None, LLMMessage user, str assistant)
    rev: int = 0  # R2: the plan revision it was written for (`FilSession.plan_rev`)
    flux: Flux | None = None  # F1: its beats sent as they are written (None: whole only)
    # Q5: a step taken up after a wrong answer: the step prepared before it (never thrown
    # away, the take-up is added at its head) and whether a later take-up replaced this one
    base: asyncio.Task | None = None
    superseded: bool = False
