"""S09 / S10: the uploads (files, pasted texts, web pages, videos) being read, in this process only.

An upload keeps its pages (for the reading) until the reading is done, then only the reading
(text) and a small thumbnail, for the time of the lesson: idle for TTL_S (the lifetime of a
lesson « au fil ») it is dropped, bytes included. Nothing is written to disk.
Logs carry a fingerprint of the file, never its content nor the statement read.
"""

import asyncio
import hashlib
import time
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.entree.files import Document
from app.entree.reading import ReadResult
from app.entree.scan import Found, exercise_pages, notion_pages

TTL_S = 3600.0
MAX_UPLOADS = 300
# C1 (I5): a document read in parts keeps its PDF and its page images for the other parts;
# idle SOURCE_TTL_S they go (the reading stays), and all the kept bytes together stay under
# MAX_BYTES (the least recently used documents lightened first)
SOURCE_TTL_S = 900.0
MAX_BYTES = 200 * 1024 * 1024


def fingerprint(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()[:12]


@dataclass
class Upload:
    doc: Document | None
    fingerprint: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:24])  # SEC1: 96 bits
    task: asyncio.Task | None = None  # -> ReadResult
    result: ReadResult | None = None
    error: str = ""  # a message for the student
    billed: bool = False  # the reading cost already joined a lesson
    minutes: int = 0  # S10: minutes of the student's time a video read counts
    pending_records: list = field(default_factory=list)  # S10: the video call, billed too
    # S13k2: the calls of a figure read after the reading, billed with the next lesson
    extra_records: list = field(default_factory=list)
    # D1: a long document read in parts: the student's request (`demande`), the notion it
    # names and the other notions of the course (end card), the exercises found by the code
    # (choice card shown at once, only the chosen pages read), the pages of each part read
    demande: str = ""
    notion: str = ""
    # R9 (feedback 58): the course's own name for the notion (« Random forests ») and how it
    # was found (« code », « lexique », « modèle », « aucun ») with its duration (start log)
    notion_term: str = ""
    notion_path: str = ""
    notion_s: float = 0.0
    outline: list[str] = field(default_factory=list)
    outline_task: asyncio.Task | None = None  # R3: the model naming the notions of the course
    found: list[Found] = field(default_factory=list)
    partial: bool = False  # the whole document is kept: other parts may be read
    part: tuple[int, ...] = ()  # the pages of the part being read / read ((): all)
    page_images: dict[int, bytes] = field(default_factory=dict)  # D1: the pin « Ton énoncé »
    render_task: asyncio.Task | None = None  # R4: the pages of the pin, drawn after the reading
    pages_coming: set[int] = field(default_factory=set)  # R4: ... and their numbers
    read_s: float = 0.0  # D1: how long the last reading took (the start log)
    last_used: float = field(default_factory=time.monotonic)
    # R6 (point 47): when the file was received (the student's click): a lesson started on it
    # without a choice times its start from here
    received: float = field(default_factory=time.monotonic)
    owner: str | None = None  # C1 (review M1): its account (`owner_key`); None: open (dev)
    # E1: the course of a page « Mon examen »: any notion may be opened later, every page stays
    exam: bool = False
    # E2 (feedback 63): the pages and text of each notion of the page, prepared by the code
    # when the page opens (`exam.Prepared`), and the task preparing them
    prepared: Any = None
    prepare_task: asyncio.Task | None = None
    # C4: a notion's part read in two: its first pages (the `task`, the lesson starts on them),
    # the rest (`rest_pages`) read at the same time by `rest_task`, given to the next steps;
    # its calls join the lesson once (`rest_billed`)
    rest_pages: tuple[int, ...] = ()
    rest_task: asyncio.Task | None = None
    rest_result: Any = None
    rest_billed: bool = False
    # R11: the first pages the lesson started on, as the text extracted (no model); `rest_task`
    # then reads the whole part (first pages included). () otherwise
    raw_start: tuple[int, ...] = ()

    @property
    def thumbnail(self) -> bytes:
        return self.doc.thumbnail if self.doc else b""

    @property
    def deferred(self) -> bool:
        """D1: exercises found by the code, nothing read yet (the student chooses first)."""
        return bool(self.found) and self.task is None and self.result is None

    def done(self, result: ReadResult) -> None:
        """The reading is done: the page images go, the thumbnail stays (D1: a document read
        in parts keeps its pages until it is dropped; C1: only the images of the pages another
        part may read, with a memory cap over all the documents)."""
        self.result = result
        if self.doc is None:
            return
        if not self.partial:
            self.doc.source = b""
            for page in self.doc.pages:
                page.image = None
                page.text = ""
            return
        useful = self.useful_pages()
        for page in self.doc.pages:
            if page.number not in useful:
                page.image = None  # the text stays: a notion is looked for in it
        fit()

    def useful_pages(self) -> set[int]:
        """C1 (I5): the pages another part may still read: those of every exercise found by
        the code (the student may go back to the choice), else those of the other notions of
        the course (the end card)."""
        doc = self.doc
        if doc is None:
            return set()
        if self.exam:  # E1: every notion of the page may be opened
            return {p.number for p in doc.pages}
        out: set[int] = set()
        for found in self.found:
            out.update(exercise_pages(found, doc))
        if not self.found:
            for notion in self.outline:
                out.update(notion_pages(doc, notion))
        return out

    @property
    def size(self) -> int:
        """C1 (I5): the bytes this upload keeps in memory (PDF, page images, pages drawn)."""
        total = sum(len(b) for b in self.page_images.values())
        if self.doc is not None:
            total += len(self.doc.source) + len(self.doc.thumbnail)
            total += sum(len(p.image.data) for p in self.doc.pages if p.image is not None)
        return total

    def lighten(self) -> None:
        """C1 (I5): the PDF and the page images go; the reading, the texts of the pages and the
        thumbnail stay (another part is then read from the texts only)."""
        if self.doc is not None:
            self.doc.source = b""
            for page in self.doc.pages:
                page.image = None
        self.page_images = {}

    async def wait(self) -> ReadResult:
        """The reading of the part asked last (C1, I3: a part asked since replaces the one being
        read: its reading is waited for, never the old one)."""
        while self.result is None and self.task is not None:
            task = self.task
            try:
                await asyncio.shield(task)
            except asyncio.CancelledError:
                current = asyncio.current_task()
                if self.task is task or (current is not None and current.cancelling()):
                    raise
                continue  # replaced by a newer part
            except Exception:  # noqa: BLE001 - the error is in `self.error`
                if self.task is task:
                    break
                continue
            if self.task is task:
                break
        if self.result is None:
            raise LookupError(self.error or "reading not done")
        return self.result


_UPLOADS: dict[str, Upload] = {}
# C1 (review M4): the calls of a reading no lesson took (dropped, a part replaced), journaled
# under the reading (set by app/routes/entree.py)
UNBILLED: Callable[[Upload, list], None] | None = None


def unbilled(up: Upload, extra: bool = True) -> None:
    """C1 (review M4): the calls of this upload no lesson took go to the journal (once);
    `extra`: the later calls too (notions, a figure), which wait for the next lesson."""
    records: list = []
    if up.result is not None and not up.billed:
        records = list(up.result.records)
        up.billed = True
    if extra:
        records += up.extra_records
        up.extra_records = []
    if records and UNBILLED is not None:
        UNBILLED(up, records)


def forget_old(now: float | None = None) -> None:
    now = time.monotonic() if now is None else now
    for key, up in list(_UPLOADS.items()):
        if now - up.last_used > TTL_S:
            drop(key)
        elif now - up.last_used > SOURCE_TTL_S and _idle(up):
            up.lighten()  # C1 (I5): a document read in parts, unused: its bytes go
    while len(_UPLOADS) >= MAX_UPLOADS:
        drop(next(iter(_UPLOADS)))
    fit()


def _idle(up: Upload) -> bool:
    return up.task is None or up.task.done()


def fit(limit: int | None = None) -> None:
    """C1 (I5): the bytes kept by all the uploads stay under MAX_BYTES: the least recently used
    documents whose reading is not running are lightened first (never dropped: their reading
    stays)."""
    limit = MAX_BYTES if limit is None else limit
    total = sum(up.size for up in _UPLOADS.values())
    if total <= limit:
        return
    for up in sorted(_UPLOADS.values(), key=lambda u: u.last_used):
        if total <= limit:
            break
        if not _idle(up):
            continue
        before = up.size
        up.lighten()
        total -= before - up.size


def drop(key: str) -> None:
    up = _UPLOADS.pop(key, None)
    if up is not None:
        unbilled(up)
        if up.task is not None and not up.task.done():
            up.task.cancel()
        up.doc = None  # bytes released
        up.page_images = {}


def add(up: Upload) -> Upload:
    forget_old()
    _UPLOADS[up.id] = up
    return up


def get(key: str) -> Upload | None:
    up = _UPLOADS.get(key)
    if up is not None:
        up.last_used = time.monotonic()
    return up
