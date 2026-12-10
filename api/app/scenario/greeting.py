"""R15 (retour 86): one « Bonjour » per lesson. The player says the greeting (`_debut`, in the
voice of the tutor chosen) before the title; a greeting written by a model at the head of step 1
(« Bonjour ! Aujourd'hui… ») or of the hook is removed here, by the code, whatever the prompt
said. Only a greeting at the very start of the text is removed, never a word inside it."""

import re

_rx = re.compile  # patterns only (no Python evaluation anywhere)

# « Bonjour », « Bonjour Léa ! », « Salut à toi, », « Hello tout le monde. » … up to the first
# mark that ends it (at most 40 characters after the word: never half a sentence)
_GREETING = _rx(
    r"^\s*(?:re)?(?:bonjour|bonsoir|salut|coucou|hello|hey|hi)\b[^.!?…,;:\n]{0,40}[.!?…,;:]+\s*",
    re.IGNORECASE,
)
_BARE = _rx(r"^\s*(?:re)?(?:bonjour|bonsoir|salut|coucou|hello|hey|hi)\s*$", re.IGNORECASE)


def strip_greeting(text: str) -> str:
    """`text` without a greeting at its head (the rest starts with a capital); "" when it was
    only a greeting."""
    if _BARE.match(text):
        return ""
    found = _GREETING.match(text)
    if not found:
        return text
    rest = text[found.end() :].lstrip()
    return rest[:1].upper() + rest[1:]


def strip_step_greeting(raw: object, step_id: str = "") -> list[tuple[str, str, str]]:
    """The greeting at the head of the first said beat of a raw step removed in place (a beat
    left empty and without action is dropped, when another beat remains); the fixes made."""
    if not isinstance(raw, dict) or not isinstance(raw.get("beats"), list):
        return []
    beats = raw["beats"]
    for i, beat in enumerate(beats):
        if not isinstance(beat, dict) or not isinstance(beat.get("say"), str):
            continue
        if not beat["say"].strip():
            continue
        said = beat["say"]
        rest = strip_greeting(said)
        if rest == said:
            return []
        where = f"beats[{i}].say"
        if rest:
            beat["say"] = rest
        elif not beat.get("do") and len(beats) > 1:
            del beats[i]
        else:
            return []  # a greeting that carries the board's actions: kept rather than broken
        return [(step_id, where, f"salut retiré en tête de l'étape 1 : « {said[:40]} »")]
    return []
