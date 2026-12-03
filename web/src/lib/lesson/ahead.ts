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

/** S13i: the step after step 1 is asked as soon as step 1 starts (no wait between step 1 and
 * step 2, its voice made as soon as it arrives); the others keep the S13e rule. */
export function askNextAtStart(lessonStepIds: string[], stepId: string): boolean {
  return lessonStepIds[0] === stepId;
}
