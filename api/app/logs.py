"""D1: the time (to the tenth of a second) on every line of the API's log, and a line per
stage of a lesson's start (`StartClock`), so a slow start can be measured from the log alone.

`install()` (at startup, after uvicorn has set its own logging): each handler of uvicorn's
loggers keeps its format, the time is put in front (« 14:03:27.4 »); the loggers of the app
(`app.*`) write INFO lines to the same stream, with the same time. Nothing of a document,
a statement or an answer is ever written here: only ids, counts and durations.
"""

import logging
import sys
import time

TIMED = "_griboard_timed"
UVICORN = ("uvicorn", "uvicorn.error", "uvicorn.access")


def stamp(created: float) -> str:
    """« 14:03:27.4 »: local time to the tenth of a second."""
    tenths = int((created % 1) * 10)
    return time.strftime("%H:%M:%S", time.localtime(created)) + f".{tenths}"


class Timed(logging.Formatter):
    """Another formatter's line with the time in front."""

    def __init__(self, inner: logging.Formatter | None = None) -> None:
        super().__init__()
        self.inner = inner or logging.Formatter("%(levelname)s %(name)s: %(message)s")

    def format(self, record: logging.LogRecord) -> str:
        return f"{stamp(record.created)} {self.inner.format(record)}"


def install() -> None:
    """Idempotent: the time on uvicorn's lines, and the app's INFO lines shown."""
    for name in UVICORN:
        for handler in logging.getLogger(name).handlers:
            if not isinstance(handler.formatter, Timed):
                handler.setFormatter(Timed(handler.formatter))
    app_log = logging.getLogger("app")
    if not any(getattr(h, TIMED, False) for h in app_log.handlers):
        handler = logging.StreamHandler(sys.stderr)
        setattr(handler, TIMED, True)
        handler.setFormatter(Timed())
        app_log.addHandler(handler)
        app_log.setLevel(logging.INFO)
        app_log.propagate = True


class StartClock:
    """D1: one line per stage of a lesson's start, timed from the click (« start <id>:
    lecture 3.2 s »): reading, choice, plan, first step, first voice. Each stage once."""

    def __init__(self, lesson: str, log: logging.Logger, t0: float | None = None) -> None:
        self.lesson = lesson
        self.log = log
        self.posted = time.monotonic()  # C4: when the lesson was asked (the browser counts from it)
        self.t0 = self.posted if t0 is None else t0
        self.seen: dict[str, float] = {}

    def mark(self, stage: str, detail: str = "", at: float | None = None) -> float:
        """The stage, timed now (C4: or at the monotonic time `at`, a stage the browser saw)."""
        if stage in self.seen:
            return self.seen[stage]
        elapsed = round((time.monotonic() if at is None else at) - self.t0, 1)
        self.seen[stage] = elapsed
        extra = f" ({detail})" if detail else ""
        self.log.info("start %s: %s at %.1f s%s", self.lesson, stage, elapsed, extra)
        return elapsed


LOOP_TICK_S = 0.5  # R34: how often the event loop is looked at
LOOP_LATE_S = 1.0  # R34: a wake-up later than this is logged (the loop was held)


async def watch_loop(log: logging.Logger, tick: float = LOOP_TICK_S) -> None:
    """R34 (essai du 13/12, point 6): 42 s between a lesson asked and its generation begun,
    nothing in the log to say why. The event loop held by synchronous work (a thread taking
    the GIL, a blocking call) delays every request at once: each time it wakes up late, one
    line with how long it was held."""
    import asyncio

    loop = asyncio.get_running_loop()
    while True:
        before = loop.time()
        await asyncio.sleep(tick)
        late = loop.time() - before - tick
        if late > LOOP_LATE_S:
            log.warning("event loop held %.1f s (every request waited)", late)
