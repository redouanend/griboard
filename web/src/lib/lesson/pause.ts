// R6 (test of 10/12, point 48): when the « Petite pause, on s'y remet ? » card may show.

export interface PauseState {
  cahier: boolean;
  started: boolean;
  paused: boolean;
  follow: boolean;
  barOpen: boolean;
  panel: boolean;
  waiting: boolean;
  stopped: boolean;
  fullNotebook: boolean;
  touring: boolean;
  /** the raised hand / question box state ("" when nothing is going on) */
  hand: string;
  /** « J'ai une question » asked (the bar about to open) */
  asking: boolean;
  /** what the student typed or is saying, not sent yet */
  pending: string;
  /** R25: an answer is being prepared or is on its way (a click of the menu on an element,
   * « Autrement », a page « Ta question » awaited): the lesson waits for it, not for him */
  busy?: boolean;
}

/** The card only for a pause of the student's own, never while a question is opened, typed
 * or said: the lesson pauses first and the question box opens a moment later (before, the
 * card showed for about a second in between). */
export function pauseCardShown(s: PauseState): boolean {
  if (!s.cahier || !s.started || !s.paused || !s.follow) return false;
  if (s.barOpen || s.panel || s.waiting || s.stopped || s.fullNotebook || s.touring || s.busy) return false;
  return s.hand === "" && !s.asking && !s.pending.trim();
}

// R33 (DECISIONS 12/12 17 h 50): the lesson never pauses by itself. It pauses only when the
// student asks it (« attends », « pause », « stop », « je note »… : the same words as the API's
// `settle.wait_asked`) or presses the button. An answer that failed, a decision not understood
// or an order not finished never leaves it paused: the tutor answers, then the lesson goes on,
// or waits for his reply to a question it asked (the answer box open, no « Petite pause »).
const WAIT = /\b(attends?|attendez|pause|stop|arrete[sz]?|arrete toi|une (seconde|minute|sec)|deux secondes|je (note|recopie|copie|reflechis)|laisse[sz]? moi|pas si vite|minute)\b/;
const flat = (text: string) =>
  text.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]+/g, " ").trim();

/** R33: the student's words ask the lesson to wait. */
export function pauseAsked(text: string): boolean {
  return WAIT.test(flat(text));
}

/** R33: the answer keeps the lesson paused (`hold`) only when the student asked to wait, or when
 * it asks him something (`asks`: it waits for his reply, the box open), or when the page is
 * left (`leaves`: another board opens). Anything else resumes. */
export function holdOnlyAsked<T extends { hold?: boolean; asks?: boolean; leaves?: boolean }>(r: T, text: string): T {
  if (!r.hold || r.asks || r.leaves || pauseAsked(text)) return r;
  return { ...r, hold: false };
}
