"""Hotfix after S13p: the opening sentences always fit in a beat (Beat.say <= 400)."""

from app.voice.tutors import start_texts


def test_long_objectives_are_dropped_to_fit():
    long = "avec un intitulé vraiment très long pour le test"
    goals = [f"la sous-notion numéro {i} {long}" for i in range(7)]
    texts = start_texts("Les réseaux de neurones convolutifs", ["a", "b"], objectifs=goals)
    assert all(len(t) <= 400 for t in texts)
    assert texts[0].startswith("Aujourd'hui, on voit les réseaux de neurones convolutifs")


def test_objectives_are_no_longer_said():  # S13r: the title alone (they go in the plan)
    texts = start_texts("Les CNN", ["a", "b"], objectifs=["la convolution", "le pooling"])
    assert texts[0] == "Aujourd'hui, on voit les CNN."


def test_long_plan_and_no_exercise_fit():
    titles = [f"une partie au titre particulièrement long numéro {i} du plan" for i in range(8)]
    texts = start_texts("x" * 500, titles, no_exercise=True, objectifs=["y" * 300])
    assert all(len(t) <= 400 for t in texts)


def test_programme_is_said_part_by_part():  # S13z: « On va voir quatre choses : … »
    titles = ["L'image, une grille de pixels", "Le filtre", "La carte obtenue", "Le pooling"]
    plan = start_texts("Les CNN", titles)[1]
    assert plan == (
        "On va voir quatre choses : l'image, une grille de pixels ; le filtre ; "
        "la carte obtenue ; et le pooling."
    )


def test_long_titles_are_said_whole_never_replaced_by_a_count():
    # the hotfix of 04/12 said « N parties, je les écris dans la marge » over 390 characters;
    # S13zf: no longer shortened to their first words either: said whole, over several beats
    titles = [
        f"La notion numéro {i} : une explication vraiment longue du titre de la partie {i}"
        for i in range(1, 6)
    ]
    plan = start_texts("Les CNN", titles)[1:]
    assert plan[0].startswith("On va voir cinq choses : la notion numéro 1, une explication")
    said = " ".join(plan)
    assert "titre de la partie 5" in said and "parties" not in said
    assert len(plan) > 1 and all(len(t) <= 390 for t in plan)


def test_many_parts_name_the_first_ones():
    plan = start_texts("x", [f"Partie {i}" for i in range(9)])[1]
    assert plan.startswith("On va voir neuf choses : partie 0, ") and plan.endswith("et la suite.")
    assert "partie 7" in plan and "partie 8" not in plan  # the 8 lines written are said
