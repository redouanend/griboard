# physique-lycee : La deuxième loi de Newton

- **Énoncé** : La deuxième loi de Newton, terminale spé physique
- **Domaine / niveau demandé** : Physique, lycée (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : Relier force, masse et accélération ; Écrire la relation ΣF = m·a ; Savoir dans quel référentiel elle vaut ; Éviter la confusion force et vitesse

## Plan

1. Pourquoi un objet change de vitesse (explain, 40 s)
2. Un exemple : pousser un chariot (explain, 50 s)
3. La relation ΣF = m·a (question, 50 s)
4. Le référentiel et le vecteur (question, 40 s)
5. Une erreur classique (question, 35 s)
6. À retenir (explain, 30 s)

## Étape 1 : Pourquoi un objet change de vitesse

- « Un objet immobile reste immobile tant qu'aucune force ne le pousse. Dès qu'on pousse, sa vitesse change. La deuxième loi de Newton dit exactement comment. »
  - titre d'étape : 1. Pourquoi un objet change de vitesse
  - texte : Une force **modifie** la vitesse d'un objet.
- « Voici un chariot posé sur une table. Je le pousse vers la droite avec une force. »
  - figure fig_chariot (560×300) : vide, remplie ensuite
  - dessin rect chariot dans fig_chariot
  - dessin arrow f_push dans fig_chariot

## Étape 2 : Un exemple : pousser un chariot

- « Reprenons le chariot. Sa masse vaut deux kilogrammes, et je le tire avec une force de quatre newtons, vers la droite. »
  - titre d'étape : 2. Un exemple : pousser un chariot
  - texte : Données : $m = 2$ kg, $F = 4$ N.
  - texte dans fig_chariot : m = 2 kg
  - texte dans fig_chariot : F = 4 N
- « Plus un objet est lourd, plus il résiste à être mis en mouvement. C'est la masse qui mesure cette résistance. »
  - dessin arrow acc_arrow dans fig_chariot
  - texte dans fig_chariot : accélération a
- « La force pousse le chariot vers la droite, et la flèche violette montre que son accélération va dans ce même sens. »
  - point acc_arrow
- « Donc à chaque instant, la vitesse augmente dans le sens de la force. Si la force s'arrête, la vitesse cesse d'augmenter. »
  - underline sur t_intro « modifie »

Mot nouveau : **accélération** : Variation de la vitesse à chaque seconde : elle dit si la vitesse augmente ou diminue.

## Étape 3 : La relation ΣF = m·a

- « Voici la deuxième loi de Newton : la somme des forces appliquées à l'objet est égale à sa masse multipliée par son accélération. »
  - titre d'étape : 3. La relation ΣF = m·a
  - formule : $$\sum \vec{F} = m\,\vec{a}$$
  - underline sur f_newton
- « On néglige ici les frottements : la seule force horizontale est la traction que je exerce sur le chariot. »
  - texte : Hypothèse : frottements négligés, seule la traction agit horizontalement.
  - texte dans fig_chariot : ΣF = m·a
- « La relation relie trois grandeurs : la force, la masse et l'accélération. Si on connaît deux d'entre elles, on trouve la troisième. »
  - mark sur f_newton

**Question** (calcul) : Quelle est l'accélération du chariot, en m/s² ?
- Réponse attendue : 2 m/s² (± 0), calcul : `4 / 2`
- Indice 1 : Reprends les données de l'exemple : la force vaut 4 N, la masse 2 kg.
- Solution :
  - « On pourrait penser garder la force telle quelle, soit 4 m/s². Mais une force s'exprime en newtons : ce résultat a une unité fausse. »
    - texte : Erreur possible : a = 4 m/s²
    - strike : t_err
  - « On isole l'accélération en divisant la force par la masse. Quatre divisé par deux donne deux mètres par seconde carrée. »
    - formule : $$a = \frac{F}{m} = \frac{4}{2} = 2\ \text{m/s}^2$$
    - box sur f_a

## Étape 4 : Le référentiel et le vecteur

- « Du premier coup ! J'écris le résultat. »
  - formule : $$a = \frac{F}{m} = \frac{4}{2} = 2\ \text{m/s}^2$$
- « Une relation physique dépend du point de vue choisi. Il faut d'abord fixer le référentiel, c'est-à-dire l'objet par rapport auquel on observe le mouvement. »
  - titre d'étape : 4. Le référentiel et le vecteur
  - texte : La relation $\sum \vec{F} = m\,\vec{a}$ vaut dans un **référentiel galiléen**, par exemple la table.
  - underline sur t_ref « référentiel galiléen »
- « Ici, la table est fixe, donc on travaille dans son référentiel. Les vecteurs force et accélération ont la même direction et le même sens. »
  - dessin arrow v_vit dans fig_chariot
  - texte dans fig_chariot : vitesse v
- « Le vecteur accélération dit dans quel sens la vitesse change, pas quel sens elle a. Un objet peut aller vite sans accélérer du tout. »
  - texte : Erreur : vitesse élevée, donc accélération élevée.
  - strike : t_err_2
- « Un chariot qui roule à vitesse constante, sans aucune force qui le pousse ou le retient, garde la même vitesse. »
  - texte : Vitesse constante : la vitesse ne change pas.

Mot nouveau : **référentiel** : Objet de référence par rapport auquel on décrit un mouvement.

**Question** (qcm) : Quelle est son accélération ?
  - 1. nulle
  - 2. 2 m/s²
  - 3. dans le sens de la vitesse
- Réponse attendue : choix 1 : nulle
- Indice 1 : Si la vitesse ne change pas, que vaut la variation de la vitesse à chaque seconde ?
- Solution :
  - « On pourrait penser qu'il faut toujours une force pour avancer. Mais une vitesse constante ne demande aucune force : l'accélération est nulle. »
    - texte : Erreur possible : il faut une force pour avancer.
    - strike : t_err2
  - « La somme des forces vaut zéro, donc m fois a vaut zéro, et a vaut zéro. »
    - formule : $$\sum \vec{F} = \vec{0} \;\Rightarrow\; \vec{a} = \vec{0}$$
    - box sur f_nul

## Étape 5 : Une erreur classique

- « Du premier coup ! J'écris la réponse. »
  - texte : **Réponse :** nulle
- « Attention, c'est l'erreur la plus fréquente de cette notion. On oublie souvent qu'un objet peut subir plusieurs forces à la fois. »
  - titre d'étape : 5. Une erreur classique
  - texte : Une erreur classique : ne regarder qu'**une seule** force.
  - underline sur t_multi « une seule »
- « Sur le chariot, la traction vers la droite est une force. Le sol exerce aussi un frottement, qui s'oppose au mouvement. »
  - texte dans fig_chariot : frottement
- « Le chariot reçoit donc deux forces de sens opposés. Pour appliquer la relation, il faut tenir compte de toutes les forces qui agissent sur lui. »
  - texte : Forces sur le chariot : traction (droite) et frottement (gauche).
  - mark sur t_prem2 « traction (droite) et frottement (gauche) »

**Question** (methode) : Pour calculer l'accélération, par quoi commence-t-on ?
  - 1. la somme de toutes les forces
  - 2. la traction seule
  - 3. la vitesse du chariot
- Réponse attendue : choix 1 : la somme de toutes les forces
- Indice 1 : La relation parle de la somme des forces, pas d'une force isolée.
- Solution :
  - « On pourrait penser à la traction seule, 4 N. Mais le frottement agit aussi : ignorer une force fausse le résultat. »
    - texte : Erreur possible : prendre la traction seule, 4 N.
    - strike : t_err3
  - « La relation utilise la somme vectorielle de toutes les forces : on additionne les forces, puis on divise par la masse. »
    - formule : $$\sum \vec{F} = \vec{F}_{\text{traction}} + \vec{F}_{\text{frottement}}$$
    - box sur f_somme

## Étape 6 : À retenir

- « Du premier coup, c'est ça. »
- « Pour finir, retenons la méthode. Elle sert à chaque fois qu'on applique la deuxième loi de Newton. »
  - titre d'étape : 6. À retenir
  - liste : Fixer le système et le référentiel. ; Faire le bilan de toutes les forces. ; Additionner ces forces vectoriellement. ; Écrire ΣF = m·a, puis isoler a. ; Vérifier l'unité et le sens de a.
- « Chaque étape répond à une question précise. Sans bilan complet, la somme est fausse dès le départ. »
  - underline sur l_methode « toutes les forces »
- « Et vérifie toujours le sens : l'accélération pointe du côté où la somme des forces pousse. »
  - mark sur l_methode « le sens de a »

## Contrôles et coût

Refus et réparations :

- s4 · suite · illisible : schema: unreadable: invalid JSON: Expecting ',' delimiter at char 2499 ; around char 2499: «…\\vec{0} \\;\\Rightarrow\\; \\vec{a} = \\vec{0}"}},{"do":"box","id":"f_nul"}]}]}⟦ici⟧],"genre":"choice","erreurs":[{"reponse":"2 m/s²","cause":"on reprend la valeur …»
- s4 · s4:reprise_1 · invalide : schema: steps[3]{s4}.beats[2].do[0].ids[0]: element 't_err' only exists in the solution of step 's3'

Retiré par le code :

- s5 : 'f_frot' left out

- Appels : 8, réparations : 2, escalades : 0
- Durée prévue : 4.1 min (plan), ≈ 4.2 min à la voix
- Coût : 0.0163 $
- Rythme et étiquettes : plan of 4.1 min (target 3 to 4 min)
- Usage du tableau (signalé) : geste: 7 of 11 gestures aim at what the same beat just wrote
