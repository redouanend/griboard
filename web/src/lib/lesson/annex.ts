// S13m: the answers on the board. A mini-step of an intervention (« Ta question », « Autrement »,
// an action on a block) is laid out by the API apart from the notebook. A2 (« tableau sans
// fin »): in a zone of the lesson's board right of the notebook, level with what it explains;
// the camera glides there and back, the answers stay where they are written (Mes tableaux too).
import type { Annex, Box, Cahier } from "@/lib/board/prepared";
import type { Segment } from "@/lib/board/timing";

/** A2: the check asked at the end of an answer zone (the tutor's own question). */
export const ZONE_CHECK = "C'est plus clair ?";

/** A2: the answer of the zone `stepId` ends on a question to the student (its last sentence):
 * the check is already decided, the lesson waits a little for his answer; else it goes on. */
export function endsOnQuestion(lesson: readonly Pick<Segment, "stepId" | "say">[], stepId: string): boolean {
  let say = "";
  for (const s of lesson) if (s.stepId === stepId && s.say?.trim()) say = s.say;
  return /\?\s*[»"]?\s*$/.test(say.trim());
}

/** A2: the zoom of the « − » / « + » buttons: one notch (×1.25) between 40 % and 100 %; from a
 * closer view (a figure looked at), « − » comes back to 100 % first. */
export const ZOOM_BUTTONS: readonly [number, number] = [0.4, 1];
export function zoomStepped(z: number, dir: 1 | -1, notch = 1.25): number {
  const [lo, hi] = ZOOM_BUTTONS;
  if (dir > 0) return z >= hi ? z : Math.min(hi, z * notch);
  if (z > hi + 1e-3) return hi;
  return z <= lo ? z : Math.max(lo, z / notch); // « − » never zooms in
}

/** A2: « Vue d'ensemble »: the whole board (notebook and answer zones) in a 16:9 box. */
export function overviewBox(board: Box): Box {
  const [x, y, w, h] = board;
  const ratio = 16 / 9;
  const W = Math.max(w, h * ratio);
  const H = W / ratio;
  return [x + w / 2 - W / 2, y + h / 2 - H / 2, W, H];
}

/** R18: the mini-steps written on the page `a` (a question asked while it was open is
 * written on it, like on a rough sheet). */
export const pageSteps = (a: Annex): string[] => (a.steps?.length ? a.steps : [a.step]);

/** R18: each mini-step -> the first step of the page it is written on. */
export function pageOfSteps(annexes: Cahier["annexes"]): Map<string, string> {
  const out = new Map<string, string>();
  for (const a of annexes ?? []) for (const s of pageSteps(a)) out.set(s, a.step);
  return out;
}

/** The annex pages already played (their last step is over at segment `seg`), in order. */
export function keptAnnexes(annexes: Cahier["annexes"], lesson: Segment[], seg: number): Annex[] {
  if (!annexes?.length) return [];
  const last = new Map<string, number>();
  lesson.forEach((s, i) => last.set(s.stepId, i));
  return annexes.filter((a) => {
    const ends = pageSteps(a).map((s) => last.get(s)).filter((e): e is number => e !== undefined);
    return ends.length > 0 && Math.max(...ends) < seg;
  });
}

/** S13q: the notebook's view at segment `seg` (the last shot not on an annex page): shown
 * dimmed behind the annex page window, and where the camera goes back when it is closed. */
export function mainViewAt(shots: readonly { view: Box }[], seg: number, isAnnex: (v: Box) => boolean): Box | null {
  for (let i = Math.min(seg, shots.length - 1); i >= 0; i--) if (!isAnnex(shots[i].view)) return shots[i].view;
  return null;
}
