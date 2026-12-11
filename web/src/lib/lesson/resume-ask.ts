// S13u: at the end of an annex page the tutor asks « On reprend ? »: a 5 s countdown (shown),
// « Attends » keeps the page open, « On reprend » (or nothing said) goes back to the lesson.

export const RESUME_ASK_S = 5;

const norm = (t: string) =>
  t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z' ]/g, " ").replace(/\s+/g, " ").trim();

const GO = ["oui", "ouais", "vas y", "vas-y", "c'est bon", "cest bon", "ok", "d'accord", "on reprend", "reprends", "on continue", "continue", "allez"];
const HOLD = ["attends", "attend", "non", "pas encore", "une autre question", "j'ai une question", "une question", "minute", "stop"];

/** What the student said to « On reprend ? »: go on, keep the page open, or something else. */
export function resumeAnswer(text: string): "go" | "hold" | null {
  const t = ` ${norm(text).replace(/-/g, " ")} `;
  if (!t.trim()) return null;
  if (HOLD.some((w) => t.includes(` ${norm(w)} `))) return "hold";
  if (GO.some((w) => t.includes(` ${norm(w).replace(/-/g, " ")} `))) return "go";
  return null;
}

// R18 (DECISIONS 10/12 23 h 15): the student's words to « On reprend ? » go through the
// tutor's decision (the same short call as an intervention, `etat.question` = this question and
// the page open); the keywords above are only the fallback, when the call fails or is late.
export const RESUME_QUESTION = "On reprend ?";
export const RESUME_DECIDE_MS = 4000;

/** What the student wants after « On reprend ? »: go on (the page closes), keep the page open,
 * or a new question (answered like any intervention, on the same page when on the board). */
export type ResumeChoice = "go" | "hold" | "ask";

/** The API's `reprendre` ("oui", "non", "question") as a choice; null: no decision. */
export function resumeOfDecision(reprendre: unknown): ResumeChoice | null {
  if (reprendre === "oui") return "go";
  if (reprendre === "non") return "hold";
  if (reprendre === "question") return "ask";
  return null;
}

/** The choice: the decision when it came in time and worked, else the keywords (a sentence
 * they do not know is a question, as before). */
export function resumeChoice(decided: ResumeChoice | null | undefined, text: string): ResumeChoice {
  if (decided) return decided;
  return resumeAnswer(text) ?? "ask";
}

/** The decision raced against `ms` (4 s): null when it is late or fails. */
export function inTime<T>(decision: Promise<T>, ms = RESUME_DECIDE_MS, wait = (n: number) => new Promise<void>((r) => setTimeout(r, n))): Promise<T | null> {
  return Promise.race([decision.catch(() => null), wait(ms).then(() => null)]);
}
