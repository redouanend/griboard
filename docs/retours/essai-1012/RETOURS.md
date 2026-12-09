# Essai de Redouane, nuit du 09 au 10/12 (après B0e)

À corriger dans la session de corrections après la revue Fable de B0.

1. **Fenêtre du compte** : retirer le champ « Ton âge » ; garder seulement la case « J'ai 15 ans ou plus et j'accepte les CGU et la politique de confidentialité » (l'API garde la date et la version du consentement).
2. **Prénom à la première connexion** : demander le prénom à la création du compte (prérempli avec le prénom donné par Google, modifiable), enregistré sur le compte et utilisé par le tuteur (aujourd'hui, réglage « Ton prénom » seulement dans la leçon).
3. **Échelle de confiance prise pour une question** : après « Je crois avoir compris » (choix proposé par SN4), une épingle « Ta question : Je crois avoir compris » apparaît dans la marge. Un choix de l'échelle de confiance n'est pas une question : pas d'épingle « Ta question ».
4. **Pilule du temps après « Se déconnecter »** : elle garde « 20 min cette semaine » du compte au lieu de « 30 min offertes, en créant ton compte » ; relire le solde à la déconnexion.
5. **Erreur « Unexpected token 'I', "Internal S"... is not valid JSON »** vue pendant la leçon : aucune erreur 500 dans le journal de l'API (une réponse de Next.js « Internal Server Error », peut-être pendant un redémarrage de l'API, ou l'appel `incident`). Lire en JSON seulement si la réponse est du JSON, sinon message clair ; retrouver l'appel en cause.
6. **Le menu « ⋯ » passe derrière les épingles de la marge** (post-it « Ta question », mots nouveaux), y compris pendant la visite guidée : le menu ouvert doit être au-dessus de tout le tableau et de la marge.
7. **Une réponse de l'élève épinglée comme question** : « Ta question : 5 » (réponse à la question de l'étape). Même cause que le point 3 : seules les vraies questions de l'élève vont dans l'épingle « Ta question ».
8. **Visite guidée, étape `modes`** : le cadre pointillé visait plus haut que les trois bulles « Une notion / Un exercice / Un examen » (il entourait le trait sous le titre). Viser l'élément `data-visite="modes"` lui-même, mesuré après la fin de l'animation du titre (le titre s'écrit au feutre et déplace la mise en page).
9. **Rouvrir un tableau depuis « Mes tableaux »** (étagère et page) : aujourd'hui un tableau **fini** recommence au début. Proposer un choix à l'ouverture : « Reprendre » (là où l'élève s'était arrêté ; pour un tableau fini, le tableau complet avec la carte de fin) ou « Revoir depuis le début ». Pour un tableau non fini, « Reprendre » est le choix par défaut.
10. **Étagère** : la carte « Descente de gradient » a une ligne vide au-dessus du titre (titre sur une seule ligne collé en bas) ; aligner les titres d'une ligne comme les autres.

## Hors B0g (session à part, après B0f et B0g)

11. **Départ trop lent avec un document** (TD en PDF) : le délai entre le dépôt et le début du tableau est trop long. Mesurer chaque étape (lecture du PDF, choix de l'exercice, plan, première étape, première voix) avec le journal de l'API, puis réduire.
12. **Mauvais exercice** : le TD commençait à l'exercice 6 ; Redouane a choisi l'exercice 6 et le tuteur a répondu « Parfait, je commence l'exercice 1 ». Le numéro choisi doit être celui du document (pas un rang 1, 2, 3…), et ce qui est dit doit être l'exercice réellement traité.
13. **Épingle « Ton énoncé » d'un document** : elle montre la page de garde du PDF au lieu de la page de l'exercice traité. Montrer la page (ou le morceau de page) de l'exercice choisi ; un clic sur l'épingle l'ouvre en grand (avec les autres pages de l'exercice si besoin).
