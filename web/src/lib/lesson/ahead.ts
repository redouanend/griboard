// S13e: never more than one step written ahead, and it is asked only when about
// `NEXT_PUBLIC_FIL_AVANCE_S` seconds (15) are left to play in the step being played (at once
// when the step is shorter): ready in time (Haiku writes a step in 2–8 s), none paid for nothing
// when the student stops.
import type { Segment } from "@/lib/board/timing";

export const AHEAD_S = Number(process.env.NEXT_PUBLIC_FIL_AVANCE_S) || 15;

/** Seconds (at 1x) left to play in the step of the segment `seg`, `t` s into it. */
export function leftInStep(lesson: Pick<Segment, "stepId" | "dur">[], seg: number, t: number): number {
  const id = lesson[seg]?.stepId;
  if (id === undefined) return 0;
  let left = Math.max(0, lesson[seg].dur - t);
  for (let i = seg + 1; i < lesson.length && lesson[i].stepId === id; i++) left += lesson[i].dur;
  return left;
}

/** The next step is asked now: what is left, at the speed played, is within the lead. */
export function askNextNow(left: number, speed: number, ahead: number = AHEAD_S): boolean {
  return left / Math.max(speed, 0.1) <= ahead;
}

/** R42 (test of 15/12: « Je prépare la suite » of 15 s between two steps): the step after any
 * step is asked as soon as it starts, so that it is written while the step plays (12-15 s at the
 * model) or while the student thinks at its question; a wrong answer then only adds a take-up
 * (Q5). `NEXT_PUBLIC_FIL_AVANCE_DEBUT=0` goes back to S13i (step 1 only; the others ≈ 15 s
 * before their end, S13e). */
export const AHEAD_AT_START = process.env.NEXT_PUBLIC_FIL_AVANCE_DEBUT !== "0";

/** S13i: the step after step 1 is asked as soon as step 1 starts (no wait between step 1 and
 * step 2, its voice made as soon as it arrives); R42: every step, unless `everyStep` is off. */
export function askNextAtStart(lessonStepIds: string[], stepId: string, everyStep: boolean = AHEAD_AT_START): boolean {
  if (everyStep) return lessonStepIds.includes(stepId);
  return lessonStepIds[0] === stepId;
}

/** R47 (review V5, point 6): a step written ahead is often thrown away (« je ne sais pas », a
 * question, a new plan): its voice is not asked beat by beat while nobody waits for it. `suite`
 * says `attendu: false` when the step before it has just started; the API then sends it whole
 * (no beat, no voice until then). The student waits for it (an answer given, a question, a
 * change of plan: `hold`) or is about to (the step being played is within its last
 * `AHEAD_S` seconds: `near`): beat by beat, with its voice, as before (F1). */
export function awaitedNow(hold: boolean, near: ReadonlySet<string>, after: string): boolean {
  return hold || near.has(after);
}

/** R47: the step being played reaches its last seconds while the step after it, asked ahead
 * (`pending`), has not come yet: it is asked again, awaited this time (same step at the API, its
 * beats written so far sent at once with their voice). */
export function askAgainNearEnd(pending: ReadonlySet<string>, stepId: string): boolean {
  return pending.has(stepId);
}
