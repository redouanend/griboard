"""Reading the model's JSON: whole answers (`extract_json`) and streamed scenarios
(`StreamSplitter`: the header, then each step, as soon as each object is complete)."""

import json
import re
from typing import Any

from app.generation.repair import repair_json

_FENCE = r"^\s*```[a-zA-Z]*\s*\n?|\n?\s*```\s*$"


class ExtractError(ValueError):
    """The answer holds no readable JSON object."""


def extract_json(text: str) -> dict[str, Any]:
    """The JSON object of an answer: code fences and text around the object are ignored."""
    stripped = re.sub(_FENCE, "", text.strip())
    try:
        value = json.loads(stripped)
    except json.JSONDecodeError:
        start, end = stripped.find("{"), stripped.rfind("}")
        if start < 0 or end <= start:
            raise ExtractError("no JSON object in the answer") from None
        try:
            value = json.loads(stripped[start : end + 1])
        except json.JSONDecodeError as err:
            raise ExtractError(f"invalid JSON: {err.msg} at char {err.pos}") from None
    if not isinstance(value, dict):
        raise ExtractError("the answer must be a JSON object")
    return value


def extract_json_fixed(text: str) -> tuple[dict[str, Any], list[str]]:
    """`extract_json`, then (S08o) the small repairs of `repair.repair_json` on an answer that
    is almost valid JSON: (object, what was repaired). Raises the first ExtractError if the
    repair does not give a JSON object at once."""
    try:
        return extract_json(text), []
    except ExtractError as err:
        stripped = re.sub(_FENCE, "", text.strip())
        start = stripped.find("{")
        first = _first_object(stripped, start)
        if first is not None:  # S08p: text after a complete object ("Extra data")
            return first, ["extra data after the JSON object left out"]
        repaired = repair_json(stripped[start:]) if start >= 0 else None
        if repaired is None or not isinstance(repaired[0], dict):
            raise err from None
        return repaired


def _first_object(text: str, start: int) -> dict[str, Any] | None:
    """The first complete JSON object of `text` from `start`, when something follows it
    (S08p: the model wrote a second object or a stray bracket after the answer)."""
    if start < 0:
        return None
    try:
        value, end = json.JSONDecoder().raw_decode(text, start)
    except json.JSONDecodeError:
        return None
    if not isinstance(value, dict) or not text[end:].strip():
        return None
    return value


class StreamSplitter:
    """Feeds on the streamed text of `{"header": {...}, "steps": [{...}, ...]}` and returns
    the complete parts as they close: ("header", dict) then ("step", dict) for each step.

    Strings and escapes are tracked, so braces inside texts never count. A part that does not
    parse is repaired when `repair` is set and `repair_json` can (S08o: ("repaired",
    (kind, what)) comes just before it), else returned as ("bad", text); the split goes on.

    S11g2: with `beats` set, each beat of a step's `beats` list is also returned as
    ("beat", dict) as soon as it closes (before its step), when it parses as it is.
    """

    def __init__(self, repair: bool = False, beats: bool = False) -> None:
        self.repair = repair  # S08o: au fil only
        self.beats = beats  # S11g2: the beats of a step, before the step closes
        self.depth = 0
        self.in_string = False
        self.escape = False
        self.key = ""  # last key read at depth 1
        self.step_key = ""  # S11g2: last key read at depth 3 (in a step)
        self._beat: int | None = None
        self._key_chars: list[str] | None = None
        self._start: int | None = None  # where the current part starts in `text`
        self._kind = ""
        self.text = ""

    def feed(self, chunk: str) -> list[tuple[str, Any]]:
        out: list[tuple[str, Any]] = []
        base = len(self.text)
        self.text += chunk
        for offset, ch in enumerate(chunk):
            i = base + offset
            if self.in_string:
                if self._key_chars is not None and not self.escape and ch != '"':
                    self._key_chars.append(ch)
                if self.escape:
                    self.escape = False
                elif ch == "\\":
                    self.escape = True
                elif ch == '"':
                    self.in_string = False
                    if self._key_chars is not None:
                        if self.depth == 1:
                            self.key = "".join(self._key_chars)
                        else:
                            self.step_key = "".join(self._key_chars)
                        self._key_chars = None
                continue
            if ch == '"':
                self.in_string = True
                if self.depth == 1 or (self.beats and self.depth == 3 and self._kind == "step"):
                    self._key_chars = []  # a key or a string value at the top level (in a step)
                continue
            if ch in "{[":
                self.depth += 1
                if ch == "{" and self.depth == 2 and self.key == "header":
                    self._start, self._kind = i, "header"
                elif ch == "{" and self.depth == 3 and self.key == "steps":
                    self._start, self._kind = i, "step"
                    self.step_key = ""
                elif (
                    ch == "{"
                    and self.beats
                    and self.depth == 5
                    and self._kind == "step"
                    and self._start is not None
                    and self.step_key == "beats"
                ):
                    self._beat = i
            elif ch in "}]":
                if self._beat is not None and ch == "}" and self.depth == 5:
                    try:
                        beat = json.loads(self.text[self._beat : i + 1])
                    except json.JSONDecodeError:
                        beat = None
                    if isinstance(beat, dict):
                        out.append(("beat", beat))
                    self._beat = None
                if self._start is not None and (
                    (self._kind == "header" and self.depth == 2)
                    or (self._kind == "step" and self.depth == 3)
                ):
                    part = self.text[self._start : i + 1]
                    try:
                        out.append((self._kind, json.loads(part)))
                    except json.JSONDecodeError:
                        fixed = repair_json(part) if self.repair else None
                        if fixed is not None and isinstance(fixed[0], dict):
                            out += [("repaired", (self._kind, fixed[1])), (self._kind, fixed[0])]
                        else:
                            out.append(("bad", part))
                    self._start = None
                self.depth -= 1
        return out
