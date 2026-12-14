"""Journal of the model calls: one record per call (first draft, repair, escalation).

Sinks: `MemoryJournal` (tests), `JsonlJournal` (CLI runs: one JSON line per call, read back
to resume a comparison) and `DbJournal` (table `llm_calls`, migration 0001).
"""

import json
from collections.abc import Iterable
from dataclasses import asdict, dataclass, field, fields
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Protocol

from sqlalchemy import JSON, DateTime, Float, Integer, String
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


@dataclass
class CallRecord:
    lesson: str
    role: str  # "scenario" or "escalade"
    model: str  # short name in the registry
    model_id: str
    attempt: str  # "premier_jet", "reprise_1", "s3:reprise_1"...
    step: str = ""  # S08k lesson « au fil »: the step written by this call
    input_tokens: int = 0
    cache_read_tokens: int = 0
    cache_write_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    cost_usd: float = 0.0
    ttft_s: float = 0.0
    total_s: float = 0.0
    # "valide", "invalide", "illisible", "erreur"; R37: "coupure" (a stream cut, written again)
    outcome: str = ""
    fixes: int = 0
    errors: int = 0
    error_types: str = ""  # "overlap,calc"
    escalation_reason: str = ""
    # S08m: the validation messages (5 at most, 300 characters each), to correct the prompt
    error_messages: list[str] = field(default_factory=list)
    # R5: elements (or whole figures) of the step left out for their layout (never silent)
    dropped: list[str] = field(default_factory=list)
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())

    def __post_init__(self) -> None:
        # S08p: a failed call (timeout, network, empty answer) keeps its message, whatever
        # the generator that logged it
        if (
            self.outcome in ("erreur", "coupure")
            and self.escalation_reason
            and not self.error_messages
        ):
            self.error_messages = [f"provider: {self.escalation_reason}"[:MAX_MESSAGE_CHARS]]


MAX_MESSAGES = 5
MAX_MESSAGE_CHARS = 300


def error_messages(errors: Iterable[Any]) -> list[str]:
    """The text of the first validation errors of a call (S08m): "type beat: message"."""
    out = []
    for e in list(errors)[:MAX_MESSAGES]:
        where = f" {e.beat}" if getattr(e, "beat", "") else ""
        out.append(f"{e.type}{where}: {e.msg}"[:MAX_MESSAGE_CHARS])
    return out


# P1: a note of a field the model wrote outside its contract (judge.py), kept with the messages
NOTE_PREFIX = "champ: "


def unknown_count(records: Iterable[CallRecord]) -> int:
    """P1: the fields written outside the contract (unknown, unknown value, odd item)."""
    return sum(1 for r in records for m in r.error_messages if m.startswith(NOTE_PREFIX))


class Journal(Protocol):
    async def add(self, record: CallRecord) -> None: ...


@dataclass
class MemoryJournal:
    records: list[CallRecord] = field(default_factory=list)

    async def add(self, record: CallRecord) -> None:
        self.records.append(record)


class JsonlJournal:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.records = self.read(path)

    @staticmethod
    def read(path: Path) -> list[CallRecord]:
        if not path.exists():
            return []
        names = {f.name for f in fields(CallRecord)}
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                raw = json.loads(line)
                out.append(CallRecord(**{k: v for k, v in raw.items() if k in names}))
        return out

    async def add(self, record: CallRecord) -> None:
        self.records.append(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")


class LlmCall(Base):
    __tablename__ = "llm_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    lesson: Mapped[str] = mapped_column(String(64), index=True)
    role: Mapped[str] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(48))
    model_id: Mapped[str] = mapped_column(String(96))
    attempt: Mapped[str] = mapped_column(String(48))
    step: Mapped[str] = mapped_column(String(40), default="")
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_read_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cache_write_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    thinking_tokens: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    ttft_s: Mapped[float] = mapped_column(Float, default=0.0)
    total_s: Mapped[float] = mapped_column(Float, default=0.0)
    outcome: Mapped[str] = mapped_column(String(16))
    fixes: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)
    error_types: Mapped[str] = mapped_column(String(200), default="")
    escalation_reason: Mapped[str] = mapped_column(String(300), default="")
    error_messages: Mapped[list] = mapped_column(JSON, default=list)  # S08m, migration 0003
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class DbJournal:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
        self.sessionmaker = sessionmaker

    async def add(self, record: CallRecord) -> None:
        values = asdict(record)
        values["created_at"] = datetime.fromisoformat(values["created_at"])
        values["error_types"] = values["error_types"][:200]
        values["escalation_reason"] = values["escalation_reason"][:300]
        # R5: no column of its own (no migration): the elements left out join the messages
        dropped = values.pop("dropped", [])
        if dropped:
            values["error_messages"] = list(values["error_messages"]) + [
                f"dropped: {line}"[:MAX_MESSAGE_CHARS] for line in dropped
            ]
        async with self.sessionmaker() as session:
            session.add(LlmCall(**values))
            await session.commit()
