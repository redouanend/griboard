// Local correction of a multiple-choice question (the other answer types come in S12).
import type { Question } from "@/lib/scenario/types";

/** true / false for a choice question, null when the answer is not a choice. */
export function checkChoice(q: Question, index: number): boolean | null {
  if (q.answer.type !== "choice" || !q.choices) return null;
  if (!Number.isInteger(index) || index < 0 || index >= q.choices.length) return false;
  return q.answer.index === index;
}
