"""R15 (retour 86): one « Bonjour » per lesson: a greeting written at the head of step 1 (or of
the hook) is removed by the code; the rest of the text is kept as it was."""

from app.generation.hook import clean_hook
from app.scenario.greeting import strip_greeting, strip_step_greeting


def test_greetings_at_the_head_are_removed() -> None:
    assert strip_greeting("Bonjour ! Aujourd'hui, on voit la dérivée.") == (
        "Aujourd'hui, on voit la dérivée."
    )
    assert strip_greeting("Bonjour Léa, on commence par une pente.") == (
        "On commence par une pente."
    )
    assert strip_greeting("Salut à toi ! Regarde ce graphique.") == "Regarde ce graphique."
    assert strip_greeting("Bonjour !") == ""
    assert strip_greeting("bonjour") == ""


def test_other_texts_are_kept() -> None:
    for text in (
        "On dit bonjour à la dérivée.",
        "La dérivée mesure une pente.",
        "Bonjourno n'est pas un mot.",
        "",
    ):
        assert strip_greeting(text) == text


def test_step_one_first_beat() -> None:
    raw = {"id": "s1", "beats": [{"say": "Bonjour ! On regarde une courbe.", "do": []}]}
    fixes = strip_step_greeting(raw, "s1")
    assert raw["beats"][0]["say"] == "On regarde une courbe."
    assert fixes and fixes[0][0] == "s1"


def test_beat_only_greeting_is_dropped_when_another_follows() -> None:
    raw = {"id": "s1", "beats": [{"say": "Bonjour !"}, {"say": "On regarde une courbe."}]}
    strip_step_greeting(raw, "s1")
    assert raw["beats"] == [{"say": "On regarde une courbe."}]


def test_beat_only_greeting_with_actions_is_kept() -> None:
    raw = {"id": "s1", "beats": [{"say": "Bonjour !", "do": [{"op": "write"}]}]}
    assert strip_step_greeting(raw, "s1") == []
    assert raw["beats"][0]["say"] == "Bonjour !"


def test_no_greeting_no_fix() -> None:
    raw = {"id": "s1", "beats": [{"say": "On regarde une courbe."}]}
    assert strip_step_greeting(raw, "s1") == []


def test_hook_without_greeting() -> None:
    assert clean_hook("Bonjour ! Tu t'es déjà demandé pourquoi ça accélère ?") == (
        "Tu t'es déjà demandé pourquoi ça accélère ?"
    )
