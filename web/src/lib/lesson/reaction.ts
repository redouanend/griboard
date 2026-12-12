// R31 (feedback of 12/12, 2 h 14): a choice clicked is judged on the spot, without any sentence
// of the model: before the programme is ticked and the lesson goes on, the tutor (or Gribou, when
// it asked) says a short cached phrase by verdict, at once. Taken from the cache only (never
// made now: no wait); not cached, or the voice off, its text is shown all the same.
import type { Reaction } from "./answer-flow";
import type { Situation } from "./tutors";

/** The tutor's situations of a reaction to a clicked choice (tuteurs.toml, 3 variants at least). */
export type ReactSituation = "bonne" | "presque" | "erreur";

/** Said when the API does not answer in time (never a blank before the lesson goes on). */
export const TUTOR_FALLBACK: Record<ReactSituation, string> = {
  bonne: "Exactement !",
  presque: "Presque !",
  erreur: "Pas tout à fait…",
};
export const GRIBOU_FALLBACK: Record<Reaction, string> = {
  juste: "Bien joué !",
  presque: "Presque !",
  faux: "Pas encore !",
  hors_sujet: "Revenons à la question !",
  sais_pas: "Pas de souci.", // R33: « je sais pas » is never an error
};

/** The longest wait for the cached phrase (the API reads a file: a few ms). */
export const REACT_WAIT_MS = 1200;

/** The tutor's situation for a choice clicked. */
export function reactionOf(correct: boolean): ReactSituation {
  return correct ? "bonne" : "erreur";
}

export function isReaction(s: Situation): s is ReactSituation {
  return s === "bonne" || s === "presque" || s === "erreur";
}

/** The address of a phrase, from the cache only (`?cache=seul`: its text when not cached). */
export function cachedOnly(url: string): string {
  return `${url}${url.includes("?") ? "&" : "?"}cache=seul`;
}

/** How long a reaction without sound stays alone on screen (read, then the lesson goes on). */
export function readingMs(text: string): number {
  return Math.min(2500, 700 + text.length * 40);
}
