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
export function planPlace(steps: readonly { id: string }[], i: number, lead: number, planIds: readonly string[] = []): PlanPlace {
  let owner = Math.min(i, steps.length - 1);
  while (owner > lead && isPiece(steps[owner].id)) owner--;
  let n = 0;
  for (let k = lead; k <= owner && k < steps.length; k++) if (!isPiece(steps[k].id)) n++;
  const written = steps.slice(lead).filter((s) => !isPiece(s.id)).length;
  const planned = planIds.filter((id) => !isPiece(id)).length - lead;
  return { owner, n, total: Math.max(written, planned), mini: i < steps.length && isMini(steps[i]?.id ?? "") };
}
