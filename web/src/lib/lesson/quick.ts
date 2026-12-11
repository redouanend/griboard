// A1 (DECISIONS 11/12 03 h 05): quick answers. Under each question of the tutor, buttons: the
// choices of the question, « Je ne sais pas », and, for an open question the tutor asked in an
// answer, the two short answers its decision proposed (`reponses_rapides`). A click is worth a
// typed answer. And the raised hand: three sends in one click, about what was just said.

export const DONT_KNOW = "Je ne sais pas";
export const QUICK_LEN = 30;

/** The API's `reponses_rapides`, read again: texts on one line, 30 characters at most, no
 * repeat (nor « Je ne sais pas », always there), 2 at most. */
export function quickOf(value: unknown): string[] {
  if (!Array.isArray(value)) return [];
  const out: string[] = [];
  for (const v of value) {
    if (typeof v !== "string") continue;
    const text = v.replace(/\s+/g, " ").trim();
    const seen = [...out, DONT_KNOW].some((o) => o.toLowerCase() === text.toLowerCase());
    if (text && text.length <= QUICK_LEN && !seen) out.push(text);
  }
  return out.slice(0, 2);
}

export interface QuickButton {
  text: string;
  kind: "choix" | "propose" | "ne-sais-pas";
  index?: number; // a choice of the question
}

/** The buttons under a question: its choices (a question of the step), or the answers the
 * tutor proposed (its own question), then « Je ne sais pas ». */
export function quickButtons(o: { choices?: readonly string[] | null; proposed?: readonly string[] | null }): QuickButton[] {
  const out: QuickButton[] = (o.choices ?? []).map((text, index) => ({ text, kind: "choix" as const, index }));
  for (const text of o.proposed ?? []) out.push({ text, kind: "propose" });
  out.push({ text: DONT_KNOW, kind: "ne-sais-pas" });
  return out;
}

/** The three sends of the raised hand (our wordings, identite-et-limites): each goes as an
 * intervention about what was just said (R16's referent). */
export const HAND_SENDS = ["J'ai pas compris", "Va plus loin", "Un exemple ?"] as const;
