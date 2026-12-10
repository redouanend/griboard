// G2 (DECISIONS 10/12 18 h 10): Gribou's three sizes in the lesson, by what it does:
//  - gros: a peek (only the top of its head and its eyes past the bottom edge of the screen);
//  - moyen: a short wait (the next step, the answer to the student's question): it scratches
//    its head, thinking;
//  - petit: the rest of the time (in its corner, walking, tracing).
// Its visit to an « À toi » box keeps its own size (S13h). The change of size is a CSS
// transition of its scale (short, cut with reduced motion); it never covers what is read.
import type { Act } from "./gribou-anim";

export type GribouSize = "gros" | "moyen" | "petit";

/** Scales of the 64 px box of Gribou (40 px on a phone). */
export const SIZE_SCALE: Record<GribouSize, number> = { petit: 0.72, moyen: 1.35, gros: 2.6 };

/** Its size for an act of its own (none: at rest, small). */
export function sizeOfAct(act: Act | null | undefined): GribouSize {
  if (act === "peek") return "gros";
  if (act === "wait") return "moyen";
  return "petit";
}

export function scaleOfAct(act: Act): number {
  return SIZE_SCALE[sizeOfAct(act)];
}

/** Its size now: by its act; at an « À toi » box, its visit's own size (undefined). */
export function gribouSize(s: { act: Act | null | undefined; away: boolean }): GribouSize | undefined {
  if (s.away) return undefined;
  return sizeOfAct(s.act);
}

/** A short wait Gribou thinks through: the next step is being prepared, or the tutor's model
 * decides how to answer the student (« Je t'écoute… » shown). */
export function thinksNow(s: { preparing: boolean; listening: boolean }): boolean {
  return s.preparing || s.listening;
}
