"""R26: the exact time lost by each start refused, kept in the database (`start_delays`,
migration 0021) for /admin, instead of the estimate summed from `llm_calls` (F2).

`FilGenerator.starts` receives one `StartRecord` when step 1 of a lesson is ready, only when
its start was refused (the header or step 1 refused by the code). Like the cost journals, the
database writes go through a `Ledger` (never waited for, never dropped while the database is
away). Only the lesson id, the account (when there is one) and three numbers: nothing else.
"""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Protocol

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker


@dataclass
class StartRecord:
    lesson: str
    owner: str | None  # `s:<account>` or `d:<device>` (C1), None without database
    refused: int
    lost_s: float
    ready_s: float
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    @property
    def student_id(self) -> str | None:
        return self.owner[2:] if self.owner and self.owner.startswith("s:") else None


class Starts(Protocol):
    async def add(self, record: StartRecord) -> None: ...


@dataclass
class MemoryStarts:
    records: list[StartRecord] = field(default_factory=list)

    async def add(self, record: StartRecord) -> None:
        self.records.append(record)


class DbStarts:
    def __init__(self, sessionmaker: async_sessionmaker[AsyncSession]) -> None:
        self.sessionmaker = sessionmaker

    async def add(self, record: StartRecord) -> None:
        from app.accounts.models import StartDelay, Student

        async with self.sessionmaker() as db:
            student = record.student_id
            if student and await db.scalar(select(Student.id).where(Student.id == student)) is None:
                student = None  # the account was erased meanwhile: no link to it
            await db.merge(
                StartDelay(
                    lesson=record.lesson[:64],
                    student_id=student,
                    refused=record.refused,
                    lost_s=record.lost_s,
                    ready_s=record.ready_s,
                    created_at=record.created_at,
                )
            )
            await db.commit()
