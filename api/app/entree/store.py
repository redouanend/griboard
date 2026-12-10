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
from dataclasses import dataclass, field

from app.entree.files import Document
from app.entree.reading import ReadResult
from app.entree.scan import Found

TTL_S = 3600.0
MAX_UPLOADS = 300


def fingerprint(data: bytes | str) -> str:
    raw = data.encode("utf-8") if isinstance(data, str) else data
    return hashlib.sha256(raw).hexdigest()[:12]


@dataclass
class Upload:
    doc: Document | None
    fingerprint: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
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
    outline: list[str] = field(default_factory=list)
    outline_task: asyncio.Task | None = None  # R3: the model naming the notions of the course
    found: list[Found] = field(default_factory=list)
    partial: bool = False  # the whole document is kept: other parts may be read
    part: tuple[int, ...] = ()  # the pages of the part being read / read ((): all)
    page_images: dict[int, bytes] = field(default_factory=dict)  # D1: the pin « Ton énoncé »
    read_s: float = 0.0  # D1: how long the last reading took (the start log)
    last_used: float = field(default_factory=time.monotonic)

    @property
    def thumbnail(self) -> bytes:
        return self.doc.thumbnail if self.doc else b""

    @property
    def deferred(self) -> bool:
        """D1: exercises found by the code, nothing read yet (the student chooses first)."""
        return bool(self.found) and self.task is None and self.result is None

    def done(self, result: ReadResult) -> None:
        """The reading is done: the page images go, the thumbnail stays (D1: a document read
        in parts keeps its pages until it is dropped)."""
        self.result = result
        if self.doc is not None and not self.partial:
            self.doc.source = b""
            for page in self.doc.pages:
                page.image = None
                page.text = ""

    async def wait(self) -> ReadResult:
        if self.result is None and self.task is not None:
            await asyncio.shield(self.task)
        if self.result is None:
            raise LookupError(self.error or "reading not done")
        return self.result


_UPLOADS: dict[str, Upload] = {}


def forget_old(now: float | None = None) -> None:
    now = time.monotonic() if now is None else now
    for key, up in list(_UPLOADS.items()):
        if now - up.last_used > TTL_S:
            drop(key)
    while len(_UPLOADS) >= MAX_UPLOADS:
        drop(next(iter(_UPLOADS)))


def drop(key: str) -> None:
    up = _UPLOADS.pop(key, None)
    if up is not None:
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
