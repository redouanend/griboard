"""Per-student cap on lesson generations (decision « une génération active par élève »).

The provider calls themselves wait in the limiter's priority queue (`PriorityGate`); this
cap only stops one student from starting several generations at once.
"""

from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager


class StudentBusy(Exception):
    def __init__(self, student: str, limit: int) -> None:
        super().__init__(f"student {student!r} already has {limit} generation(s) running")
        self.student = student
        self.limit = limit


class StudentSlots:
    def __init__(self, per_student: int = 1) -> None:
        if per_student < 1:
            raise ValueError("per_student must be >= 1")
        self.per_student = per_student
        self.running: dict[str, int] = defaultdict(int)

    @asynccontextmanager
    async def hold(self, student: str) -> AsyncIterator[None]:
        if self.running[student] >= self.per_student:
            raise StudentBusy(student, self.per_student)
        self.running[student] += 1
        try:
            yield
        finally:
            self.running[student] -= 1
            if not self.running[student]:
                del self.running[student]
