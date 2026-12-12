# info-sup : Pourquoi le tri fusion est en n log n

- **Énoncé** : pourquoi le tri fusion est en n log n ? (L2 info)
- **Domaine / niveau demandé** : Informatique, supérieur (notion)
- **Niveau trouvé par le modèle** : – · longueur moyen
- **Statut** : valide

**Objectifs** : principe diviser pour régner ; nombre de niveaux de la récursion ; coût de fusion d'un niveau ; complexité totale n log n

## Plan

1. Diviser pour régner (explain, 35 s)
2. Combien de niveaux ? (question, 40 s)
3. Le coût de chaque niveau (question, 45 s)
4. Total : n log n (question, 40 s)
5. À retenir (explain, 25 s)

## Étape 1 : Diviser pour régner

- « Le tri fusion coupe une liste en deux moitiés, trie chacune, puis fusionne les deux listes triées. C'est le principe diviser pour régner. »
  - titre d'étape : 1. Diviser pour régner
  - texte : **Idée clé :** couper en deux, trier chaque moitié, fusionner.
  - liste : Diviser la liste en deux moitiés. ; Trier chaque moitié (même méthode, récursivement). ; Fusionner deux listes triées en une seule.
  - mark sur t_idee « couper en deux »
- « La fusion est le cœur du tri : elle parcourt les deux listes une seule fois, en comparant les premiers éléments. »
  - texte : Fusionner, **une seule fois** : on compare les têtes et on prend la plus petite.
  - underline sur t_fusion « une seule fois »

Mot nouveau : **récursivité** : Une fonction qui s'appelle elle-même sur un problème plus petit.

## Étape 2 : Combien de niveaux ?

- « Reprenons la découpe. On part d'une liste de huit éléments, qu'on coupe en deux moitiés, puis chaque moitié en deux, jusqu'à obtenir des listes d'un seul élément. »
  - titre d'étape : 2. Combien de niveaux ?
  - texte : Liste de **8 éléments**, à découper jusqu'à des listes d'un seul élément.
- « Chaque découpe donne un niveau de l'arbre des appels. Il faut donc compter combien de niveaux il y a avant d'arriver aux listes d'un seul élément. »
  - texte : **Niveau** : un étage de découpes, qui coupe toutes les listes à la fois.
- « Regarde bien la liste de huit éléments au tableau, puis observe ce qui se passe à chaque coupe. Tu as tout ce qu'il faut pour répondre. »
  - mark sur t_s2_liste « 8 éléments »

**Question** (predire) : Combien de niveaux faut-il pour découper une liste de 8 éléments jusqu'à des listes d'un seul élément ?
  - 1. 3 niveaux
  - 2. 8 niveaux
  - 3. 1 niveau
- Réponse attendue : choix 1 : 3 niveaux
- Indice 1 : Chaque coupe divise la taille de chaque liste par deux.
- Solution :
  - « On pourrait penser à 8 niveaux, parce qu'il y a 8 éléments. Mais la taille est divisée par deux à chaque niveau : 8, puis 4, 2 et 1. Il y a donc 3 niveaux. »
    - formule : $$8 \to 4 \to 2 \to 1$$
    - formule : $$2^3 = 8 \;\Rightarrow\; 3 \text{ niveaux}$$
    - box sur f_s2_res

## Étape 3 : Le coût de chaque niveau

- « C'est bien ça : j'écris la réponse. »
  - formule : $$2^3 = 8 \;\Rightarrow\; 3 \text{ niveaux}$$
- « Passons maintenant au coût de chaque niveau. Au premier niveau, on fusionne deux listes de quatre éléments, qui deviennent une liste de huit. »
  - titre d'étape : 3. Le coût de chaque niveau
  - texte : **Idée clé :** le coût d'un niveau dépend du **nombre d'éléments** traités à ce niveau.
- « Au niveau suivant, chaque moitié est elle-même coupée en deux. On obtient donc plusieurs listes plus petites, et chacune est fusionnée séparément. »
  - texte : Niveau 2 : **4 listes** de 2 éléments chacune.
- « La fusion d'une liste parcourt chacun de ses éléments une seule fois. Son coût suit donc le nombre d'éléments de la liste. »
  - texte : **Coût** d'une fusion : proportionnel au nombre d'éléments fusionnés.
  - underline sur t_s3_cout « nombre d'éléments »
- « Ce qui compte pour le niveau, c'est le total des éléments, toutes listes réunies. Repère bien ce total avant de répondre. »
  - mark sur t_s3_niv2 « 4 listes »
- « À toi de jouer. »

**Question** (calcul) : Au niveau 2, combien d'éléments sont traités en tout, listes réunies ?
- Réponse attendue : 8 (± 0), calcul : `4 * 2`
- Indice 1 : Compte les éléments de chaque liste, pas le nombre de listes.
- Solution :
  - « On pourrait penser à 4, parce qu'il y a 4 listes. Mais chaque liste contient 2 éléments : 4 fois 2 fait 8 éléments à traiter à ce niveau. »
    - formule : $$4 \text{ listes} \neq 4 \text{ éléments}$$
    - formule : $$4 \times 2 = 8 \text{ éléments}$$
    - box sur f_s3_res

## Étape 4 : Total : n log n

- « C'est bien ça : j'écris le résultat. »
  - texte : **Résultat :** 8
- « Voyons maintenant le total. Chaque niveau traite au total les huit éléments de la liste, et il y a trois niveaux. »
  - titre d'étape : 4. Total : n log n
  - texte : **Total** : coût d'un niveau × nombre de niveaux.
  - figure fs4 (560×473) : vide, remplie ensuite
  - dessin group flniv_n1_b dans fs4
  - texte dans fs4 : Niveau 1 : 8 éléments
  - dessin group flniv_n2_b dans fs4
  - texte dans fs4 : Niveau 2 : 8 éléments
  - dessin group flniv_n3_b dans fs4
  - texte dans fs4 : Niveau 3 : 8 éléments
  - dessin arrow flniv_a0 dans fs4
  - dessin arrow flniv_a1 dans fs4
- « Chaque niveau coûte donc huit opérations, et trois niveaux donnent vingt-quatre opérations au total. »
  - formule : $$8 \times 3 = 24 \text{ opérations}$$
  - underline sur f_s4_calc
- « Le coût total vient donc du produit : le nombre d'éléments, fois le nombre de niveaux. »
  - texte : **Idée clé :** total = éléments × niveaux, et les niveaux suivent la taille.
  - mark sur t_s4_prod « éléments × niveaux »
- « Refaisons la découpe avec seize éléments, en gardant la même méthode pour compter les niveaux. »
  - formule : $$16 \to 8 \to 4 \to 2 \to 1$$
- « À toi de jouer. »

**Question** (predire) : Avec une liste de 16 éléments, combien de niveaux faut-il pour arriver à des listes d'un seul élément ?
  - 1. 4 niveaux
  - 2. 16 niveaux
  - 3. 8 niveaux
- Réponse attendue : choix 1 : 4 niveaux
- Indice 1 : Regarde la chaîne 8 → 4 → 2 → 1 : chaque niveau divise la taille par deux.
- Solution :
  - « On pourrait penser à 16 niveaux, parce qu'il y a 16 éléments. Mais chaque niveau divise la taille par deux : 16, 8, 4, 2, 1. Il faut donc 4 niveaux. »
    - formule : $$16 \neq 16 \text{ niveaux}$$
    - formule : $$2^4 = 16 \;\Rightarrow\; 4 \text{ niveaux}$$
    - box sur f_s4_res

## Étape 5 : À retenir

- « C'est bien ça : j'écris la réponse. »
  - formule : $$2^4 = 16 \;\Rightarrow\; 4 \text{ niveaux}$$
- « Retenons l'essentiel de cette notion. Le tri fusion travaille à chaque niveau sur tous les n éléments, et il y a environ log n niveaux. »
  - titre d'étape : 5. À retenir
  - texte : **À retenir** : le tri fusion est en **n log n**.
- « Pourquoi log n ? Parce que la taille est divisée par deux à chaque niveau, jusqu'à un seul élément. Pour huit éléments, il y a trois niveaux. »
  - formule : $$2^3 = 8 \;\Rightarrow\; \log_2 8 = 3 \text{ niveaux}$$
  - underline sur f_s5_log
- « Chaque niveau coûte environ n, puisque toutes les listes réunies contiennent n éléments à fusionner. »
  - texte : **Chaque niveau** coûte environ $n$ opérations.
- « Le total est donc le coût d'un niveau fois le nombre de niveaux, soit n fois log n. »
  - figure fs5 (560×600) : vide, remplie ensuite
  - dessin group flo5_b1_b dans fs5
  - texte dans fs5 : Coût par niveau : n
  - dessin group flo5_b2_b dans fs5
  - texte dans fs5 : Niveaux : log₂ n
  - dessin group flo5_b3_b dans fs5
  - texte dans fs5 : Total : n log n
  - dessin arrow flo5_a0 dans fs5
  - texte dans fs5 : fois
  - dessin arrow flo5_a1 dans fs5
  - texte dans fs5 : donne
  - formule : $$\text{Tri fusion} : \; n \log n$$
  - box sur fres5
- « Retiens donc ceci : on divise par deux à chaque niveau, et on fusionne tous les éléments à chaque niveau. C'est ce qui donne n log n. »
  - liste : Diviser par deux : environ log n niveaux. ; Fusionner à chaque niveau : n opérations. ; Total : n log n.
  - mark sur l_s5_ret « n log n »

Mot nouveau : **logarithme** : Nombre de fois qu'il faut diviser par deux pour arriver à 1.

## Contrôles et coût

Refus et réparations :

- départ · debut · invalide : schema: header.plan[1]{s2}.kind: Input should be 'explain' or 'question'
- s1 · debut · invalide : schema: steps[0]{s1}.beats[1].do[1].text: 'une seule fois' is not in the text (bold marks ** left out, spaces as written) ('t_fusion')
- s4 · suite · invalide : schema: steps[3].beats[0].do[3].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'
- s5 · suite · invalide : schema: steps[4].beats[3].do[1].el.id: String should match pattern '^[a-z][a-z0-9]{0,9}$'
- s5 · s5:reprise_1_partielle · invalide : out_of_figure beats[3]: 'flo5_b2_b' goes 99 px outside figure 'fs5' (local frame 0..560 x 0..300); `flo5` box (x=94, y=12, w=914, h=116) | out_of_figure beats[3]: 'flo5_b2' goes 80 px outside figure 'fs5' (local frame 0..560 x 0..300); `flo5` box (x=94, y=12, w=914, h=116) | out_of_figure beats[3]: 'flo5_b3_b' goes 448 px outside figure 'fs5' (local frame 0..560 x 0..300); `flo5` box (x=94, y=12,…

- Appels : 11, réparations : 4, escalades : 0
- Durée prévue : 3.1 min (plan), ≈ 3.9 min à la voix
- Coût : 0.0145 $
- Rythme et étiquettes : steps with fewer than 3 or more than 6 beats: ['s1']
