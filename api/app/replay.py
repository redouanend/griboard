"""B2 (DECISIONS 11/12 03 h 10): the replay of a board, shared by a public link.

The student shares a board of « Mes tableaux »: the browser sends the copy of the lesson it
keeps (header and steps, lib/lesson/revisit.ts) and, when the box « Inclure mes questions » is
ticked, the questions it asked. This module turns it into the snapshot played by the public
page, without any call to a model or a voice:

- the steps are validated as the player's (`validate_scenario`, partial: a lesson stopped
  midway is a board too);
- the student's first name never stays: a whole word equal to it is taken out of every text
  (the spoken start « Bonjour … ! » is never part of a board anyway); the document (statement,
  photo, PDF) is never sent;
- the voice of each beat is looked up in the voice cache only (`VoiceCache.get`, by the same
  fingerprint as the lesson): a beat said is served from the cache (`/api/voix/lecon/…`), a
  beat whose sentence is not there (another voice, a text changed) plays without sound, never
  synthesized again;
- the student's questions stay only when asked, each placed after the step it was asked at.
"""

import re
import secrets
import unicodedata
from typing import Any

from app.providers.tts import WordTiming
from app.providers.voices import VoiceSpec
from app.scenario.metrics import DEFAULT_FONT, student_font
from app.scenario.timeline import playing
from app.scenario.validate import validate_scenario
from app.voice.lesson import VoiceCache, fingerprint, group_beats, says_of, split_group
from app.voice.speech import align_words, spoken_text

FORMAT = 1
TOKEN_BYTES = 16  # 22 characters of base64url: never guessed
MAX_QUESTIONS = 40
MAX_QUESTION = 300
MAX_PREVIEW = 400 * 1024  # bytes of the JPEG preview
ANCHORS_MAX = 200


def new_token() -> str:
    return secrets.token_urlsafe(TOKEN_BYTES)


TOKEN = r"[A-Za-z0-9_-]{16,32}"  # re.fullmatch


# --- the first name -------------------------------------------------------------------------


def _fold(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", text) if unicodedata.category(c) != "Mn"
    ).casefold()


def name_pattern(names: list[str]) -> str | None:
    """A whole word equal to one of `names` (case and accents ignored), None without one."""
    words = sorted({_fold(n.strip()) for n in names if n and len(n.strip()) >= 2}, key=len)
    if not words:
        return None
    alts = "|".join(re.escape(w) for w in reversed(words))
    return rf"(?i)(?<![\w-])(?:{alts})(?![\w-])"


def _without_name(text: str, pattern: str) -> str:
    folded = _fold(text)
    if len(folded) != len(text):  # a ligature or a combined letter: matched on the text itself
        folded = text
    spans = [m.span() for m in re.finditer(pattern, folded)]
    if not spans:
        return text
    out, last = [], 0
    for a, b in spans:
        out.append(text[last:a])
        last = b
    out.append(text[last:])
    joined = "".join(out)
    joined = re.sub(r"[ \t]+([,.…])", r"\1", joined)  # « Bravo , » → « Bravo, »
    joined = re.sub(r",(\s*[!?;:])", r"\1", joined)  # « Bravo, ! » → « Bravo ! »
    joined = re.sub(r",\s*\.", ".", joined)
    joined = re.sub(r",(\s*,)+", ",", joined)  # « Bravo, Élodie, » → « Bravo, »
    return re.sub(r"[ \t]{2,}", " ", joined).strip()


def scrub(value: Any, pattern: str | None) -> Any:
    """Every text of `value` (nested lists and objects) without the first name."""
    if pattern is None:
        return value
    if isinstance(value, str):
        return _without_name(value, pattern)
    if isinstance(value, list):
        return [scrub(v, pattern) for v in value]
    if isinstance(value, dict):
        return {k: scrub(v, pattern) for k, v in value.items()}
    return value


# --- the lesson -----------------------------------------------------------------------------


class ReplayInvalid(ValueError):
    pass


def check_lesson(lesson: dict[str, Any]) -> dict[str, Any]:
    """{"header", "steps"} as the player reads them (validated, partial), or ReplayInvalid."""
    header, steps = lesson.get("header"), lesson.get("steps")
    if not isinstance(header, dict) or not isinstance(steps, list) or not steps:
        raise ReplayInvalid("Ce tableau est vide.")
    with playing(None), student_font(DEFAULT_FONT):
        report = validate_scenario({"header": header, "steps": steps}, complete=False)
    if report.scenario is None:
        raise ReplayInvalid("Ce tableau ne peut pas être rejoué.")
    return {"header": header, "steps": steps}


def clean_fil(fil: Any) -> dict[str, Any] | None:
    """The answer zones of the board (A2 `ancres`, R18 `pages`): where the player writes them."""
    if not isinstance(fil, dict):
        return None
    out: dict[str, Any] = {}
    for key in ("ancres", "pages"):
        raw = fil.get(key)
        if isinstance(raw, dict):
            items = [(str(k)[:40], str(v)[:40]) for k, v in list(raw.items())[:ANCHORS_MAX]]
            if items:
                out[key] = dict(items)
    return out or None


def clean_questions(
    raw: list[Any], steps: list[dict[str, Any]], pattern: str | None
) -> list[dict[str, str]]:
    """The student's questions kept for the replay: a text (300 characters at most, without
    the first name) after a step of the board."""
    ids = {str(s.get("id", "")) for s in steps}
    out: list[dict[str, str]] = []
    for q in raw[:MAX_QUESTIONS]:
        if not isinstance(q, dict):
            continue
        after, text = str(q.get("after", ""))[:40], str(q.get("text", "")).strip()
        text = scrub(re.sub(r"\s+", " ", text)[:MAX_QUESTION], pattern)
        if after in ids and text:
            out.append({"after": after, "text": text})
    return out


# --- the voice, from the cache only ---------------------------------------------------------


def _beat(say: str, said: Any) -> dict[str, Any]:
    timings = [WordTiming(w["word"], w["start"], w["end"]) for w in said.words]
    aligned = align_words(say, timings)
    return {
        "url": said.url,
        "duration": said.duration_s,
        "words": [w.as_dict() for w in aligned] if aligned else None,
    }


def cached_beats(
    says: list[str], specs: list[VoiceSpec], cache: VoiceCache, groups: bool = True
) -> list[dict[str, Any] | None]:
    """The voice of each `say` found in the cache (first voice of `specs` that said it), never
    synthesized: None for a beat without speech or not in the cache. SN1: beats said by groups
    are found by their group too."""
    out: list[dict[str, Any] | None] = [None] * len(says)
    for i, say in enumerate(says):
        text = spoken_text(say)
        if not text:
            continue
        for spec in specs:
            said = cache.get(fingerprint(spec, text))
            if said is not None:
                out[i] = _beat(say, said)
                break
    if not groups:
        return out
    for spec in specs:
        if not spec.word_timings:
            continue
        for indexes in group_beats(says):
            if len(indexes) < 2 or any(out[i] is not None for i in indexes):
                continue
            mine = [says[i] for i in indexes]
            said = cache.get(fingerprint(spec, " ".join(spoken_text(s) for s in mine)))
            parts = split_group(mine, said) if said is not None else None
            for i, part in zip(indexes, parts or [], strict=False):
                out[i] = part
    return out


def cached_voices(
    steps: list[dict[str, Any]], specs: list[VoiceSpec], cache: VoiceCache
) -> dict[str, dict[str, Any]]:
    """{step id: {"beats", "solution"}} from the cache; a step without any sound is left out."""
    out: dict[str, dict[str, Any]] = {}
    for step in steps:
        step_id, beats, solution = says_of(step)
        found = {
            "beats": cached_beats(beats, specs, cache),
            "solution": cached_beats(solution, specs, cache),
        }
        if any(found["beats"]) or any(found["solution"]):
            out[step_id] = found
    return out


def voice_order(voices: dict[str, VoiceSpec], first: list[str]) -> list[VoiceSpec]:
    """The voices to look in, `first` (the lesson's voice, its tutor's) before the others."""
    names = [n for n in first if n in voices]
    names += [n for n in voices if n not in names]
    return [voices[n] for n in names]


def snapshot(
    lesson: dict[str, Any],
    *,
    names: list[str],
    specs: list[VoiceSpec],
    cache: VoiceCache,
    questions: list[Any] | None = None,
    fil: Any = None,
    rhythm: dict[str, float] | None = None,
    pauses: dict[str, float] | None = None,
) -> dict[str, Any]:
    """What the public page plays (see the module docstring). `questions`: None when the box
    « Inclure mes questions » is not ticked (none kept, whatever was sent)."""
    pattern = name_pattern(names)
    checked = check_lesson(scrub(lesson, pattern))
    out: dict[str, Any] = {
        "v": FORMAT,
        "scenario": checked,
        "voices": cached_voices(checked["steps"], specs, cache),
    }
    kept_fil = clean_fil(fil)
    if kept_fil:
        out["fil"] = kept_fil
    if questions is not None:
        out["questions"] = clean_questions(questions, checked["steps"], pattern)
    if rhythm:
        out["rhythm"] = rhythm
    if pauses:
        out["pauses"] = pauses
    return out


def is_jpeg(data: bytes) -> bool:
    return len(data) > 4 and data[:3] == b"\xff\xd8\xff"
