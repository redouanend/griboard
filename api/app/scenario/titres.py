"""R43 (trial of 15/12): the list prefixes a model copies from the statement into its titles.

The statement numbers its sub-questions (« 1) », « 2) », « a. », « 2- »…) and the model
reprises them: the board showed « 1) À ton avis… » at the 2nd step, the programme
« 3. 1) Temps de chute ». Only the number of the programme is shown: the code removes these
prefixes from the plan's titles and from the section titles of a step (then numbers the first
section of the step as the programme does, `generation.ecrit_oral.numbered`)."""

from __future__ import annotations

import re

_rx = re.compile  # patterns only (no Python evaluation)

# one list prefix: « 1) », « 1. », « 1- », « 1 – », « (1) », « 1.2) », « a) », « a. », « b- »,
# « I. », « IV) », « 1° », « Q1 : »/« Q1) »; always followed by a space (« a.b » or « 3.5 m »
# never), and a letter alone only before « ) », « . », « - » (never a word: « À ton avis »).
_PREFIX = _rx(
    r"\s*(?:"
    r"\(\s*(?:\d{1,2}|[a-zA-Z]|[IVX]{1,4})\s*\)"  # (1) (a) (II)
    r"|(?:\d{1,2}(?:\.\d{1,2})*|[a-zA-Z]|[IVX]{1,4})\s*[).]"  # 1) 1. 1.2) a) a. IV.
    r"|(?:\d{1,2}|[a-zA-Z]|[IVX]{1,4})\s*[-–—]"  # 2- a - II –
    r"|\d{1,2}\s*°"  # 1°
    r"|Q\s*\d{1,2}\s*[:).-]"  # Q1 : Q2)
    r")\s+"
)


def list_prefix(title: str) -> str:
    """The list prefixes at the start of `title` (several: « 3. 1) »), or ""."""
    at = 0
    while m := _PREFIX.match(title, at):
        at = m.end()
    return title[:at]


def unprefixed(title: str) -> str:
    """`title` without its list prefixes; a title that is only a prefix stays as it is."""
    head = list_prefix(title)
    rest = title[len(head) :].strip()
    return rest if head and rest else title.strip() if head else title
