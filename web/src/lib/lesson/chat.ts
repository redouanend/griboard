// I2: one path of understanding. Everything the student says goes to the tutor's model, which
// decides (intents, answer, resume, actions) then answers; no keyword rule nor cached phrase of
// conversation in the browser any more (I1 inventory, S1 to S9). What stays here is pure and
// technical: reading the decision the API validated, and the speed steps.

export type Resume = "auto" | "attendre" | "hold" | "replanifier";
export type Action = "pause" | "continuer" | "ralentir" | "accelerer" | "repeter";

export interface TutorDecision {
  reponse: "repondre" | "preciser" | "taire" | "escalader" | "";
  reprise: Resume;
  actions: Action[];
}

const RESUMES: readonly Resume[] = ["auto", "attendre", "hold", "replanifier"];
const ACTIONS: readonly Action[] = ["pause", "continuer", "ralentir", "accelerer", "repeter"];
const ANSWERS = ["repondre", "preciser", "taire", "escalader"] as const;

/** I2: the decision sent by the API, read strictly. Anything missing or unknown (an old API, a
 * cut stream, an error) is a decision that does nothing and never resumes by itself. */
export function readDecision(raw: unknown): TutorDecision {
  const none: TutorDecision = { reponse: "", reprise: "attendre", actions: [] };
  if (!raw || typeof raw !== "object") return none;
  const d = raw as Record<string, unknown>;
  const reponse = ANSWERS.find((a) => a === d.reponse);
  const reprise = RESUMES.find((r) => r === d.reprise);
  if (!reponse || !reprise || !Array.isArray(d.actions)) return none;
  const actions = d.actions.filter((a): a is Action => ACTIONS.includes(a as Action));
  return { reponse, reprise, actions };
}

/** I2: the lesson goes on by itself after the answer only when the decision says so. */
export function resumesAlone(d: TutorDecision): boolean {
  return (d.reprise === "auto" || d.reprise === "replanifier") && !d.actions.includes("pause");
}

/** S13r: the lesson's speed one notch lower (« plus lentement »), never below 0.75. */
export function slower(speed: number, speeds: readonly number[]): number {
  const lower = speeds.filter((s) => s < speed && s >= 0.75);
  return lower.length ? Math.max(...lower) : speed;
}

/** I2: the lesson's speed one notch higher (« plus vite »). */
export function faster(speed: number, speeds: readonly number[]): number {
  const higher = speeds.filter((s) => s > speed);
  return higher.length ? Math.min(...higher) : speed;
}
