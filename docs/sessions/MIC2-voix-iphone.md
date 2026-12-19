# MIC2 — Plus de voix du tuteur sur iPhone après MIC1

Lis `docs/ETAT.md` (entrée MIC1 et « Reste de MIC1 »), puis le code de MIC1 : `web/src/lib/micro/{audio,ios,trace,flux}.ts`, `web/src/lib/lesson/speech.ts`.

## Constat (Redouane, 19/12, 20 h 58, iPhone, son activé, pas en silencieux)
Après la mise en ligne de MIC1, **on n'entend plus la voix du tuteur** sur iPhone. J'ai remis en production la version d'avant MIC1 (`sha-36aa5af`). `main` contient encore MIC1 : **il ne faut rien remettre en ligne tant que MIC2 n'est pas corrigée**.

## Hypothèses à vérifier (dans cet ordre)
1. **Écoute continue sur iOS.** MIC1 reprend le contexte audio à chaque toucher, si bien que l'écoute continue (micro ouvert pendant que le tuteur parle, pour qu'on puisse le couper) tourne vraiment maintenant. Avec le micro ouvert, iOS passe la session audio en « play-and-record ». Le traitement de la voix (annulation d'écho) baisse alors fortement la lecture (ducking), ou l'envoie vers l'écouteur du haut au lieu du haut-parleur.
2. Le contexte audio partagé, jamais fermé, laisse la session audio d'iOS dans une catégorie qui coupe ou baisse les éléments `<audio>` de la voix.
3. La voix se lit par un chemin qui dépend d'un contexte suspendu ou remplacé.

## À faire
- **Sur iOS uniquement**, le micro ne doit être ouvert **que** pendant que l'élève parle :
  - il s'ouvre au toucher de 🎙️ ;
  - à la fin de l'enregistrement, `track.stop()` est appelé sur toutes les pistes ;
  - pas d'écoute continue pendant la voix du tuteur. Sur iPhone, on coupe le tuteur avec le bouton main ✋ ou 🎙️, plus à la voix.

  Si `navigator.audioSession` existe (Safari 16.4 et plus), mets `type = "playback"` quand le micro est fermé, et `"play-and-record"` pendant l'enregistrement. Le contexte audio partagé se ferme ou se suspend quand le micro se ferme.
- Ordinateur et Android : aucun changement.
- La voix du tuteur doit passer **par le haut-parleur, à plein volume**, avant et après un enregistrement.
- Tests :
  - Vitest : sur iOS, aucune piste ne reste ouverte après un enregistrement ; pas d'écoute continue ; `audioSession.type` bascule correctement.
  - e2e `mic1-iphone`, `micro`, `stt1-flux` et `lecon-nouvelle` verts.
  - Un e2e « iPhone » vérifie que la voix joue (élément audio en lecture, volume 1, non muet) après un enregistrement.
- Écris dans `docs/ETAT.md` ce que Redouane doit essayer sur son iPhone avant toute remise en ligne :
  1. la voix ;
  2. 🎙️ puis une phrase ;
  3. la voix à nouveau.

Aucun appel réel aux API payantes.
