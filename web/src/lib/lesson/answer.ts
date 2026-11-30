// The expected answer of a question, written for the student (free answers: evaluated in S12).
import type { Question } from "@/lib/scenario/types";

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
