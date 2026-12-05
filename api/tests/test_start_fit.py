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
