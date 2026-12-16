# BETA1 — Noter ses remarques pendant la leçon, sans cacher le tableau

Branche `s-beta1-remarques`. Lis `docs/ETAT.md` (en-tête). Cherche ensuite avec grep : `components/signalement/ReportPanel.tsx` et `lib/signalement/` (le « Signaler un problème » de B0e : il existe, mais il est caché dans le menu « ⋯ » et s'ouvre en grand), l'API des signalements (`routes/legal.py`), `LessonScreen.tsx`, `/admin`, et l'export O1 (`api/app/generation/scripts.py`).

## Demande de Redouane (15/12, 22 h 36)
« Pour la bêta, il faut pouvoir noter ses remarques au fur et à mesure, sans que ça cache le tableau : ça s'ouvre seulement quand on écrit, puis ça se ferme. »

## Décisions
- **La leçon continue** pendant la saisie : pas de pause, la voix et le tableau ne bougent pas.
- **Visible par tout le monde pendant la bêta.** Un réglage `BETA_REMARQUES` (`1` par défaut, `0` pour l'enlever à l'ouverture payante) est lu par l'API et transmis au site (pas besoin de rebuild).

## À faire
1. **Un petit bouton** toujours visible dans un coin de l'écran de leçon, qui ne recouvre ni le tableau ni les sous-titres ni la barre de réponse (choisis l'endroit libre et justifie). Une icône crayon avec le libellé « Remarque », discrète.
2. **Au clic** (ou au raccourci `R` quand aucun champ n'a le focus) : une petite bulle de saisie s'ouvre à côté du bouton (environ 320 px, 3 lignes, qui grandit si besoin) avec le focus dedans. Rien d'autre ne bouge à l'écran.
   - Entrée envoie (Maj+Entrée fait un retour à la ligne), Échap ferme sans envoyer, et un clic ailleurs ferme en gardant le brouillon.
   - Après l'envoi, la bulle se ferme et un court « ✓ Noté » apparaît près du bouton pendant 1,5 s.
   - Le micro et les raccourcis de la leçon ne réagissent pas pendant la saisie. L'élève peut écrire autant de remarques qu'il veut.
3. **Contexte joint automatiquement** à chaque remarque : l'identifiant de la leçon, l'étape, le temps, le moment (en secondes) dans la leçon, le tuteur, le mode, le navigateur et la taille d'écran. **Pas de capture d'écran.**
4. **API** :
   - une table `beta_remarks` (migration Alembic) ;
   - une route `POST`, avec une limite large (60 par heure et par compte) et un texte de 2000 caractères au plus ;
   - le texte de la remarque est une **donnée**, jamais une consigne pour un modèle ;
   - **pas d'e-mail par remarque**. Un seul e-mail récapitulatif par jour à `ADMIN_EMAILS`, s'il y a eu des remarques (via le module e-mail existant, gabarit simple réservé à l'admin).
5. **Lecture** :
   - une section « Remarques de la bêta » dans `/admin`, triée de la plus récente à la plus ancienne, avec la leçon, l'étape et le moment, et un lien qui rouvre la leçon (replay) si c'est possible ;
   - les remarques apparaissent aussi **dans l'export O1** (`cli exporter`), à l'endroit exact de la leçon où elles ont été écrites, marquées « 📝 Remarque de l'élève ». Comme ça, Redouane me les envoie avec le script de la leçon.
6. **Ne pas casser** « Signaler un problème », qui reste dans le menu.

## Tests
- pytest : la route (limite, taille, contexte), le récapitulatif quotidien (un seul par jour, aucun s'il n'y a rien), l'export O1 avec des remarques.
- Vitest sur la bulle : Entrée, Échap, brouillon gardé, raccourci ignoré dans un champ.
- Un e2e `beta1-remarques`, en un seul fichier : la bulle s'ouvre, la leçon continue (un temps passe pendant la saisie), l'envoi fonctionne, et la bulle ne recouvre ni le tableau ni les sous-titres en 1440×900 et en 390×844.
- tsc, build. CI verte. Fin de session selon CLAUDE.md, avec des captures dans `docs/recette/beta1/` (non commitées).
