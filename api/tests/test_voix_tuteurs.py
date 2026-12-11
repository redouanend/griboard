"""11/12: VOIX_TUTEURS gives every tutor one voice (free while Speechify has no credit)."""

import pytest

from app.config import Settings
from app.voice import tutors as tutors_mod
from app.voice.tutors import get_tutors, load


def test_empty_keeps_each_tutors_voice():
    own = load()
    assert len({t.voice for t in own.tutors.values()}) > 1


def test_forced_voice_replaces_every_tutors_voice():
    found = load(voices={"pocket-estelle"}, forced_voice="pocket-estelle")
    assert {t.voice for t in found.tutors.values()} == {"pocket-estelle"}


def test_unknown_forced_voice_is_refused():
    with pytest.raises(ValueError, match="not in voix.toml"):
        load(voices={"pocket-estelle"}, forced_voice="nope")


def test_the_setting_reaches_get_tutors():
    tutors_mod._cached.cache_clear()
    try:
        found = get_tutors(Settings(voix_tuteurs="pocket-estelle"))
        assert {t.voice for t in found.tutors.values()} == {"pocket-estelle"}
        assert {t.voice for t in get_tutors(Settings(voix_tuteurs="")).tutors.values()} != {
            "pocket-estelle"
        }
    finally:
        tutors_mod._cached.cache_clear()
