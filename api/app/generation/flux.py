"""F1: every step sent beat by beat (« temps par temps »), as soon as each beat is ready.

The answer of the model writing a step (`{"step": {...}}`, forced format, or the start's
`{"header", "steps": [...]}`) is read in the stream: each beat of the step is returned as soon as
its object closes (`BeatStream`). The generator validates the beats received so far as a step
of their own (the checks of C4: the validator, then what the preparation would refuse) and
publishes it (`Flux`): the site plays it, the voice says it. The whole step follows for the
final validation and always starts with the beats already sent, word for word
(`with_sent_beats`): a beat played is never written again under the student (feedback 70).
"""

from __future__ import annotations

import json
import logging
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from app.scenario.drop import with_first_beat

log = logging.getLogger(__name__)

# The paths (keys, a list index as "#") under which a list of beats lies
_BEAT_PATHS = (("step", "beats"), ("steps", "#", "beats"))


class BeatStream:
    """Feeds on the streamed text of a step's answer and returns each beat (a dict) of the
    step's `beats` list as soon as it closes, in order. Strings and escapes are tracked, so
    braces inside texts never count; a beat that does not parse is returned as None (the
    stream of beats stops there: only a prefix of the step is ever sent)."""

    def __init__(self) -> None:
        self.text = ""
        self.in_string = False
        self.escape = False
        # one entry per open container: [kind "{" or "[", the key it is under, last key read]
        self.stack: list[list[str]] = []
        self._key: list[str] | None = None  # the characters of a string being read
        self._expect_key = False
        self._beat: int | None = None  # where the current beat starts in `text`
        self._beat_depth = 0

    def _path(self) -> tuple[str, ...]:
        """The keys from the root to the innermost open container ("#" inside a list)."""
        return tuple(entry[1] for entry in self.stack[1:])

    def feed(self, chunk: str) -> list[dict | None]:
        out: list[dict | None] = []
        base = len(self.text)
        self.text += chunk
        for offset, ch in enumerate(chunk):
            i = base + offset
            if self.in_string:
                if self.escape:
                    self.escape = False
                elif ch == "\\":
                    self.escape = True
                elif ch == '"':
                    self.in_string = False
                    if self._key is not None and self.stack:
                        self.stack[-1][2] = "".join(self._key)
                    self._key = None
                elif self._key is not None:
                    self._key.append(ch)
                continue
            if ch == '"':
                self.in_string = True
                top = self.stack[-1] if self.stack else None
                # a key: a string in an object, right after "{" or ","
                self._key = [] if top is not None and top[0] == "{" and self._expect_key else None
                self._expect_key = False
                continue
            if ch in "{[":
                parent = self.stack[-1] if self.stack else None
                key = "" if parent is None else (parent[2] if parent[0] == "{" else "#")
                if ch == "{" and self._beat is None and self._path() in _BEAT_PATHS:
                    self._beat, self._beat_depth = i, len(self.stack) + 1
                self.stack.append([ch, key, ""])
                self._expect_key = ch == "{"
            elif ch in "}]":
                if ch == "}" and self._beat is not None and len(self.stack) == self._beat_depth:
                    try:
                        beat = json.loads(self.text[self._beat : i + 1])
                    except json.JSONDecodeError:
                        beat = None
                    out.append(beat if isinstance(beat, dict) else None)
                    self._beat = None
                if self.stack:
                    self.stack.pop()
            elif ch == ",":
                self._expect_key = bool(self.stack) and self.stack[-1][0] == "{"
        return out


@dataclass
class Flux:
    """The beats of one step sent so far (raw, as the model wrote them) and the step they make
    (validated, published), with who listens (the route of the browser waiting for it)."""

    sent: list[dict] = field(default_factory=list)
    partial: Any = None  # the last step published (a `Step`), None before the first beat
    listeners: list[Callable[[Any], None]] = field(default_factory=list)
    broken: bool = False  # a beat refused: nothing more is sent (the whole step comes)
    first_s: float | None = None  # seconds from the call to the first beat published
    times: list[float] = field(default_factory=list)  # each beat published (s from the call)
    # how a step made of the beats so far is shown (the step's own changes), and what goes
    # with each step published (a mini-step: its plan, its cut, its zone)
    shape: Callable[[Any], Any] | None = None
    extra: dict = field(default_factory=dict)

    def publish(self, raw: dict, step: Any, at: float) -> None:
        self.sent.append(raw)
        self.partial = step
        if self.first_s is None:
            self.first_s = round(at, 3)
        self.times.append(round(at, 3))
        for listen in list(self.listeners):
            try:
                listen(step)
            except Exception:  # noqa: BLE001 - a listener never stops the writing
                log.exception("flux listener failed")

    def listen(self, callback: Callable[[Any], None]) -> Callable[[], None]:
        """Adds a listener (the last step published is given to it at once); returns how to
        remove it."""
        self.listeners.append(callback)
        if self.partial is not None:
            callback(self.partial)

        def remove() -> None:
            if callback in self.listeners:
                self.listeners.remove(callback)

        return remove


def with_sent_beats(raw: Any, sent: list[dict]) -> tuple[Any, list[str]]:
    """The step as written whole, starting with the beats already sent, word for word (R11 for
    each of them, in order: what its own beat drew that the sent one does not goes to the next
    beat; an element written again later is left out). (step, lines for the journal)."""
    if not sent or not isinstance(raw, dict) or not isinstance(raw.get("beats"), list):
        return raw, []
    beats = raw["beats"]
    if len(beats) >= len(sent) and beats[: len(sent)] == sent:
        return raw, []
    step = dict(raw)
    lines: list[str] = []
    for i, beat in enumerate(sent):
        rest = step["beats"][i:]
        if not rest:
            step["beats"] = [*step["beats"], beat]
            lines.append(f"beat {i} put back as sent (missing)")
            continue
        tail, said = with_first_beat({**step, "beats": rest}, beat)
        step = {**tail, "beats": [*step["beats"][:i], *tail["beats"]]}
        lines += [f"beat {i}: {line}" for line in said]
    return step, lines
