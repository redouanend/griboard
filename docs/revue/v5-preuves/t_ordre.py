from types import SimpleNamespace as NS
from app.generation import ordre
def plan(*items):
    return [NS(id=f"e{i+1}", title=t, kind=k, genre=g) for i,(t,k,g) in enumerate(items)]
plans = {
 "chute (cas du prompt)": plan(("Situation","explain",None),("À ton avis, plus long ?","question","predire"),("Temps de chute","question",None),("Méthode : quelle équation ?","question","methode"),("Calcul du temps","question","calcul")),
 "légitime: question de calcul puis vérif": plan(("La situation","explain",None),("Quelle loi utiliser ?","question","methode"),("Vitesse à l'arrivée","question","calcul"),("Calcul de l'énergie cinétique","question","calcul"),("À retenir","explain",None)),
 "2 sous-questions": plan(("L'énoncé","explain",None),("Méthode pour la vitesse","question","methode"),("Calcul de la vitesse","question","calcul"),("Vitesse : vérification du calcul","question",None),("Méthode pour l'énergie","question","methode"),("Énergie cinétique","question","calcul")),
 "sous-q 2 reprend q1": plan(("Énoncé","explain",None),("Dérivée de f : combien ?","question",None),("Méthode : signe de la dérivée","question","methode"),("Tableau de variations","explain",None)),
 "aire": plan(("Le triangle","explain",None),("Aire du triangle : la formule","question",None),("Calcul de l'aire","question","calcul"),("Aire du triangle","explain",None)),
}
for name, p in plans.items():
    print(name, [ordre.role(x) for x in p], ordre.disorders(p))
    print("   ", ordre.order_error(NS(plan=p), "exercise")[:200])
