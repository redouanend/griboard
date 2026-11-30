"""The architect's scene plan (docs/PROMPT_PLAN.md), read while it streams.

The plan is plain text cut by top-level headings: `# EN-TÊTE`, `# ÉTAPE n — titre (kind: …;
tableau: …; dur ≈ 40 s)`, …, `# ÉTAT FINAL`. `PlanSplitter.feed()` returns each section once
it is complete, that is when the next top-level heading starts; `close()` returns the last one
when the stream ends. Only whole lines are read, so a heading cut between two chunks is never
taken for a shorter one. Code fences around the plan are ignored; `## …` lines and unknown
`# …` headings are content of the current section.

Steps are numbered in their order of appearance (the number written by the architect is kept
in `written_num`): the executor always receives step n after step n - 1.
"""

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

HEADER, STEP, FINAL = "header", "step", "final"

_HEADING = r"^#(?!#)\s*(.+?)\s*$"
_STEP = r"^ETAPE\s*(\d+)?\s*(?:[—–:-]\s*)?(.*)$"
_KIND = r"kind\s*[:=]\s*(explain|question)"
_DUR = r"dur(?:ée)?\s*[:=≈~]*\s*(\d+(?:[.,]\d+)?)"
_FENCE = r"^\s*```"
DEFAULT_DUR = 40.0
TITLE_MAX = 80


def _plain(text: str) -> str:
    """Upper case without accents: `Étape` -> `ETAPE`, `EN-TÊTE` -> `EN-TETE`."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(c for c in nfkd if not unicodedata.combining(c)).upper()


@dataclass
class Section:
    kind: str  # HEADER, STEP or FINAL
    heading: str  # the heading line, without "# "
    text: str  # the whole section, heading line included
    num: int = 0  # step number in order of appearance (1, 2, ...)
    written_num: int | None = None  # the number written by the architect
    title: str = ""
    step_kind: str = "explain"
    dur: float = DEFAULT_DUR

    @property
    def step_id(self) -> str:
        return f"s{self.num}"

    def plan_item(self) -> dict[str, Any]:
        """The header's `plan` entry of this step (the code owns the plan, not the executor)."""
        title = self.title or f"Étape {self.num}"
        return {"id": self.step_id, "title": title, "kind": self.step_kind, "dur": self.dur}


def classify(heading: str) -> tuple[str, re.Match | None]:
    plain = _plain(heading)
    if plain.startswith("EN-TETE") or plain.startswith("EN TETE") or plain == "ENTETE":
        return HEADER, None
    if plain.startswith("ETAT FINAL"):
        return FINAL, None
    m = re.match(_STEP, plain)
    if m:
        return STEP, m
    return "", None


def _step_fields(section: Section, heading: str) -> None:
    # the title: the heading after "ÉTAPE n —", without the parenthesised settings
    body = re.sub(r"^\s*[ÉEée]tape\s*\d*\s*[—–:-]?\s*", "", heading, flags=re.I)
    paren = body.rfind("(")
    settings = body[paren:] if paren >= 0 else ""
    title = (body[:paren] if paren >= 0 else body).strip(" —–-:")
    section.title = title[:TITLE_MAX].strip()
    k = re.search(_KIND, settings or heading, re.I)
    if k:
        section.step_kind = k.group(1).lower()
    d = re.search(_DUR, settings or heading, re.I)
    if d:
        dur = float(d.group(1).replace(",", "."))
        section.dur = dur if 0 < dur <= 600 else DEFAULT_DUR


class PlanSplitter:
    """Cuts the streamed plan into complete sections, in order."""

    def __init__(self) -> None:
        self.text = ""  # everything received
        self._pending = ""  # the current incomplete line
        self._current: Section | None = None
        self._lines: list[str] = []
        self._steps = 0
        self.preamble = ""  # text before the first heading (ignored, kept for debugging)

    @property
    def current_kind(self) -> str:
        """The kind of the section being written ("" before the first heading)."""
        return self._current.kind if self._current is not None else ""

    def feed(self, chunk: str) -> list[Section]:
        self.text += chunk
        self._pending += chunk
        out: list[Section] = []
        while "\n" in self._pending:
            line, self._pending = self._pending.split("\n", 1)
            done = self._line(line)
            if done is not None:
                out.append(done)
        return out

    def close(self) -> list[Section]:
        """The end of the stream: the last line and the last section."""
        out: list[Section] = []
        if self._pending:
            done = self._line(self._pending)
            self._pending = ""
            if done is not None:
                out.append(done)
        if self._current is not None:
            out.append(self._finish())
        return out

    def _line(self, line: str) -> Section | None:
        line = line.rstrip("\r")
        if re.match(_FENCE, line):
            return None
        m = re.match(_HEADING, line)
        kind, step = classify(m.group(1)) if m else ("", None)
        if not kind:
            if self._current is None:
                self.preamble += line + "\n"
            else:
                self._lines.append(line)
            return None
        done = self._finish() if self._current is not None else None
        heading = m.group(1)
        section = Section(kind, heading, "")
        if kind == STEP:
            self._steps += 1
            section.num = self._steps
            section.written_num = int(step.group(1)) if step and step.group(1) else None
            _step_fields(section, heading)
        self._current = section
        self._lines = [line]
        return done

    def _finish(self) -> Section:
        section = self._current
        assert section is not None
        section.text = "\n".join(self._lines).strip() + "\n"
        self._current, self._lines = None, []
        return section


def split_plan(text: str) -> list[Section]:
    """All the sections of a whole plan."""
    splitter = PlanSplitter()
    return splitter.feed(text) + splitter.close()


def plan_of(scenario: dict[str, Any]) -> str:
    """A scene plan in the format of docs/PROMPT_PLAN.md, made from a written scenario: the
    simulated architect (`--simule`, tests). Only what the executor needs to find the step."""
    header = scenario.get("header", {})
    lines = [
        "# EN-TÊTE",
        f"titre: {header.get('title', '')}",
        f"mode: {header.get('mode', 'exercise')} ; langue: {header.get('lang', 'fr')}",
    ]
    for c in header.get("consts", []):
        lines.append(f"données (consts): {c.get('name')} = {c.get('value')}")
    for v in header.get("vars", []):
        lines.append(f"variables animées (vars/defs): {v.get('name')}")
    plan = {p.get("id"): p for p in header.get("plan", [])}
    for n, step in enumerate(scenario.get("steps", []), 1):
        p = plan.get(step.get("id"), {})
        title = p.get("title", step.get("title", f"Étape {n}"))
        kind = step.get("kind", p.get("kind", "explain"))
        dur = p.get("dur", 40)
        lines += ["", f"# ÉTAPE {n} — {title} (kind: {kind} ; tableau: b1 ; dur ≈ {dur:g} s)"]
        lines.append("temps:")
        for i, beat in enumerate(step.get("beats", []), 1):
            lines.append(f"{i}. dit: « {beat.get('say', '')} »")
    lines += ["", "# ÉTAT FINAL", "b1 : la scène clé et les résultats."]
    return "\n".join(lines) + "\n"
