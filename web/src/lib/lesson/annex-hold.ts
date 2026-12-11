// R11 (essai du 10/12 18 h 28, point 72): the page « Ta question » opens at once and the board
// waits behind it. While the page is written, the lesson is paused; once its mini-step is
// prepared, the lesson jumps to it when nothing of the lesson is left to play before it (the
// API cuts the step being played there, its question included). Pure, tested by Vitest.

import type { TimedSegment } from "./detour";
import { isMini } from "./sync";

/** The newest mini-step prepared (`q<n>`, highest n): the index of its first segment. */
export function newestMini(segments: readonly TimedSegment[]): number {
  let best = -1;
  let rank = -1;
  segments.forEach((s, j) => {
    const m = /^q(\d+)$/.exec(s.step);
    if (!m || Number.isNaN(s.start) || Number(m[1]) <= rank) return;
    rank = Number(m[1]);
    best = j;
  });
  return best;
}

/** The segment to jump to for the page being written, seen from the segment `at`: "wait" while
 * it is not prepared (no mini-step at or after `at`), "later" when some of the lesson is still
 * to play before it (it then comes in its turn, as before). */
export function annexJump(segments: readonly TimedSegment[], at: number): number | "wait" | "later" {
  const first = newestMini(segments);
  if (first < 0 || first < at) return "wait";
  for (let j = at + 1; j < first; j++) {
    const s = segments[j];
    if (!Number.isNaN(s.start) && !isMini(s.step)) return "later";
  }
  return first;
}

/** R18: the number of a mini-step (`q3` → 3), 0 for any other step. */
export function miniRank(step: string): number {
  const m = /^q(\d+)$/.exec(step);
  return m ? Number(m[1]) : 0;
}
