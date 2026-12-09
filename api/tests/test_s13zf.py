"""S13zf: the programme is said whole (trial of 08/12, evening: « Question 2 » said twice)."""

from app.voice.tutors import SAY_FIT, plan_texts, start_texts

SAME_START = [
    "Question 1 : lire le schéma de la machine",
    "Question 2 : écrire les micro-opérations de ADD",
    "Question 2 : en déduire le nombre de cycles",
    "Bilan",
]


def test_lines_with_the_same_start_are_said_whole_and_distinct():
    plan = plan_texts(SAME_START)
    assert plan == [
        "On va voir quatre choses : question 1, lire le schéma de la machine ; "
        "question 2, écrire les micro-opérations de ADD ; "
        "question 2, en déduire le nombre de cycles ; et bilan."
    ]
    # never the bare start of a line: each « question 2 » comes with what it asks
    lines = plan[0].split(" : ", 1)[1].rstrip(".").split(" ; ")
    assert len(lines) == len(set(lines)) == 4


def test_a_line_that_repeats_another_is_said_once():
    assert plan_texts(["Question 2", "question 2.", "Bilan"]) == [
        "On va voir deux choses : question 2 et bilan."
    ]


def test_a_long_programme_goes_over_several_beats():
    titles = [
        f"Question {i} : calculer la grandeur numéro {i} à partir des données de l'énoncé, "
        f"puis vérifier son unité et son ordre de grandeur"
        for i in range(1, 8)
    ]
    plan = plan_texts(titles)
    assert len(plan) >= 3 and all(len(t) <= SAY_FIT for t in plan)
    assert plan[0].startswith("On va voir sept choses : question 1, calculer")
    assert plan[1].startswith("Puis question ") and "; et question 7, " in plan[-1]
    said = " ".join(plan)
    for i in range(1, 8):  # every line whole, once
        assert said.count(f"calculer la grandeur numéro {i} à partir des données") == 1
    assert len(plan) == len(set(plan))


def test_a_line_too_long_for_a_beat_is_cut_at_a_word():
    plan = plan_texts(["a " * 400, "Bilan"])
    assert all(len(t) <= SAY_FIT for t in plan) and plan[-1].endswith("bilan.")


def test_the_start_holds_the_title_then_the_programme():
    texts = start_texts("Le contrôle d'architecture", SAME_START)
    assert texts[0] == "Aujourd'hui, on voit le contrôle d'architecture."
    assert texts[1:] == plan_texts(SAME_START)


# --- « Bonne question » once per intervention ---------------------------------------------


def _decided(reacted: bool) -> dict:
    import asyncio

    from app.generation.judge import decide_stream
    from app.providers.registry import get_registry
    from tests.test_s13ze import ARGS, GOOD, _Model

    async def run() -> list:
        out = []
        async for item in decide_stream(
            "c'est obligatoire l'angle à 90 degrés ?",
            spec=get_registry().get("haiku"),
            llm=_Model(GOOD),
            reacted=reacted,
            **ARGS,
        ):
            out.append(item)
        return out

    return dict(asyncio.run(run()))


def test_no_welcome_of_the_model_after_the_reaction_said_at_once():
    got = _decided(reacted=True)  # « Bonne question… » was said at once by the browser
    assert got["debut"] == "Oui, sans angle droit le théorème ne marche pas."
    assert got["decision"].accueil == ""
    assert "Bonne question" not in got["decision"].said()


def test_the_welcome_of_the_model_when_nothing_was_said_at_once():
    got = _decided(reacted=False)
    assert got["debut"] == "Bonne question ! Oui, sans angle droit le théorème ne marche pas."
    assert got["decision"].accueil == "Bonne question !"


def test_the_decision_asked_whole_drops_the_welcome_too():
    import asyncio

    from app.generation.judge import decide
    from app.providers.registry import get_registry
    from tests.test_s13ze import ARGS, GOOD, _Model

    spec = get_registry().get("haiku")
    found = asyncio.run(decide("x ?", spec=spec, llm=_Model("", GOOD), reacted=True, **ARGS))
    assert found.ok and found.accueil == "" and found.said().startswith("Oui, sans angle droit")


def test_the_route_takes_the_reaction_said_and_keeps_no_welcome():
    from app.routes.generation import HandBody, _decide_args

    assert HandBody(text="pourquoi ?").reagi is False
    body = HandBody(text="pourquoi ?", reagi=True)

    class _Session:
        header = None

        class request:  # noqa: N801
            statement, mode = "x", "exercise"

        welcomes: list[str] = []
        interventions: list[dict] = []  # I1: read by the presented state

    class _Generator:
        tone = ""

    assert _decide_args(_Session(), _Generator(), body, None, None)["reacted"] is True
