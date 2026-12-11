// S13d: three ways to intervene, one microphone (pure helpers, tested):
// - speak (the continuous listening): the tutor stops at once (a 150 ms fade), listens, answers,
//   then resumes at the start of the sentence cut;
// - write (a character typed): the tutor ends its sentence (≤ 2 s), answers, goes on;
// - raise the hand (✋ or H): no interruption; at the end of the step, « Tu as une question ? »,
//   then the student speaks or writes (I2: what they say goes to the model), 20 s of silence: on.
// The tutor reacts like a teacher: a welcome, the answer, a short check (« C'est plus clair ? »,
// ≈ 4 s to answer: the answer goes to the model, I2), then a transition back.
// And a short notice when a setting changes during the lesson (when it takes effect).

export const CHECK_MS = 4000; // the student answers the check within this (or the lesson goes on)
export const CHECK_MAX_MS = 12_000; // still speaking or typing: at most this
export const NOTICE_MS = 3000; // a notice stays this long

/** Notice shown when a setting changes during the lesson (null: nothing to say). */
export function settingNotice(key: string, value: unknown, opts: { gribouAsks?: boolean } = {}): string | null {
  switch (key) {
    case "mode":
      return value === "expose" ? "Mode « J'écoute » : dès la prochaine question" : "Mode « Je participe » : dès la prochaine question";
    case "tutor":
      return "Nouvelle voix à la prochaine étape";
    case "voice":
      return value ? "Voix rallumée à la prochaine étape" : "Voix coupée à la prochaine étape";
    case "gribou":
      if (opts.gribouAsks === false) return value ? "Gribou posera les questions en mode « Je participe »" : null;
      return value ? "Gribou posera les questions" : "Gribou ne posera plus les questions";
    case "gribouVue":
      return value === "cache" ? "Gribou reste caché" : value === "discret" ? "Gribou discret : il vient pour ses questions" : "Gribou animé";
    case "listen":
      return value ? "Micro allumé : tu peux me couper en parlant" : "Micro coupé : 🎙️ pour le rallumer";
    case "micAuto":
      return value ? "Envoi après un court silence : dès maintenant" : "Envoi au bouton seulement : dès maintenant";
    case "subtitles":
      return value ? "Sous-titres affichés" : "Sous-titres masqués";
    case "stepMode":
      return value ? "Chaque phrase attend « Suivant » : dès le prochain temps" : "Lecture continue : dès maintenant";
    default:
      return null;
  }
}
