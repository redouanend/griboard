// SN4: the confidence scale. After a key notion (the steps the plan names in the header,
// `notions_cles`), the lesson stops and the student says where they are: « Je suis perdu »
// (the explanation « Autrement »), « Je crois avoir compris » (on), « Je saurais le refaire »
// (a small check question, through the intervention). By a button or aloud; once per section
// at most; nothing said for a while: the lesson goes on.
import type { Scenario } from "@/lib/scenario/types";

export type Confidence = "perdu" | "crois" | "refaire";
export const CONFIDENCE_LEVELS: readonly Confidence[] = ["perdu", "crois", "refaire"];
export const CONFIDENCE_LABELS: Record<Confidence, string> = {
  perdu: "Je suis perdu",
  crois: "Je crois avoir compris",
  refaire: "Je saurais le refaire",
};
export const CONFIDENCE_ASK = "Où en es-tu ?";
/** Nothing chosen nor said after this long: the lesson goes on (never stuck on the scale). */
export const CONFIDENCE_WAIT_S = 15;
export const KEY_STEPS_MAX = 3;
/** What is sent to the tutor for « Je saurais le refaire » (the existing intervention). */
export const REDO_TEXT = "Je saurais le refaire.";

type Step = Scenario["steps"][number];
const opensSection = (step: Step) => step.beats.some((b) => (b.do ?? []).some((a) => (a as { do?: string }).do === "section"));

/** The steps after which the scale is asked: named by the header, and (the code decides) an
 * explanation step already received, not the last of the plan, one per section at most. An id
 * the lesson does not hold is ignored. */
export function keySteps(scenario: Pick<Scenario, "header" | "steps">): string[] {
  const named = (scenario.header as { notions_cles?: unknown }).notions_cles;
  if (!Array.isArray(named) || !named.length) return [];
  const plan = scenario.header.plan ?? [];
  const last = plan[plan.length - 1]?.id;
  const out: string[] = [];
  const sections = new Set<number>();
  let section = 0;
  for (const step of scenario.steps) {
    if (opensSection(step)) section++;
    if (!named.includes(step.id) || step.id === last || step.question || step.kind !== "explain") continue;
    if (!plan.some((item) => item.id === step.id) || sections.has(section)) continue;
    sections.add(section);
    out.push(step.id);
    if (out.length >= KEY_STEPS_MAX) break;
  }
  return out;
}

const norm = (t: string) =>
  ` ${t.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z ]/g, " ").replace(/\s+/g, " ").trim()} `;

const SAID: [Confidence, string[]][] = [
  // « pas compris » before « compris », « pas sûr de savoir le refaire » before « refaire »
  ["perdu", ["perdu", "perdue", "pas compris", "rien compris", "comprends pas", "comprends rien", "pas clair", "c est flou", "largue", "larguee", "pas du tout", "pas sur", "pas sure"]],
  ["refaire", ["le refaire", "la refaire", "refaire", "saurais", "saurai", "sais le faire", "sais faire", "facile", "trop simple", "maitrise"]],
  ["crois", ["crois", "je pense", "compris", "ca va", "ca marche", "ok", "d accord", "oui", "a peu pres", "c est bon", "c est clair", "on continue", "continue"]],
];

/** What the student said to the scale, null when it is something else (a question: the usual
 * intervention). */
export function confidenceAnswer(text: string): Confidence | null {
  const t = norm(text);
  if (!t.trim() || t.trim().split(" ").length > 10) return null; // a long sentence is a question
  for (const [level, words] of SAID) if (words.some((w) => t.includes(` ${w} `) || t.includes(` ${w}e `))) return level;
  return null;
}

/** The student's answer to the check question, with the question it answers (the tutor's
 * model reads one message; the whole stays between the student's tags: data). */
export function checkReply(question: string, answer: string): string {
  return `En réponse à ta question « ${question.trim().slice(0, 200)} » : ${answer.trim()}`.slice(0, 1000);
}
