// D2 (DECISIONS 10/12 21 h 50): after a jump by a click on the progress bar, a button
// « Revenir où j'étais » for 5 s brings back the step and the time of before (the board as it
// was there; nothing is asked of the model again: the lesson already holds it).

export const JUMP_BACK_MS = 5000;
export const JUMP_BACK_LABEL = "Revenir où j'étais";

export interface JumpBack {
  /** The time of the lesson where the student was (seconds, as `seekTime`). */
  at: number;
  /** The step left. */
  stepId: string;
  /** It was playing: it plays again once back. */
  playing: boolean;
  /** Until when the button shows (ms, as `now`). */
  until: number;
}

/** Where the student was before a click on the step `to` of the progress bar; null when the
 * click does not move (the step being played) or the place is unknown. */
export function jumpFrom(
  segments: readonly { step: string; start: number }[],
  seg: number,
  t: number,
  to: string,
  playing: boolean,
  now: number = Date.now(),
): JumpBack | null {
  const here = segments[seg];
  if (!here || here.step === to || !Number.isFinite(here.start)) return null;
  return { at: here.start + Math.max(0, t), stepId: here.step, playing, until: now + JUMP_BACK_MS };
}

/** The button still shows at `now`. */
export const jumpLeft = (jump: JumpBack, now: number = Date.now()): number => Math.max(0, jump.until - now);

export const jumpOffered = (jump: JumpBack | null, now: number = Date.now()): jump is JumpBack => !!jump && now < jump.until;
