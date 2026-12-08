"""S14d: one teaching method per tutor, a few lines added to the tutor's tone (the second
block of the system prompt). The structure of the lesson never changes.

All simulated: no paid call.
"""

import json

from app.config import Settings
from app.generation.fil import FilGenerator
from app.generation.prompts import system_prompt
from app.providers.llm import LLMMessage
from app.providers.registry import get_registry
from app.providers.voices import get_voices
from app.voice import tutors as tut

SETTINGS = Settings(_env_file=None)
TUTORS = tut.load(voices=set(get_voices(SETTINGS)))

# the method of each tutor (DECISIONS, « Stratégie », 07/12): words its lines must hold
METHODS = {
    "lea": ("pas à pas", "petites étapes"),
    "hugo": ("exercices types", "recette"),
    "ines": ("l'image et l'intuition", "schéma"),
    "samuel": ("démonstration", "justifies"),
}


def test_each_tutor_has_its_own_method() -> None:
    assert set(TUTORS.tutors) == set(METHODS)
    methods = {t.id: t.method.strip() for t in TUTORS.tutors.values()}
    assert len(set(methods.values())) == 4
    for tid, words in METHODS.items():
        assert methods[tid].startswith("Ta méthode : ")
        for word in words:
            assert word in methods[tid], (tid, word)
        assert 100 < len(methods[tid]) < 320  # a few lines


def test_the_method_goes_in_the_tone_after_the_character() -> None:
    for t in TUTORS.tutors.values():
        tone = t.tone()
        assert tone.startswith(tut.TONE_HEAD) and tone.endswith(t.method.strip() + "\n")
        assert tone.index(t.character.strip()) < tone.index(t.method.strip())
        # the rule that protects the lesson is still said, before the tutor's lines
        assert "jamais la structure de la leçon, le tableau, le format ni les calculs" in tone
        assert len(tone) < 900


def test_the_prompt_sent_holds_the_method_in_the_second_block_only() -> None:
    spec = get_registry(SETTINGS).get("haiku")
    common = system_prompt()
    for t in TUTORS.tutors.values():
        request = FilGenerator(spec, system=common, tone=t.tone())._request(
            spec, [LLMMessage("user", "x")]
        )
        assert request.system == common  # the common part (first cache point) is untouched
        assert t.method.strip() not in request.system
        assert t.method.strip() in request.system_extra
        others = [o.method.strip() for o in TUTORS.tutors.values() if o.id != t.id]
        assert not any(o in request.full_system for o in others)


def test_a_tutor_without_method_keeps_the_old_tone() -> None:
    lea = TUTORS.tutors["lea"]
    plain = tut.Tutor(**{**lea.__dict__, "method": ""})
    assert plain.tone() == tut.TONE_HEAD + lea.character.strip() + "\n"


def test_the_card_line_says_the_method_and_no_prompt_line_goes_out() -> None:
    for t in TUTORS.tutors.values():
        public = t.public()
        assert public["summary"] == t.summary and len(t.summary) < 60
        dumped = json.dumps(public, ensure_ascii=False)
        assert "Ta méthode" not in dumped and t.character[:30] not in dumped
    assert "petites étapes" in TUTORS.tutors["lea"].summary
    assert "exercices types" in TUTORS.tutors["hugo"].summary
    assert "l'image et l'intuition" in TUTORS.tutors["ines"].summary
    assert "démontre" in TUTORS.tutors["samuel"].summary
