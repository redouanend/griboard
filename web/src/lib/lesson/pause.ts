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
