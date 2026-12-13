// Q7 (trial of 13/12, 19 h, point 2; DECISIONS 13/12 19 h 15): no bare silence. While the rest
// of the lesson is not ready (the player waits at the missing step), the tutor says what it is
// doing, a short cached phrase (`transition`: « Je prépare la prochaine étape… »): one
// TRANSITION_FIRST_MS after the wait began, a second at TRANSITION_SECOND_MS if still waiting,
// never more. While the answer to an intervention is prepared, once the acknowledgement of F1
// was said and the first sentence is still late: `prepare_reponse` (« Je prépare la
// réponse… »), never on top of the acknowledgement. The variants never repeat in a row
// (`RelancePicker`). Pure, tested.

import type { Situation } from "./tutors";

export const TRANSITION_FIRST_MS = 2000;
export const TRANSITION_SECOND_MS = 8000;
/** From the end of the student's speech: the acknowledgement comes at ACK_AFTER_MS (1.2 s). */
export const PREPARE_FIRST_MS = 4000;
export const PREPARE_SECOND_MS = 9000;

export const TRANSITION: Situation = "transition";
export const PREPARE: Situation = "prepare_reponse";

/** The moments (ms from the start of the wait) a `transition` phrase is said: 2 s, then 8 s. */
export function transitionDelays(): number[] {
  return [TRANSITION_FIRST_MS, TRANSITION_SECOND_MS];
}

/** The moments (ms from now) a `prepare_reponse` phrase is said while an answer is prepared:
 * none when the acknowledgement was not said (F1 decides whether it is: it is the first word of
 * the wait); `elapsed`: ms already gone since the end of the speech (null: typed, from now). */
export function prepareDelays(acked: boolean, elapsed: number | null): number[] {
  if (!acked) return [];
  const gone = elapsed ?? 0;
  return [PREPARE_FIRST_MS, PREPARE_SECOND_MS].map((ms) => Math.max(0, ms - gone));
}

/** Timers of one wait: `start` schedules each phrase (said only while `waiting()`), `stop`
 * clears those not said yet. One instance per wait. */
export class WaitPhrases {
  private timers: ReturnType<typeof setTimeout>[] = [];
  said = 0;

  start(delays: number[], say: () => void, waiting: () => boolean = () => true): void {
    this.stop();
    for (const ms of delays) {
      this.timers.push(
        setTimeout(() => {
          if (!waiting()) return;
          this.said += 1;
          say();
        }, ms),
      );
    }
  }

  stop(): void {
    for (const t of this.timers) clearTimeout(t);
    this.timers = [];
  }
}
