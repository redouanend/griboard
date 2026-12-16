// S11e: the lesson goes on by itself after an answer. Once the answer is judged, the tutor says
// its relance (« Bien vu ! », « Pas tout à fait… »); a wrong answer, a free answer (judged
// later, S12) or « Je ne sais pas » shows the solution; then, a short pause after the relance,
// the lesson goes on. One voice at a time: the solution starts once the relance was said.
// In step-by-step mode the student still clicks « Continuer ».
import type { Situation } from "./tutors";

export const RESUME_PAUSE_MS = 800;
/** R43 (trial of 15/12): the verdict stays on the question's card (and the expected value on
 * the board) at least this long before the lesson leaves the step (the camera goes to the
 * « Au programme » right after): it was gone before anyone could read it. */
export const VERDICT_READ_MS = 2500;

/** R43: the pause after the relance: never less than RESUME_PAUSE_MS, and long enough for the
 * verdict shown at `shownAt` (same clock as `now`) to stay VERDICT_READ_MS on the card. Without
 * a clock: RESUME_PAUSE_MS (as before). */
export function verdictHold(shownAt: number | undefined, now: number | undefined): number {
  if (shownAt === undefined || now === undefined) return RESUME_PAUSE_MS;
  return Math.max(RESUME_PAUSE_MS, Math.round(VERDICT_READ_MS - (now - shownAt)));
}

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
  gribou?: (v: Verdict) => Promise<void> | void; // S13h: Gribou asked: it reacts instead
  // R31: the tutor's reaction to a clicked choice (cached, its text shown), said before the
  // lesson goes on; without it, `say` (as before)
  react?: (s: Situation) => Promise<void> | void;
  // R43: when the verdict was put on the card, and the clock: the pause keeps it readable
  shownAt?: number;
  now?: () => number;
  // R46 (review V5, point 9): the question is over (the verdict is final): what follows is
  // asked at once, written while the relance is said and the verdict read
  ready?: (withSolution: boolean) => void;
}

/** Says the relance, waits RESUME_PAUSE_MS, then goes on (nothing if the student moved). */
export async function runAfterAnswer(a: Answered, h: FlowHooks): Promise<boolean> {
  const plan = afterAnswer(a);
  h.ready?.(plan.solution); // R46: a clicked choice is final at once
  // S13h: a clicked choice when Gribou asked: Gribou reacts (« Trop fort ! », « Pas encore ! »);
  // a wrong one: the solution follows (the tutor says it)
  if (a.kind === "qcm" && h.gribou) await h.gribou(a.correct ? "juste" : "faux");
  else if (a.kind === "qcm" && h.react && plan.say) await h.react(plan.say);
  else if (plan.say) await h.say(plan.say);
  if (!h.alive()) return false;
  await h.wait(verdictHold(h.shownAt, h.now?.()));
  if (!h.alive()) return false;
  h.go(plan.solution);
  return true;
}

// --- S12: an answer judged by the API (POST /generation/fil/{id}/reponse) -------------------

export type Verdict = "juste" | "presque" | "faux" | "hors_sujet";
/** R33 (trial of 12/12 18 h 24): Gribou's reaction: a verdict, or « je sais pas » (never an
 * error: a neutral « Pas de souci. », then the hint). */
export type Reaction = Verdict | "sais_pas";

/** What the API said about an answer (`plafond`: ECHANGES_MAX reached, the lesson goes on). */
export type Judged =
  | { type: "verdict"; verdict: Verdict | null; by?: "code" | "modele"; missing?: string; relance?: string; voice?: { url?: string | null } | null; fin?: boolean; sais_pas?: boolean }
  | { type: "plafond"; message: string }
  // R12 (point 78): the text is a question of the student: never judged, asked as an intervention
  | { type: "question" };

/** The tries already used at a question: one more after « presque » ; SN4: after « faux », the
 * help grows (a lead, then a reminder, then a part of the solution said with the solution):
 * see `planVerdict`. « hors sujet » uses none. */
export interface Tries {
  presque: number;
  faux: number;
}
export const NO_TRIES: Tries = { presque: 0, faux: 0 };

export type Next = "continue" | "retry" | "hint" | "solution";

export interface VerdictPlan {
  say: Situation | null; // a cached relance, when the model's sentence has no voice
  voiceUrl: string | null; // the model's relance, said in the tutor's voice
  said?: string; // S13y: the sentence that voice says (the echo filter must know it, not `message`)
  message: string; // shown in the answer bar
  ok: boolean | null; // the bar's mark (null: none)
  next: Next;
  tries: Tries;
  correct: boolean | null; // sent with the event (the next step knows it)
  gribou?: Reaction; // S13h: Gribou reacts first (`withGribou`); R33: « sais_pas » neutral
}

export const OFF_TOPIC = "Revenons à la question…";

/** SN4: the wrong answers a question takes before its solution: the 3rd one gets a part of the
 * solution (the model's relance), then the whole solution. */
export const WRONG_MAX = 3;

/** `hints`: the hints the question holds (shown one by one, the student tries again while a
 * new one, or a relance of the model, helps more than the last time). */
export function planVerdict(j: Judged, tries: Tries = NO_TRIES, hints = 1): VerdictPlan {
  if (j.type === "plafond") return { say: null, voiceUrl: null, message: j.message, ok: null, next: "solution", tries, correct: null };
  // R12: a question: no verdict, no try used, the question of the step stays awaited
  if (j.type === "question") return { say: null, voiceUrl: null, message: "", ok: null, next: "retry", tries, correct: null };
  const voiceUrl = j.voice?.url ?? null;
  const told = (j.relance ?? "").trim();
  const missing = (j.missing ?? "").trim();
  const base = { voiceUrl, said: told, correct: j.verdict === "juste" ? true : j.verdict === null ? null : false };
  switch (j.verdict) {
    case "juste":
      return { ...base, say: voiceUrl ? null : "bonne", message: told || "Juste !", ok: true, next: "continue", tries };
    case "presque": {
      const t = { ...tries, presque: tries.presque + 1 };
      const again = t.presque <= 1 && tries.faux === 0;
      return {
        ...base, say: voiceUrl ? null : again ? "presque" : "solution", tries: t, ok: false,
        message: missing || told || "Presque !", next: again ? "retry" : "solution",
      };
    }
    case "faux": {
      const t = { ...tries, faux: tries.faux + 1 };
      // R28: « je sais pas » a second time: the answer explained (the solution), then the rest
      if (j.fin) return { ...base, say: voiceUrl ? null : "solution", tries: t, ok: false, message: told || "Je te montre la réponse.", next: "solution" };
      const first = t.faux === 1;
      // SN4: a lead, then a reminder (the 2nd hint, or the model's relance), then the solution;
      // the 3rd wrong answer always ends (its relance gave a part of the solution)
      const again = first || (t.faux < WRONG_MAX && (!!told || hints >= t.faux));
      // R32 (trial of 12/12): « je sais pas » is no wrong answer: never « Pas tout à fait » (the
      // cached « erreur ») before its hint, also when the hint has no sound
      const unknown = !!j.sais_pas && again;
      return {
        ...base, say: voiceUrl ? null : first && !unknown ? "erreur" : again ? "indice" : "solution", tries: t, ok: false,
        message: missing || told || "Pas tout à fait.", next: again ? "hint" : "solution",
      };
    }
    case "hors_sujet":
      return { ...base, correct: null, say: voiceUrl ? null : "reprendre", message: told || OFF_TOPIC, ok: null, next: "retry", tries };
    default: // not judged: the solution is shown (as before S12)
      return { ...base, say: null, voiceUrl: null, message: "", ok: null, next: "solution", tries };
  }
}

export interface VerdictHooks {
  say: (s: Situation) => Promise<void> | void;
  gribou?: (v: Reaction) => Promise<void> | void; // S13h
  preload?: (what: { url?: string; situation?: Situation }) => void; // S13i
  play: (url: string) => Promise<void> | void; // the model's relance
  wait: (ms: number) => Promise<void>;
  alive: () => boolean;
  hint: () => void; // the next hint is shown (the student tries again)
  go: (withSolution: boolean) => void;
  shownAt?: number; // R43: see FlowHooks
  now?: () => number;
  ready?: (withSolution: boolean) => void; // R46: see FlowHooks (never in step-by-step mode)
}

/** Says the relance, then: tries again (the bar stays open), or goes on after a short pause. */
export async function runVerdict(plan: VerdictPlan, h: VerdictHooks, stepMode = false): Promise<Next> {
  // R46 (review V5, point 9): a final verdict: the next step (the reprise of a wrong answer) is
  // asked now, not after the relance and the VERDICT_READ_MS of display: they hide the wait
  const final = plan.next === "continue" || plan.next === "solution";
  if (final && !stepMode && h.alive()) h.ready?.(plan.next === "solution");
  // S13i: what the tutor says next is made ready while Gribou reacts (it starts ≤ 300 ms after)
  if (plan.gribou && h.gribou) {
    h.preload?.(plan.voiceUrl ? { url: plan.voiceUrl } : plan.say ? { situation: plan.say } : {});
    await h.gribou(plan.gribou);
  }
  if (plan.voiceUrl) await h.play(plan.voiceUrl);
  else if (plan.say) await h.say(plan.say);
  if (plan.next === "hint") h.hint();
  if (plan.next === "retry" || plan.next === "hint" || stepMode) return plan.next;
  if (!h.alive()) return plan.next;
  await h.wait(verdictHold(h.shownAt, h.now?.()));
  if (!h.alive()) return plan.next;
  h.go(plan.next === "solution");
  return plan.next;
}

// --- R46 (review V5, point 9): what follows a question, asked at its final verdict -----------

/** The call made at the final verdict of the question of `step` (`seq`: its number among the
 * calls about that step). */
export interface EarlyCall { step: string; shown: boolean; seq: number }

/** Whether the call made at the verdict still stands when the lesson leaves the question: same
 * step, same decision, and no later call about that step (a question of the student in
 * between): then nothing is asked again. */
export function askedAtVerdict(e: EarlyCall | null, step: string, shown: boolean, latestSeq: number | undefined): boolean {
  return !!e && e.step === step && e.shown === shown && e.seq > 0 && e.seq === latestSeq;
}

// --- R13 (point 80): after an intervention, the question of the step still open ------------

/** What follows an intervention once its answer was said: `answer` when the question of the
 * step is still open (« À toi » shown, not judged yet): the bar is « Ta réponse » again, the
 * microphone of the intervention stopped, a typed text goes to `/reponse` (never to the
 * intervention); otherwise as before: the check « C'est plus clair ? » awaited (`check`), the
 * answer box kept open for the question the tutor asked (`await`), the lesson paused (`pause`)
 * or resumed (`resume`). */
export type AfterHand = "answer" | "check" | "await" | "pause" | "resume";

export function afterHand(questionOpen: boolean, r: { hold?: boolean; asks?: boolean; check?: boolean }): AfterHand {
  if (questionOpen) return "answer";
  if (r.check) return "check";
  if (r.hold) return r.asks ? "await" : "pause";
  return "resume";
}

/** D3: whether the lesson stays paused once the check « C'est plus clair ? » is over. R49
 * (decision of 15/12): a question asked to the student always waits for his answer: after the
 * check and its silence the lesson stays paused, the answer box open (before, 4 s of silence
 * and it went on: « il a repris sans me laisser le temps de répondre »). */
export function holdsAfterCheck(next: AfterHand, r: { hold?: boolean; asks?: boolean }): boolean {
  void next;
  return !!r.hold;
}

/** R49: after the check, the box stays open for the answer to the question asked. */
export function awaitsAfterCheck(next: AfterHand, r: { hold?: boolean; asks?: boolean }): boolean {
  return next === "await" || (next === "check" && !!r.hold && !!r.asks);
}
