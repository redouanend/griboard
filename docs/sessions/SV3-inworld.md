# SV3 — Voix Inworld pour les 4 tuteurs : écoute courte, puis bascule configurable

Branche `s-sv3-inworld`. Lis `docs/ETAT.md` (en-tête, entrée SV2) et `docs/DECISIONS.md` (dernières lignes du 14/12, `grep -n "14/12"`).

## Contexte (14/12 18 h 40)
- Écoute « lecon-2 » : **Inworld TTS-1.5 Mini Étienne 5/5** (0,0153 $/min de parole, premier son 0,83 s), Voxtral Marie 4,5, Inworld 1.5 Max Étienne 4. Speechify Romain avait eu 5/5 le 02/12 (série `lecon-reservoir`).
- **Choix de Redouane : passer à Inworld**, en écoutant d'abord.
- **La 1.5 est « dépréciée »** chez Inworld, sans date d'arrêt. Son successeur, **TTS-2 Flash**, coûte 15 $ le million de caractères, comme la 1.5 Mini. Le 02/12, il avait été noté avec Alain et Hélène (2 et 3/5), jamais avec Étienne.
- Les 4 tuteurs (`api/config/tuteurs.toml`) sont Léa (`speechify-lea`), Hugo (`speechify-baptiste`), Inès (`speechify-isabelle`) et Samuel (`speechify-romain`) : **deux femmes et deux hommes**.
- **Speechify n'a plus de crédit** (402), et Redouane ne le recharge pas. En attendant la bascule, les leçons utilisent la voix de secours Pocket.

## À faire
1. **Voix françaises Inworld.** Liste-les avec l'API (`cli voix lister` si le fournisseur Inworld le permet, sinon la doc). Retiens-en **3 à 4 de chaque genre**, en écartant Alain et Hélène, déjà notés bas. Pour chacune, prépare un échantillon **1.5 Mini** et un échantillon **TTS-2 Flash** (`inworld-tts-2-flash`), en vérifiant les noms de modèles.
2. **Série d'écoute « tuteurs-inworld ».** Elle reprend les mêmes règles que « lecon-2 » : naturel, clarté, maths bien lues, à l'aveugle, avec le coût et le délai affichés après « Révéler ». Le texte est un extrait court de la leçon `reservoir`, environ 6 phrases avec des formules et des nombres. La commande `cli voix ecoute --serie tuteurs-inworld` (ou équivalent) doit rester **sous 0,40 $**.
3. **Bascule par configuration, sans la faire.** Ajoute dans `tuteurs.toml` une voix Inworld par tuteur, commentée ou derrière un réglage. Le but : qu'après l'écoute, changer de voix ne demande que de **changer 4 lignes** (ou une variable `.env`).
   - La voix de secours devient : Inworld en premier, puis Pocket. Speechify est retiré de la chaîne tant qu'il n'a pas de crédit, ce qui doit aussi être un réglage.
   - Vérifie que les mots horodatés (word timestamps) d'Inworld servent aux sous-titres, que le cache des relances et du Bonjour fonctionne avec une voix Inworld, et que le coût est compté au bon prix dans `/admin` et `/cout`.
   - Les relances et le Bonjour déjà en cache sont en Speechify. Prévois une commande pour les régénérer (`cli voix relances`) avec les nouvelles voix, et donne son coût estimé.
4. **Documentation.** Dans `ACTIONS_REDOUANE.md`, indique la commande de l'écoute, puis les 4 lignes ou la variable à changer après son choix, puis la commande des relances.

## Tests
Tout est simulé, sans appel réel :
- sélection des voix Inworld 1.5 Mini et TTS-2 Flash ;
- série listée sur `/dev/voix` ;
- chaîne de secours Inworld → Pocket ;
- coût au bon prix.

Puis `pytest -q -x -n 2` (avec `timeout 1500`), `ruff`, `tsc`, et l'e2e `voix`. La CI doit être verte. Fin de session selon CLAUDE.md.
