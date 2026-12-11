// A1 (DECISIONS 11/12 03 h 05, identite-et-limites): two modes, with our names. « Je participe »
// stops at each question and waits (what « Pas à pas » did for questions, « Où en es-tu ? »
// after a wrong answer included); « J'écoute » goes on without stopping. The values stay
// `interactif` / `expose` (links, boards kept, the API's `fil_mode`); a value written with our
// names is read as the same mode. « Chaque phrase attend Suivant » is a setting only.
import type { FilMode } from "./fil";

export const MODE_NAMES: Record<FilMode, string> = { interactif: "Je participe", expose: "J'écoute" };
export const MODE_HINTS: Record<FilMode, string> = {
  interactif: "Je participe : la leçon s'arrête à chaque question et t'attend",
  expose: "J'écoute : la leçon se déroule sans s'arrêter",
};

/** Any value of the mode kept somewhere (link, browser, board kept, API) read as a mode:
 * « expose », « ecoute », « J'écoute » → `expose`; anything else → `interactif`. */
export function filModeOf(value: unknown): FilMode {
  if (typeof value !== "string") return "interactif";
  const flat = value.normalize("NFD").replace(/\p{M}/gu, "").toLowerCase().replace(/\W+/g, "");
  return flat === "expose" || flat === "ecoute" || flat === "jecoute" ? "expose" : "interactif";
}
