# Lancer une session Claude Code

Une session = un prompt (`docs/sessions/SNN.md`) = une branche `sNN-<nom>` = moins de 150k tokens.

## Avant la session

1. Regarder `docs/ACTIONS_REDOUANE.md` : tout ce qui est marqué « avant SNN » doit être coché.
2. Mettre `main` à jour (PowerShell, à la racine du dépôt) :

   ```powershell
   git switch main
   git pull
   ```

3. Lancer Claude Code à la racine du dépôt (`claude` dans le terminal, ou l'extension VS Code). Il lit `CLAUDE.md` tout seul.

## Pendant la session

Coller ce message, en changeant le numéro :

```
Exécute la session décrite dans docs/sessions/S01.md, en suivant CLAUDE.md.
```

Claude Code crée la branche, code, teste, pousse et vérifie la CI. S'il s'arrête sur une action manuelle non cochée, la faire puis lui dire de continuer.

## Après la session

1. Copier le **résumé final** de Claude Code dans le chat du projet Claude « Board AI ».
2. Claude vérifie la branche sur GitHub et dit s'il faut corriger quelque chose.
3. Relire puis fusionner la branche dans `main` (sur GitHub : « Compare & pull request » puis « Merge », ou en local `git merge`).
4. Claude met à jour le plan et écrit le prompt suivant (avant un nouveau bloc, il te pose d'abord ses questions dans le chat ; le prompt contient déjà tes réponses).

## En cas de problème

- Session trop longue : Claude Code s'arrête, note le reste dans `docs/ETAT.md` ; on relance avec « Continue la session SNN à partir de docs/ETAT.md ».
- CI rouge que Claude Code ne corrige pas : coller le lien de la passe dans le chat.
