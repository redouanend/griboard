"""Repair of an almost valid JSON answer (S08o), written by hand: no library that runs anything,
no `eval`. Only four slips seen in the measures are repaired:

- a missing comma between two values (`} {`, `"a" "b"`, `1 "b"`, `] {`…);
- a comma before a closing bracket (`[1, 2,]`, `{"a": 1,}`);
- closing brackets missing at the end of the text, or before another closing bracket
  (`[{"a": 1]` -> `[{"a": 1}]`);
- M4: a double quote inside a string (`"il dit "oui" ici"`), when what follows it can neither
  end the string nor start another value: escaped.

The repaired text is returned only if `json.loads` reads it at once; anything else (a missing
colon, a cut string…) is left to the model's repair.
"""

import json
import re
from typing import Any

_CLOSE = {"{": "}", "[": "]"}
_LITERAL_START = set("-0123456789tfn")
_LITERAL = r"(?:true|false|null|-?\d[\d.eE+-]*)\s*[,}\]]"  # a literal, then its end


def _inner_quote(text: str, k: int) -> bool:
    """M4 (bench « visuel » of 14/12, « Expecting ',' delimiter »): the quote just before `k`
    is inside a string (`"il dit "oui" ici"`) when what follows can neither end the string
    (`,` `:` `}` `]`, the end) nor start the next value of a missing comma (`"`, a literal)."""
    while k < len(text) and text[k].isspace():
        k += 1
    if k >= len(text) or text[k] in ',:}]"{[':
        return False
    return not re.match(_LITERAL, text[k : k + 64])


def repair_json(text: str) -> tuple[Any, list[str]] | None:
    """(value, what was repaired) for a text that `json.loads` refuses but that the four
    repairs make readable; None otherwise (or if the text was already valid)."""
    try:
        json.loads(text)
        return None
    except json.JSONDecodeError:
        pass
    out: list[str] = []
    stack: list[str] = []
    done: list[str] = []
    # last significant token: "open", "colon", "comma", "value" (a value just ended), "" (start)
    last = ""
    i, n = 0, len(text)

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
        if starts_value and last == "value":
            out.append(",")
            done.append("missing comma added")
        if ch == '"':
            j, inner = i + 1, []
            while True:
                while j < n and text[j] != '"':
                    j += 2 if text[j] == "\\" else 1
                if j >= n:
                    return None  # a cut string: not repaired
                if not _inner_quote(text, j + 1):
                    break
                inner.append(j)  # M4: a quote inside the string, escaped
                j += 1
            piece = text[i : j + 1]
            for k in reversed(inner):
                piece = piece[: k - i] + "\\" + piece[k - i :]
            if inner:
                done.append("quote inside a string escaped")
            out.append(piece)
            i, last = j + 1, "value"
            continue
        if ch in "{[":
            stack.append(ch)
            out.append(ch)
            last = "open"
        elif ch in "}]":
            if last == "comma" and strip_comma():
                done.append("comma before a closing bracket removed")
            opener = "{" if ch == "}" else "["
            if opener in stack:  # brackets left open inside are closed first
                while stack[-1] != opener:
                    out.append(_CLOSE[stack.pop()])
                    done.append("missing closing bracket added")
            if not stack or stack[-1] != opener:
                return None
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
            return None  # anything else is not one of the slips repaired here
        i += 1
    if stack:
        if last == "comma" and strip_comma():
            done.append("comma before a closing bracket removed")
        while stack:
            out.append(_CLOSE[stack.pop()])
            done.append("missing closing bracket added")
    if not done:
        return None
    try:
        value = json.loads("".join(out))
    except json.JSONDecodeError:
        return None
    return value, sorted(set(done))
