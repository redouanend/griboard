"""Reading the model's JSON: whole answers (`extract_json`) and streamed scenarios
(`StreamSplitter`: the header, then each step, as soon as each object is complete)."""

import json
import re
from typing import Any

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


class StreamSplitter:
    """Feeds on the streamed text of `{"header": {...}, "steps": [{...}, ...]}` and returns
    the complete parts as they close: ("header", dict) then ("step", dict) for each step.

    Strings and escapes are tracked, so braces inside texts never count. A part that does not
    parse is returned as ("bad", text) and the split goes on.
    """

    def __init__(self) -> None:
        self.depth = 0
        self.in_string = False
        self.escape = False
        self.key = ""  # last key read at depth 1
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
                        self.key = "".join(self._key_chars)
                        self._key_chars = None
                continue
            if ch == '"':
                self.in_string = True
                if self.depth == 1:
                    self._key_chars = []  # a key or a string value at the top level
                continue
            if ch in "{[":
                self.depth += 1
                if ch == "{" and self.depth == 2 and self.key == "header":
                    self._start, self._kind = i, "header"
                elif ch == "{" and self.depth == 3 and self.key == "steps":
                    self._start, self._kind = i, "step"
            elif ch in "}]":
                if self._start is not None and (
                    (self._kind == "header" and self.depth == 2)
                    or (self._kind == "step" and self.depth == 3)
                ):
                    part = self.text[self._start : i + 1]
                    try:
                        out.append((self._kind, json.loads(part)))
                    except json.JSONDecodeError:
                        out.append(("bad", part))
                    self._start = None
                self.depth -= 1
        return out
