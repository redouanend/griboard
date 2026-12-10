// R8 (test of 10/12, point 55): the browser's delay before « Gribou n'a pas pu finir ce
// tableau » at the start of a lesson « au fil ». It counts from the real start of the
// generation (after the reading of a document and the card of choice), and starts again at
// each event of the server: the server sends `attente` while it still works (every 15 s), so the
// card never shows while the start is being written.

/** S08l: how long a lesson « au fil » may wait at the missing part before the stop card. */
export const LIVE_STALL_MS = 45_000;

export interface StartWatch {
  /** the generation has started (no document: at the session; a document: once read) */
  generating: boolean;
  /** the start stream is over (`end`): the delay counts as for any later step */
  ended: boolean;
  /** events received: each one starts the delay again */
  beat: number;
}

export const START_WATCH: StartWatch = { generating: false, ended: false, beat: 0 };

/** The watch after an event of the start stream. `document`: a document is read first. */
export function watchStart(w: StartWatch, type: string, document: boolean): StartWatch {
  const beat = w.beat + 1;
  if (type === "end") return { generating: w.generating, ended: true, beat };
  if (type === "session") return { ...w, generating: w.generating || !document, beat };
  if (type === "lecture") return { ...w, generating: true, beat };
  // the student chooses (an exercise, a missing figure): nothing is being written
  if (type === "choix" || type === "figure") return { ...w, generating: false, beat };
  return { ...w, beat };
}

/** No delay while nothing is being written yet (the reading, the card of choice). */
export function stallHeld(w: StartWatch): boolean {
  return !w.ended && !w.generating;
}
