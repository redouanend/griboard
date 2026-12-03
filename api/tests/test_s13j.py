"""S13j: an intervention during a step that was prepared (not yet committed) is answered for
that step: « je comprends pas » gets a real explanation, never a mere « D'accord ». Simulated
models only: no paid call."""

from tests.test_judge import client, start  # noqa: F401 - fixture


def _second_step_playing(client, sid: str) -> None:  # noqa: F811
    # s1 played, s2 prepared (asked at the start of s1): the browser now plays s2, and has not
    # asked the step after it yet
    out = client.post(f"/generation/fil/{sid}/suite", json={"after": "s1"}).json()
    assert out["type"] == "step" and out["step"]["id"] == "s2"


def test_not_understood_during_a_prepared_step_is_explained(client) -> None:  # noqa: F811
    sid = start(client)
    _second_step_playing(client, sid)
    out = client.post(
        f"/generation/fil/{sid}/intervention", json={"after": "s2", "text": "Je comprends pas"}
    ).json()
    assert out["forme"] == "autrement"  # before S13j: « orale », a mere « D'accord » said
    mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert mini["type"] == "step" and mini["step"]["id"] == "q1"
    plan = [p["id"] for p in mini["plan"]]
    assert plan.index("q1") == plan.index("s2") + 1


def test_a_board_question_during_a_prepared_step_gets_its_mini_step(client) -> None:  # noqa: F811
    sid = start(client)
    _second_step_playing(client, sid)
    out = client.post(
        f"/generation/fil/{sid}/intervention",
        json={"after": "s2", "text": "Tu peux me montrer le calcul ?"},
    ).json()
    assert out["forme"] == "tableau"
    mini = client.get(f"/generation/fil/{sid}/intervention/etape").json()
    assert mini["type"] == "step"


def test_otherwise_button_during_a_prepared_step(client) -> None:  # noqa: F811
    sid = start(client)
    _second_step_playing(client, sid)
    out = client.post(f"/generation/fil/{sid}/autrement", json={"after": "s2"})
    assert out.status_code == 200 and out.json()["forme"] == "autrement"


def test_a_step_never_written_is_not_playing(client) -> None:  # noqa: F811
    sid = start(client)
    out = client.post(f"/generation/fil/{sid}/autrement", json={"after": "s5"})
    assert out.status_code == 422


def test_the_mode_gives_the_right_word() -> None:
    from app.generation.judge import intervene_message
    from app.generation.prompts import MODE_REMINDERS

    notion = intervene_message(
        "Pourquoi ?", statement="Les dérivées", plan=[], step_title="", sentence="", mode="notion"
    )
    assert "ne dis jamais « l'exercice »" in notion
    assert "jamais « l'exercice »" in MODE_REMINDERS["notion"]
    exercise = intervene_message("Pourquoi ?", statement="x", plan=[], step_title="", sentence="")
    assert "Mon exercice" in exercise


def test_cached_waiting_phrases_never_say_exercise() -> None:
    # S13j: said in both modes (« Une notion » too): never « exercice » nor « énoncé »
    from app.config import get_settings
    from app.voice.tutors import get_tutors

    for tutor in get_tutors(get_settings()).tutors.values():
        for situation in ("accueil", "voyons", "ecoute", "tableau", "autrement", "question"):
            for text in tutor.relances[situation]:
                assert "exercice" not in text.lower() and "énoncé" not in text.lower(), text


def test_one_greeting_per_lesson() -> None:
    from app.voice.tutors import chosen_text, hello_text

    assert hello_text("Léa") == "Bonjour Léa !"
    again = chosen_text(1)
    assert again == "Parfait, on attaque l'exercice 2 !" and "Bonjour" not in again
