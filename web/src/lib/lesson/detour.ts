// S13ze: the sentence cut by the student always comes after the answer. An answer on the board
// (an annex page) plays right after the segment that was cut; the lesson then goes back to the
// start of the sentence cut, says it to the end of its segment, and jumps over the annex page
// to what follows. Pure, tested by Vitest.

import { isMini } from "./sync";

export interface TimedSegment {
  step: string; // id of the step
  start: number; // NaN: not played (a solution not shown)
  dur: number;
}

export interface Detour {
  seg: number; // the segment that was cut
  at: number; // lesson time of the start of the sentence cut
  mini: string; // the step played on the annex page
  first: number; // its first segment
  phase: "annex" | "back";
}

/** The annex page comes right after the segment cut (the step was cut after its beat, or the
 * segment was its last one): the detour to take; null when the answer plays later (the lesson
 * then goes on from the sentence cut, as before). */
export function detourFrom(segments: TimedSegment[], seg: number, at: number): Detour | null {
  const cut = segments[seg];
  if (!cut) return null;
  const first = segments.findIndex((s, j) => j > seg && !Number.isNaN(s.start));
  if (first < 0 || !isMini(segments[first].step) || segments[first].step === cut.step) return null;
  return { seg, at, mini: segments[first].step, first, phase: "annex" };
}

/** After the sentence cut was said again: the first segment after the annex page (`to`), or
 * the end of the last segment of the page (`end`) while what follows is not written yet. */
export function afterDetour(segments: TimedSegment[], d: Detour): { to: number } | { end: number } {
  let last = d.first;
  for (let j = d.first; j < segments.length; j++) {
    if (Number.isNaN(segments[j].start)) continue;
    if (segments[j].step !== d.mini) return { to: j };
    last = j;
  }
  return { end: last };
}
