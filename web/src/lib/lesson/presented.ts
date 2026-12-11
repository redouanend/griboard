// I1: the state really presented when the student intervenes, as only the browser knows it:
// the last sentences said (the last one is the sentence cut), the element being written on the
// board and the question the student is expected to answer. Sent with every intervention
// (`etat`); the API adds the step begun (N of M, its title), the visible board, the recent
// exchanges and the explanations already tried. Pure, tested by Vitest.

import type { ElState } from "@/lib/board/state";

export interface Presented {
  dites: string[];
  en_cours: string; // I3: the element being written ("" when none is)
  fini: string; // I3: the last element fully written
  question: string;
  annulable?: boolean; // C2: the board's history has something to undo
  retablissable?: boolean; // C2: ... to redo
  page?: string; // R18: the answer page open on the screen (its first mini-step), if any
}

export const SAID_MAX = 4;
const TEXT_MAX = 400;

const clean = (s: string | null | undefined) => (s ?? "").replace(/\s+/g, " ").trim().slice(0, TEXT_MAX);

/** I3: the element being written (the last one partly drawn, "" when none is) apart from the
 * last one fully written; an element inside a figure counts as its figure. */
export function elementsNow(els: readonly ElState[]): { writing: string; written: string } {
  let writing = "";
  let written = "";
  for (const e of els) {
    if (e.isAsk || e.draw <= 0 || e.erase >= 1) continue;
    const within = (e.el as unknown as { in?: unknown }).in;
    const id = typeof within === "string" && within ? within : e.id;
    if (e.draw < 1) writing = id;
    else written = id;
  }
  return { writing: writing.slice(0, 60), written: written.slice(0, 60) };
}

/** The element being written, else the last one written. "" when the board is empty. */
export function elementNow(els: readonly ElState[]): string {
  const { writing, written } = elementsNow(els);
  return writing || written;
}

/** What was really presented at segment `seg`: `says` are the sentences of the lesson in the
 * order played (only those up to `seg` were said), `question` the one awaiting an answer. */
export function presentedNow(says: readonly (string | null | undefined)[], seg: number, els: readonly ElState[], question: string | null = ""): Presented {
  const said = says.slice(0, Math.max(0, seg) + 1).map(clean).filter(Boolean);
  const { writing, written } = elementsNow(els);
  return { dites: said.slice(-SAID_MAX), en_cours: writing, fini: written, question: clean(question) };
}
