// The expected answer of a question, written for the student (free answers: evaluated in S12).
import type { Question } from "@/lib/scenario/types";
import { plainNotation } from "./notation";

const fmtNumber = (x: number) => x.toLocaleString("fr-FR", { maximumFractionDigits: 6 });

export function expectedAnswer(q: Question): string {
  const a = q.answer;
  switch (a.type) {
    case "number":
      return `${fmtNumber(a.value)}${a.unit ? ` ${a.unit}` : ""}`;
    case "expr":
      return a.value;
    case "choice":
      return q.choices?.[a.index] ?? "";
    case "text":
      return a.criteria.join(" ; ");
  }
}

/** R43 (trial of 15/12): what the question's card shows once the answer is judged. A typed
 * answer had no verdict on the board (only a clicked choice had its chips coloured), and a
 * right one never showed the expected value before the lesson left the step. `ok`: the
 * verdict's mark; `final`: the question is over (right, or its solution follows): the
 * expected value is written; a try that goes on (« presque », a hint) never gives it away. */
export interface AnswerMark {
  ok: boolean | null; // green, red, or neutral (not judged: the solution follows)
  label: string;
  expected?: string; // the value expected, written under the verdict
}

export const MARK_LABEL = { juste: "Bonne réponse", faux: "Pas tout à fait", attendue: "Réponse attendue" } as const;
const MARK_MAX = 40; // a longer expected answer (a text's criteria) is the solution's job

export function answerMark(q: Question, ok: boolean | null, final: boolean): AnswerMark {
  const label = ok === true ? MARK_LABEL.juste : ok === false ? MARK_LABEL.faux : MARK_LABEL.attendue;
  if (!final || q.answer.type === "text") return { ok, label };
  const value = plainNotation(expectedAnswer(q)).trim();
  return value && value.length <= MARK_MAX ? { ok, label, expected: value } : { ok, label };
}

/** R43: the line written on the card: « ✓ Bonne réponse : 3,03 s », « ✗ Pas tout à fait ·
 * attendu : 3,03 s ». */
export function markLine(m: AnswerMark): string {
  const sign = m.ok === true ? "✓ " : m.ok === false ? "✗ " : "";
  if (!m.expected) return `${sign}${m.label}`;
  if (m.ok === false) return `${sign}${m.label} · attendu : ${m.expected}`;
  return `${sign}${m.label} : ${m.expected}`;
}
