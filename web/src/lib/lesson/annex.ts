// S13m: the annex boards. A mini-step of an intervention (« Ta question », « Autrement », an
// action on a block) is laid out by the API on a page of its own: it opens over the notebook,
// the tutor explains on it, it closes and the camera is back where it was. The pages already
// played are kept in « Tes questions » (a small stack in a corner) to be seen again.
import type { Annex, Box, Cahier } from "@/lib/board/prepared";
import type { Segment } from "@/lib/board/timing";

/** The short animation of the board when the camera goes on or off an annex page. S13zg:
 * `pending`: the window was already open on its paper (title, thinking dots) while the page was
 * written: the page takes it over ("over": no second opening, the title is not written again). */
export function annexAnim(was: boolean, now: boolean, pending = false): "none" | "open" | "close" | "over" {
  if (was === now) return "none";
  if (!now) return "close";
  return pending ? "over" : "open";
}

/** The annex pages already played (their step is over at segment `seg`), in order. */
export function keptAnnexes(annexes: Cahier["annexes"], lesson: Segment[], seg: number): Annex[] {
  if (!annexes?.length) return [];
  const last = new Map<string, number>();
  lesson.forEach((s, i) => last.set(s.stepId, i));
  return annexes.filter((a) => {
    const end = last.get(a.step);
    return end !== undefined && end < seg;
  });
}

/** S13q: the notebook's view at segment `seg` (the last shot not on an annex page): shown
 * dimmed behind the annex page window, and where the camera goes back when it is closed. */
export function mainViewAt(shots: readonly { view: Box }[], seg: number, isAnnex: (v: Box) => boolean): Box | null {
  for (let i = Math.min(seg, shots.length - 1); i >= 0; i--) if (!isAnnex(shots[i].view)) return shots[i].view;
  return null;
}
