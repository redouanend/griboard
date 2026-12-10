// S13d: the player stays in step with the plan after any interruption. The mini-steps of an
// intervention (`q1`, `q2`…) and the rest of a step cut by one (`q1t`) are inserted among the
// steps of the scenario; they do not count as steps of the plan: the label « Étape N sur M »,
// the progress dots and the « Au programme » (section ticked and highlighted) follow the step
// of the plan they belong to (a mini-step: the step played before it; a rest: its head).

/** A mini-step of an intervention (`q1`), not the rest of a cut step. */
export const isMini = (id: string): boolean => /^q\d+$/.test(id);
/** A mini-step or the rest of a cut step (`q1`, `q1t`): not a step of the plan. */
export const isPiece = (id: string): boolean => /^q\d+t?$/.test(id);

export interface PlanPlace {
  owner: number; // index (in the steps) of the step of the plan shown
  n: number; // its number among the steps of the plan (1-based; 0 before the first)
  total: number; // steps of the plan
  mini: boolean; // a mini-step is being played (« · Question » next to the title)
}

/** Where step `i` is in the plan; `lead`: the opening steps (not counted); `planIds`: the ids
 * of the plan (the header's, which may announce steps not written yet). */
export function planPlace(steps: readonly StepLike[], i: number, lead: number, planIds: readonly string[] = []): PlanPlace {
  let owner = Math.min(i, steps.length - 1);
  while (owner > lead && isPiece(steps[owner].id)) owner--;
  // R4 (night test, point 39): another notion taken: its programme is counted from 1 (« Étape 1
  // sur 4 »); the steps of the old notion keep their count, never past their own total
  const restart = restartOf(steps);
  const from = restart > lead && owner >= restart ? restart : lead;
  const upto = restart > lead && owner < restart ? restart : Infinity;
  let n = 0;
  for (let k = from; k <= owner && k < steps.length; k++) if (!isPiece(steps[k].id)) n++;
  const counted = steps.slice(from, Math.min(upto, steps.length)).filter((s) => !isPiece(s.id));
  const written = counted.length;
  let planned: number;
  if (from > lead) {
    const at = planIds.indexOf(steps[from].id);
    planned = at < 0 ? 0 : planIds.slice(at).filter((id) => !isPiece(id)).length;
  } else if (upto !== Infinity) {
    planned = 0; // the old plan was replaced: only its steps written count
  } else planned = planIds.filter((id) => !isPiece(id)).length - lead;
  const total = Math.max(written, planned, n);
  return { owner, n, total, mini: i < steps.length && isMini(steps[i]?.id ?? "") };
}

type StepLike = { id: string; beats?: readonly { do?: readonly unknown[] | null }[] };
/** The list heading the API writes for the programme of another notion (fil.py `replan`). */
const NOTION_HEAD = /^g_prog\d+_n$/;

/** R4: the index of the step that opens the programme of another notion (its first beat
 * writes the heading `g_progN_n`), the last one; -1 when the notion never changed. */
export function restartOf(steps: readonly StepLike[]): number {
  for (let k = steps.length - 1; k >= 0; k--) {
    const first = steps[k].beats?.[0];
    for (const act of first?.do ?? []) {
      const el = (act as { do?: string; el?: { id?: unknown } }).el;
      if ((act as { do?: string }).do === "draw" && typeof el?.id === "string" && NOTION_HEAD.test(el.id)) return k;
    }
  }
  return -1;
}
