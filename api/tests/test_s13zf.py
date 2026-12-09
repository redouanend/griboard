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
