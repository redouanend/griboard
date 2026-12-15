from app.scenario.titres import unprefixed, list_prefix
from app.scenario.ponctuation import ponctue
from app.voice.tutors import next_text
cases = ["30° et 60° : valeurs remarquables", "45° : l'angle optimal", "x - 3 = 0 : on résout", "a - b au carré",
 "V - Vitesse", "A. Calcul", "I – Bilan", "E = mc²", "2 - Calcul du temps", "10 - 3x = 1", "(a) + (b) : somme", "x . y : le produit scalaire",
 "1) À ton avis", "3. 1) Temps de chute", "Q1 : vitesse", "À ton avis", "n ! : la factorielle", "y a-t-il une limite ?", "C - le carbone 14", "t - Temps de chute"]
for c in cases:
    print(repr(c), "->", repr(unprefixed(c)), "|", next_text(c))
