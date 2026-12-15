"""Repair of an almost valid JSON answer (S08o), written by hand: no library that runs anything,
no `eval`. Only the slips seen in the measures are repaired:

- a missing comma between two values (`} {`, `"a" "b"`, `1 "b"`, `] {`…);
- a comma before a closing bracket (`[1, 2,]`, `{"a": 1,}`);
- closing brackets missing at the end of the text, or before another closing bracket
  (`[{"a": 1]` -> `[{"a": 1}]`);
- M4: a double quote inside a string (`"il dit "oui" ici"`), when what follows it can neither
  end the string nor start another value: escaped;
- R45 (bench Haiku of 14/12, « Expecting ',' delimiter » on a step of the tank, not repaired):
  a closing bracket too many (`{"a": 1}}, {"b": 2}`), a closing bracket of the wrong kind
  (`[1, 2}`), an object left open before the next element of its list
  (`[{"a": 1, {"b": 2}]`), a list left open before the next key of its object
  (`{"a": [1, "b": 2}`), and a quote inside a string followed by a comma or a colon
  (`"il dit "oui", puis"`: what comes after the comma is not a key).

A bracket that does not match may be read several ways (one missing before it, this one too
many, the wrong kind): each way is tried (a few scans, `MAX_RUNS`) and the reading with the
fewest repairs that `json.loads` reads at once is kept; anything else (a missing colon, a cut
string…) is left to the model.
"""

import json
import re
from typing import Any

_CLOSE = {"{": "}", "[": "]"}
_LITERAL_START = set("-0123456789tfn")
_LITERAL = r"(?:true|false|null|-?\d[\d.eE+-]*)\s*[,}\]]"  # a literal, then its end
_rx = re.compile  # patterns only
_STRING_END = _rx(r'[^"\\]*(?:\\.[^"\\]*)*"', re.DOTALL)  # up to the next bare quote
_KEY = _rx(r"[A-Za-z_][A-Za-z0-9_]*")  # a key of the schema (never a sentence)
_FAILED: Any = object()
MAX_RUNS = 32  # R45: scans of one text (the readings of its brackets that do not match)
MAX_PICKS = 2  # at most two brackets read another way than the first reading

MISSING_COMMA = "missing comma added"
MISSING_CLOSE = "missing closing bracket added"
EXTRA_COMMA = "comma before a closing bracket removed"
INNER_QUOTE = "quote inside a string escaped"
STRAY_CLOSE = "closing bracket too many left out"  # R45
WRONG_CLOSE = "closing bracket of the wrong kind replaced"  # R45


def _skip(text: str, k: int) -> int:
    while k < len(text) and text[k].isspace():
        k += 1
    return k


def _starts_value(text: str, k: int) -> bool:
    """What is at `k` can start the next value of a list (or end the list)."""
    return k >= len(text) or text[k] in '"{[}]' or bool(re.match(_LITERAL, text[k : k + 64]))


def _inner_quote(text: str, k: int, key: bool = False, top: str = "") -> bool:
    """M4 (bench « visuel » of 14/12, « Expecting ',' delimiter »): the quote just before `k`
    is inside a string (`"il dit "oui" ici"`) when what follows can neither end the string
    (`,` `:` `}` `]`, the end) nor start the next value of a missing comma (`"`, a literal).

    R45: for a value (`key` unset; `top`: the bracket it is in), a colon never ends the value
    of a key (`"le "volume" : V"`), and a comma ends it only before what a comma can announce: a key
    and its colon in an object, a value in a list (`"il dit "oui", puis on avance"`)."""
    k = _skip(text, k)
    if k >= len(text) or text[k] in '}]"{[':
        return False
    if text[k] == ":":
        return not key and top == "{"
    if text[k] == ",":
        if key or not top:
            return False
        after = _skip(text, k + 1)
        if top == "[":
            return not _starts_value(text, after)
        if after >= len(text) or text[after] in "{[}]":
            return False  # a trailing comma, or an object left open (repaired further on)
        if text[after] != '"':
            return True  # in an object, a comma announces a key
        end = _STRING_END.match(text, after + 1)
        if end is None:
            return False
        colon = _skip(text, end.end())
        return colon < len(text) and text[colon] != ":"
    return not re.match(_LITERAL, text[k : k + 64])


def _scan(text: str, picks: tuple[int, ...]) -> tuple[Any, list[str], list[int]]:
    """One reading of `text`: (value or `_FAILED`, the repairs made, the number of ways of each
    bracket that did not match). `picks`: the way taken for the first of them (0 after)."""
    out: list[str] = []
    stack: list[str] = []
    done: list[str] = []
    ways: list[int] = []
    # last significant token: "open", "colon", "comma", "value" (a value just ended), "" (start)
    last = ""
    i, n = 0, len(text)

    def pick(count: int) -> int:
        ways.append(count)
        k = len(ways) - 1
        return picks[k] if k < len(picks) else 0

    def strip_comma() -> bool:
        k = len(out) - 1
        while k >= 0 and out[k].isspace():
            k -= 1
        if k >= 0 and out[k] == ",":
            del out[k]
            return True
        return False

    while i < n:
        ch = text[i]
        if ch.isspace():
            out.append(ch)
            i += 1
            continue
        starts_value = ch in '{["' or ch in _LITERAL_START
        in_object = bool(stack) and stack[-1] == "{"
        if starts_value and ch != '"' and in_object and last in ("comma", "value"):
            # R45: a key is expected and a value comes: the object was not closed before the
            # next element of its list (`[{"a": 1, {"b": 2}]`)
            comma = last == "comma" and strip_comma()
            out.append(_CLOSE[stack.pop()])
            done.append(MISSING_CLOSE)
            if comma:
                out.append(",")
            last = "comma" if comma else "value"
            continue  # the same character, read again in the bracket around
        if ch == '"' and stack and stack[-1] == "[" and last in ("comma", "value"):
            # R45: a key and its colon in a list: the list was not closed before the next key
            # of its object (`"hints": ["a", "solution": […]`), or the object just closed had
            # one closing bracket too many (`[{"el": {…}}, "fade": true}]`)
            end = _STRING_END.match(text, i + 1)
            if (
                end
                and _KEY.fullmatch(text, i + 1, end.end() - 1)
                and text.startswith(":", _skip(text, end.end()))
            ):
                k = len(out) - 1
                while k >= 0 and (out[k].isspace() or out[k] == ","):
                    k -= 1
                closes = len(stack) >= 2 and stack[-2] == "{"
                reopens = k >= 0 and out[k] == "}"
                way = pick(2) if closes and reopens else 0 if closes else 1 if reopens else 2
                if way == 0:
                    comma = last == "comma" and strip_comma()
                    out.append(_CLOSE[stack.pop()])
                    done.append(MISSING_CLOSE)
                    if comma:
                        out.append(",")
                    last = "comma" if comma else "value"
                    continue
                if way == 1:
                    del out[k]
                    stack.append("{")
                    done.append(STRAY_CLOSE)
                    continue
        if starts_value and last == "value":
            out.append(",")
            done.append(MISSING_COMMA)
        if ch == '"':
            key = in_object and last != "colon"
            top = stack[-1] if stack else ""
            j, inner = i + 1, []
            while True:
                end = _STRING_END.match(text, j)
                if end is None:
                    return _FAILED, done, ways  # a cut string: not repaired
                j = end.end() - 1
                if not _inner_quote(text, j + 1, key, top):
                    break
                inner.append(j)  # M4: a quote inside the string, escaped
                j += 1
            piece = text[i : j + 1]
            for k in reversed(inner):
                piece = piece[: k - i] + "\\" + piece[k - i :]
            if inner:
                done.append(INNER_QUOTE)
            out.append(piece)
            i, last = j + 1, "value"
            continue
        if ch in "{[":
            stack.append(ch)
            out.append(ch)
            last = "open"
        elif ch in "}]":
            if last == "comma" and strip_comma():
                done.append(EXTRA_COMMA)
                last = "value"
            opener = "{" if ch == "}" else "["
            if not stack:  # R45: after the end of the answer
                done.append(STRAY_CLOSE)
                i += 1
                continue
            if stack[-1] != opener:
                # R45: three readings: brackets left open inside are closed first (S08o, when
                # its own bracket is open), this bracket is too many, or of the wrong kind
                way = pick(3) if opener in stack else 1 + pick(2)
                if way == 1:
                    done.append(STRAY_CLOSE)
                    i += 1
                    continue
                if way == 2:
                    done.append(WRONG_CLOSE)
                    opener = stack[-1]
                    ch = _CLOSE[opener]
                while stack[-1] != opener:
                    out.append(_CLOSE[stack.pop()])
                    done.append(MISSING_CLOSE)
            stack.pop()
            out.append(ch)
            last = "value"
        elif ch == ":":
            out.append(ch)
            last = "colon"
        elif ch == ",":
            out.append(ch)
            last = "comma"
        elif ch in _LITERAL_START:
            j = i
            while j < n and (text[j].isalnum() or text[j] in "+-."):
                j += 1
            out.append(text[i:j])
            i, last = j, "value"
            continue
        else:
            return _FAILED, done, ways  # anything else is not one of the slips repaired here
        i += 1
    if stack:
        if last == "comma" and strip_comma():
            done.append(EXTRA_COMMA)
        while stack:
            out.append(_CLOSE[stack.pop()])
            done.append(MISSING_CLOSE)
    if not done:
        return _FAILED, done, ways
    try:
        return json.loads("".join(out)), done, ways
    except json.JSONDecodeError:
        return _FAILED, done, ways


def repair_json(text: str) -> tuple[Any, list[str]] | None:
    """(value, what was repaired) for a text that `json.loads` refuses but that the repairs
    make readable; None otherwise (or if the text was already valid)."""
    try:
        json.loads(text)
        return None
    except json.JSONDecodeError:
        pass
    best: tuple[Any, list[str]] | None = None
    queue: list[tuple[int, ...]] = [()]
    runs = 0
    while queue and runs < MAX_RUNS:
        picks = queue.pop(0)
        runs += 1
        value, done, ways = _scan(text, picks)
        if value is not _FAILED and (best is None or len(done) < len(best[1])):
            best = (value, done)
            if len(done) <= 1:
                break  # nothing shorter
        if sum(1 for p in picks if p) >= MAX_PICKS:
            continue
        for k in range(len(picks), len(ways)):  # each later bracket, read another way
            queue += [(*picks, *([0] * (k - len(picks))), w) for w in range(1, ways[k])]
    if best is None:
        return None
    return best[0], sorted(set(best[1]))
