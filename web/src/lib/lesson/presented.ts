// I1: the state really presented when the student intervenes, as only the browser knows it:
// the last sentences said (the last one is the sentence cut), the element being written on the
// board and the question the student is expected to answer. Sent with every intervention
// (`etat`); the API adds the step begun (N of M, its title), the visible board, the recent
// exchanges and the explanations already tried. Pure, tested by Vitest.

import type { ElState } from "@/lib/board/state";

export interface Presented {
  dites: string[];
  en_cours: string;
  question: string;
}

export const SAID_MAX = 4;
const TEXT_MAX = 400;

const clean = (s: string | null | undefined) => (s ?? "").replace(/\s+/g, " ").trim().slice(0, TEXT_MAX);

/** The element being written (the last one partly drawn), else the last one written; an
 * element inside a figure counts as its figure. "" when the board is empty. */
export function elementNow(els: readonly ElState[]): string {
  let writing = "";
  let written = "";
  for (const e of els) {
    if (e.isAsk || e.draw <= 0 || e.erase >= 1) continue;
    const within = (e.el as unknown as { in?: unknown }).in;
    const id = typeof within === "string" && within ? within : e.id;
    if (e.draw < 1) writing = id;
    else written = id;
  }
  return (writing || written).slice(0, 60);
}

/** What was really presented at segment `seg`: `says` are the sentences of the lesson in the
 * order played (only those up to `seg` were said), `question` the one awaiting an answer. */
export function presentedNow(says: readonly (string | null | undefined)[], seg: number, els: readonly ElState[], question: string | null = ""): Presented {
  const said = says.slice(0, Math.max(0, seg) + 1).map(clean).filter(Boolean);
  return { dites: said.slice(-SAID_MAX), en_cours: elementNow(els), question: clean(question) };
}
