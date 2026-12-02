// S11e: the lesson goes on by itself after an answer. Once the answer is judged, the tutor says
// its relance (« Bien vu ! », « Pas tout à fait… »); a wrong answer, a free answer (judged
// later, S12) or « Je ne sais pas » shows the solution; then, a short pause after the relance,
// the lesson goes on. One voice at a time: the solution starts once the relance was said.
// In step-by-step mode the student still clicks « Continuer ».
import type { Situation } from "./tutors";

export const RESUME_PAUSE_MS = 800;

export type Answered =
  | { kind: "qcm"; correct: boolean }
  | { kind: "libre" } // a free answer, not judged yet: its solution is shown
  | { kind: "ne_sais_pas" }; // « Je ne sais pas » once the hints are used

export interface AfterAnswer {
  say: Situation | null; // the relance said first
  solution: boolean; // the solution is shown before the lesson goes on
}

export function afterAnswer(a: Answered): AfterAnswer {
  if (a.kind === "qcm") return a.correct ? { say: "bonne", solution: false } : { say: "erreur", solution: true };
  if (a.kind === "ne_sais_pas") return { say: "ne_sais_pas", solution: true };
  return { say: null, solution: true };
}

export interface FlowHooks {
  say: (s: Situation) => Promise<void> | void; // resolves when the phrase was said (or failed)
  wait: (ms: number) => Promise<void>;
  alive: () => boolean; // still at the same question (the student did nothing else meanwhile)
  go: (withSolution: boolean) => void; // decide and play on
}

/** Says the relance, waits RESUME_PAUSE_MS, then goes on (nothing if the student moved). */
export async function runAfterAnswer(a: Answered, h: FlowHooks): Promise<boolean> {
  const plan = afterAnswer(a);
  if (plan.say) await h.say(plan.say);
  if (!h.alive()) return false;
  await h.wait(RESUME_PAUSE_MS);
  if (!h.alive()) return false;
  h.go(plan.solution);
  return true;
}
