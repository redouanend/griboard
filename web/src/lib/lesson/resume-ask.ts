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
