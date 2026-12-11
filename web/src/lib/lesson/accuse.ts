// F1: the immediate acknowledgement of an intervention. A short phrase of the tutor, cached in
// its voice, chosen by the kind of what the student said: a question (« Bonne question. »), a
// request (« D'accord. »), « je comprends pas » (« Pas de souci, je reprends autrement. »).
// It is said only when the answer is late (nothing heard ACK_AFTER_MS after the end of the
// speech), never for two interventions in a row, never for a direct order (R19 confirms those
// already) nor for anything else (« ok », « merci », an answer to a question). Pure, tested.

import type { Situation } from "./tutors";

export type AckKind = "question" | "demande" | "incompris";

/** Said only when nothing of the answer was heard this long after the end of the speech. */
export const ACK_AFTER_MS = 1200;

const SITUATION: Record<AckKind, Situation> = {
  question: "accuse_question",
  demande: "accuse_demande",
  incompris: "accuse_incompris",
};

export const ACK_SITUATIONS: readonly Situation[] = Object.values(SITUATION);

export function ackSituation(kind: AckKind): Situation {
  return SITUATION[kind];
}

const flat = (text: string): string =>
  text
    .toLowerCase()
    .normalize("NFD")
    .replace(/[̀-ͯ]/g, "")
    .replace(/[’`]/g, "'")
    .replace(/\s+/g, " ")
    .trim();

const NOT_UNDERSTOOD = /\b(j'?ai (pas|rien) compris|je (n'?)?(ai )?(pas|rien) compris|je (ne )?comprends? (pas|rien)|j'?comprends? (pas|rien)|pas compris|je (ne )?vois pas|je suis perdue?|c'?est (pas|plus) clair|je (ne )?capte pas)\b/;
const QUESTION_START = /^(pourquoi|comment|c'?est quoi|qu'?est[- ]ce|quel(le)?s?|quand|ou\b|combien|est[- ]ce que|ca veut dire|ca sert a quoi|a quoi|qui\b|lequel|laquelle|on (doit|peut|fait)|il faut|c'?est (normal|pareil|vrai)|et si\b|mais pourquoi|et pourquoi|et comment)/;
const REQUEST = /^(explique|re-?explique|montre|refais|redis|donne|fais|ecris|dessine|reprends|recommence|detaille|developpe|simplifie|tu (peux|pourrais)|peux-tu|pourrais-tu|je (veux|voudrais|prefere)|j'?aimerais|on (peut|pourrait)|un exemple|un autre exemple|plus simple|encore|va plus loin|ajoute|compare|calcule|resous|corrige|verifie)/;
// small talk and answers: never acknowledged (the tutor answers them at once, or the judge does)
const NOTHING = /^(ok|okay|d'?accord|merci|oui|non|ouais|attends|stop|pause|vas-y|continue|c'?est bon|super|cool|genial|ah|hmm|euh)\b[ .!]*$/;

/** The kind of an intervention, or null: nothing is acknowledged. */
export function ackKind(text: string): AckKind | null {
  const t = flat(text);
  if (!t || NOTHING.test(t)) return null;
  if (NOT_UNDERSTOOD.test(t)) return "incompris";
  if (t.endsWith("?") || QUESTION_START.test(t)) return "question";
  if (REQUEST.test(t)) return "demande";
  return null;
}

/** Never said for two interventions in a row: `may` (this one may be acknowledged), then `done`
 * once it is over (said or not). */
export class AckGate {
  private lastSaid = false;

  may(kind: AckKind | null): boolean {
    return kind !== null && !this.lastSaid;
  }

  done(said: boolean): void {
    this.lastSaid = said;
  }
}

/** How long to wait before saying it: ACK_AFTER_MS from the end of the speech (`elapsed` ms
 * already gone; null: a typed intervention, from now). */
export function ackDelay(elapsed: number | null): number {
  return Math.max(0, ACK_AFTER_MS - (elapsed ?? 0));
}
