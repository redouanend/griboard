# Griboard — stratégie marketing (M0)

_Rédigée le 07/12/2026 avec Redouane. Elle se lit avec `docs/DECISIONS.md` (prix, bêta, message) et `docs/ACTIONS_REDOUANE.md` (section « Marketing »). Tout ce qui suit est une hypothèse de travail, à revoir sur les chiffres réels de la bêta._

## 1. Le message
- **Promesse** : « Ton prof particulier, à tout moment. » On vend un résultat (comprendre, réussir le contrôle), pas l'IA. On ne nomme jamais les modèles utilisés.
- **La différence en 10 secondes** : un tuteur qui **dessine et explique au tableau, à voix haute**, qu'on peut couper pour poser une question, là où ChatGPT renvoie un bloc de texte. Chaque vidéo et chaque page montre le tableau qui s'écrit dans les premières secondes.
- **Preuve** : uniquement des choses vraies. Des leçons réelles, des avis réels de testeurs (avec leur accord), jamais de « +3 points garantis » ni de faux témoignages.

## 2. Les trois publics
| Public | Ce qu'il veut | Message | Où le trouver |
|---|---|---|---|
| **Lycéens** (bac 2027) | Comprendre vite la veille d'un contrôle, réussir le bac | « Il est 23 h, t'as un contrôle demain et t'as rien compris ? » | TikTok, Instagram Reels, YouTube Shorts, partage de leçons dans les groupes de classe |
| **Étudiants du supérieur** | Débloquer un exercice de TD, réviser un partiel | « Envoie ton TD, il te l'explique au tableau. » | Generation IA, EPF et écoles d'ingénieurs, prépas, BDE, Discord d'étudiants |
| **Parents** (ceux qui paient pour le lycée) | Une aide fiable, disponible, moins chère qu'un cours particulier | « Un professeur particulier disponible à toute heure, pour le prix d'une demi-heure de cours. » | Page parents, bouton « Envoyer à mes parents », bouche-à-oreille, Facebook plus tard |

**Ordre** : les **étudiants d'abord**, parce que c'est ton cercle proche. Ils donnent des retours rapides et deviennent les premiers abonnés (offre « Je suis étudiant »). Les **lycéens** viennent ensuite, par les vidéos, avec le bac comme moteur. Les **parents** sont touchés par les lycéens eux-mêmes, avec le bouton « Envoyer à mes parents » et la page qui leur est dédiée.

## 3. Le ton et Gribou
- **Complice et drôle**, comme un grand frère qui explique bien. Il ne fait jamais la leçon et n'est jamais infantilisant : un élève de terminale ne doit pas avoir l'impression d'utiliser une appli pour enfants.
- **Gribou** est le personnage récurrent des vidéos : il pose la question que tout le monde n'ose pas poser et réagit (« Trop fort ! »). C'est la mascotte reconnaissable de la marque.
- La page parents a un ton plus posé : sérieux, rassurant, avec des faits.

## 4. Les canaux, par ordre
1. **Le cercle proche (dès la bêta)** : Generation IA, l'EPF, d'autres écoles et BDE. Démos en salle, une leçon faite en direct sur un TD apporté par la salle. Il faut garder la frontière nette : l'association peut organiser une démo, mais le produit est une activité commerciale à part. Pas de liste de membres utilisée pour vendre sans leur accord.
2. **Vidéos courtes (dès M1)** : TikTok, Reels et Shorts, la même vidéo sur les trois. On vise 1 vidéo par jour au départ, puis 2 à 3 si l'aide est là.
3. **Le partage de leçons** : un élève envoie sa leçon à sa classe, les autres l'ouvrent sans compte. C'est le canal le moins cher, puisque la leçon est déjà générée.
4. **Les micro-influenceurs (5 000 à 100 000 abonnés)** : révisions, maths, vie au lycée. On paie à la conversion (affiliation, 20 à 30 % des premiers paiements), avec la mention « partenariat » obligatoire. On ne lance ce canal que si le budget le permet (voir 7).
5. **Les pages de référencement (SEO)**, plus tard : une page par chapitre avec une vraie leçon gratuite (« Comprendre les dérivées »), 100 très bonnes pages d'abord. C'est le canal le plus rentable à long terme, mais le plus lent.

## 5. Les vidéos
**Les formats qui reviennent**
- **« Je donne mon exercice au prof »** : photo d'un exercice type bac, puis le tableau qui s'écrit, accéléré.
- **ChatGPT contre Griboard** : le même exercice ; le texte d'un côté, le tableau de l'autre.
- **« POV : 23 h, contrôle demain »** : scène jouée, puis le produit.
- **Gribou pose LA question** : l'élève coupe le tuteur, la réponse arrive au tableau. Ça montre l'interaction, qui est notre force.
- **« Cet exercice est tombé au bac. Tu sais le faire ? »** : la question, puis la solution animée.

**Production** : les vidéos sont filmées sur le vrai produit, en capture d'écran avec la voix, puis montées en format vertical. L'export MP4 du bloc K facilitera tout ça plus tard. On peut préparer un lot de 20 à 30 vidéos avant l'ouverture. **Jamais de visage d'élève mineur** sans l'accord écrit de ses parents.

**Aide** : 1 ou 2 personnes pour tourner et publier, avec un cadre clair (bénévolat déclaré, stage ou rémunération) et sans mélanger avec le rôle associatif. Pendant le stage à Chennai, les publications doivent pouvoir tourner sans toi : un calendrier préparé à l'avance et une personne qui publie.

## 6. Le calendrier
| Période | Marketing | Produit |
|---|---|---|
| **Déc. 2026** | M0 : cette stratégie ; comptes TikTok, Instagram et YouTube réservés ; 1 à 2 personnes d'aide trouvées | S13z2, SV1, essai, réglages, S13k, R1 |
| **Janv. 2027** | M1 : 20 à 30 vidéos filmées sur la nouvelle interface ; M2 : page élève, page parents, liste d'attente | S14, puis B0 (comptes, Stripe, hébergement) |
| **Fév. – mars 2027** | M3 : ouverture de la bêta avec les premiers clients ; démos dans les écoles ; 1 vidéo par jour ; premiers micro-influenceurs si le budget le permet | B1 ; corrections d'après les retours |
| **Avr. – juin 2027** | **Période du bac** : exercices types, révisions, « Pass révision » | Mon examen (bloc I), si possible avant mai |
| **Juil. – août 2027** | Bilan : rétention, coût d'acquisition, ce qui a marché | Bibliothèque de scènes, SEO |
| **Sept. 2027** | Campagne de rentrée, offres annuelles | Matières élargies, version anglaise selon l'avancement |

## 7. Le budget : de 0 à 500 €, selon ce qui rentre
- **Au départ, 0 €** : comptes, vidéos, démos, partage de leçons, Generation IA.
- **Règle** : on ne réinvestit en marketing qu'**une partie de ce que rapportent les abonnements** (par exemple 30 % du chiffre d'affaires du mois), jusqu'à 500 € en tout tant qu'on n'a pas prouvé qu'un canal rapporte plus qu'il ne coûte.
- **Ordre de dépense** : d'abord l'affiliation (on ne paie que les ventes), puis de petits tests publicitaires (environ 100 € chacun) seulement si le coût par abonné est mesurable.

## 8. Ce qu'on mesure
| Indicateur | Seuil de travail (à revoir) |
|---|---|
| Inscrits qui terminent une 1re leçon | > 60 % |
| Retour à 7 jours | > 30 % |
| Retour à 30 jours | > 15 % |
| Passage du gratuit au payant | 4 à 8 % |
| Désabonnements par mois | < 10 % |
| Coût d'acquisition d'un abonné | < 20 € |
| **Indicateur principal** | élèves par semaine qui finissent une leçon **et** réussissent ensuite un exercice seuls |

On ne regarde ni le nombre d'inscrits ni les vues comme mesure de succès.

## 9. Les règles
- **Mineurs** : la bêta est réservée aux 15 ans et plus. Pas de publicité ciblée sur les moins de 18 ans sans vérifier les règles de chaque plateforme. Pas d'image d'élève mineur sans accord écrit des parents.
- **Partenariats** : la mention « publicité » ou « partenariat » est obligatoire, avec un contrat écrit.
- **Promesses** : rien d'invérifiable (notes, réussite garantie).
- **Concurrence** : on ne copie ni les visuels ni les textes d'ahaboard ; on se compare seulement à ChatGPT, de façon factuelle.

## 10. Les prochaines étapes
Voir `docs/ACTIONS_REDOUANE.md`, section « Marketing » : réserver les comptes, trouver l'aide, puis valider cette stratégie. Claude prépare avec toi les accroches et les textes des pages au moment de M1 et M2.
