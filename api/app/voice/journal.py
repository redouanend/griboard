"""Journal of the voice calls (S11): one record per synthesis, with its cost.

Sinks: `TtsJsonlJournal` (CLI runs: `journal.jsonl` of the samples folder, read back to
resume and to count what was spent) and `TtsDbJournal` (table `tts_calls`, migration 0004;
lesson and student: 0005).
"""

import json
from dataclasses import asdict, dataclass, field, fields
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import DateTime, Float, Integer, String
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


@dataclass
class TtsCallRecord:
    series: str  # "phrases" or "lecon-<name>"
    code: str  # sample code ("" for a part of a lesson)
    voice: str  # short name in the voice registry
    provider: str
    model: str
    voice_id: str
    phrase: str  # phrase id ("calcul", "reservoir-03"...)
    chars: int = 0
    billed_chars: int = 0
    input_tokens: int = 0
    audio_tokens: int = 0
    duration_s: float = 0.0
    words: int = 0  # word timings received
    cost_usd: float = 0.0
    total_s: float = 0.0
    outcome: str = ""  # "ok" or "erreur"; P1: "cache" (served without a synthesis, cost 0)
    error: str = ""
    lesson: str = ""  # S11c: lesson id (voice of a lesson)
    student: str = ""  # S11c: student id, when there is one
    created_at: str = field(default_factory=lambda: datetime.now(UTC).isoformat())


class TtsJsonlJournal:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.records = self.read(path)

    @staticmethod
    def read(path: Path) -> list[TtsCallRecord]:
        if not path.exists():
            return []
        names = {f.name for f in fields(TtsCallRecord)}
        out = []
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                raw = json.loads(line)
                out.append(TtsCallRecord(**{k: v for k, v in raw.items() if k in names}))
        return out

    @property
    def spent_usd(self) -> float:
        return sum(r.cost_usd for r in self.records)

    async def add(self, record: TtsCallRecord) -> None:
        self.records.append(record)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")


class TtsCall(Base):
    __tablename__ = "tts_calls"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    series: Mapped[str] = mapped_column(String(64), index=True)
    code: Mapped[str] = mapped_column(String(16), default="")
    voice: Mapped[str] = mapped_column(String(48))
    provider: Mapped[str] = mapped_column(String(16))
    model: Mapped[str] = mapped_column(String(64))
    voice_id: Mapped[str] = mapped_column(String(96))
    phrase: Mapped[str] = mapped_column(String(48))
    chars: Mapped[int] = mapped_column(Integer, default=0)
    billed_chars: Mapped[int] = mapped_column(Integer, default=0)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    audio_tokens: Mapped[int] = mapped_column(Integer, default=0)
    duration_s: Mapped[float] = mapped_column(Float, default=0.0)
    words: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    total_s: Mapped[float] = mapped_column(Float, default=0.0)
    outcome: Mapped[str] = mapped_column(String(16))
    error: Mapped[str] = mapped_column(String(300), default="")
    lesson: Mapped[str] = mapped_column(String(32), default="", index=True)
    student: Mapped[str] = mapped_column(String(64), default="", index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class TtsDbJournal:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
        self.sessionmaker = sessionmaker

    async def add(self, record: TtsCallRecord) -> None:
        values = asdict(record)
        values["created_at"] = datetime.fromisoformat(values["created_at"])
        values["error"] = values["error"][:300]
        # B0h: every text fits its column (Postgres refuses a longer one; SQLite does not)
        for column in TtsCall.__table__.columns:
            size = getattr(column.type, "length", None)
            if size and isinstance(values.get(column.name), str):
                values[column.name] = values[column.name][:size]
        async with self.sessionmaker() as session:
            session.add(TtsCall(**values))
            await session.commit()
