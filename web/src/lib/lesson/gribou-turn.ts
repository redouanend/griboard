// R17 (trial of 10/12, feedback 89): a question of Gribou is asked in full, with the time to
// answer it, or not at all. Never shown to vanish at once, never skipped by the lesson.
//  - late (the lesson already waits at the « À toi » box, the question asked again, a hand
//    lowered): Gribou waits for the voice playing to end (it never cuts it), and asks only if
//    the lesson is still at that question;
//  - the lesson leaves the question while Gribou speaks (« Continuer », another step): what is
//    left of it is never said nor shown;
//  - cut by another voice (the lesson resuming, a relance) while the question still waits for
//    an answer: it is asked again, from its start, once that voice is over.

/** How Gribou's question went: said by Gribou, written in its bubble, cut by another voice
 * while the question still waited ("coupee"), or not asked (the lesson left it: "rien"). */
export type GribouAsked = "gribou" | "ecrit" | "coupee" | "rien";

/** What the lesson tells Gribou while it asks. */
export interface GribouTurn {
  still: () => boolean; // the lesson is still at this question (not answered, not left)
  late: boolean; // not at the cut-in of the tutor's last word: wait for the voice playing
}

/** Longest wait for the voice playing to end before a late question (then: not asked now). */
export const TURN_MAX_MS = 8000;
export const TURN_POLL_MS = 100;
/** How many times a question is tried in all (cut, or not asked while still waiting). */
export const ASK_TRIES = 3;
/** The pause before a question cut is asked again (the other voice settles). */
export const ASK_AGAIN_MS = 400;

/** Waits until no other voice holds the floor. False: the lesson left the question meanwhile,
 * or the floor stayed taken for `maxMs` (the question is not asked now). */
export async function waitTurn(
  still: () => boolean,
  busy: () => boolean,
  wait: (ms: number) => Promise<void>,
  maxMs = TURN_MAX_MS,
  stepMs = TURN_POLL_MS,
): Promise<boolean> {
  for (let t = 0; ; t += stepMs) {
    if (!still()) return false;
    if (!busy()) return true;
    if (t >= maxMs) return false;
    await wait(stepMs);
  }
}

/** The question is tried again: it was not asked in full while it still waits for an answer. */
export function askAgain(how: GribouAsked | void | undefined, tries: number, pending: boolean): boolean {
  if (how !== "coupee" && how !== "rien") return false;
  return pending && tries < ASK_TRIES;
}

/** The lesson is at the question of `stepId`: its box waits, is shown, or the tutor's last
 * word before it is said; never once decided or answered, nor during an intervention. */
export function atQuestion(
  stepId: string,
  s: { segStep: string; segKind: string; waiting: boolean; cueAsk: boolean; decided: boolean; answered: boolean; busy: boolean },
): boolean {
  if (!stepId || s.segStep !== stepId || s.decided || s.answered || s.busy) return false;
  return s.waiting || s.segKind === "ask" || s.cueAsk;
}

/** D3: Gribou's question shown written (no sound) stays in its bubble while the lesson is
 * still at that question (`still`, see `atQuestion`) and no answer is being judged; before, it
 * went away after about 4 s. A question said aloud goes away once said, as before. */
export function keepsWritten(how: GribouAsked | void | undefined, still: boolean, judging: boolean): boolean {
  return how === "ecrit" && still && !judging;
}

/** R27 (retour 2 of 12/12): for this long after an intervention is closed, Gribou's question
 * waits for the floor (the rest of the tutor's answer, streamed, may still be said). */
export const HAND_TAIL_MS = 15_000;
