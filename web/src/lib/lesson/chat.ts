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
  intentions?: string[]; // R2: what the student meant (a pin « Ta question » only for a question)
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
  const intentions = Array.isArray(d.intentions) ? d.intentions.filter((i): i is string => typeof i === "string") : [];
  return { reponse, reprise, actions, intentions };
}

/** R2 (test of 10/12, point 33): intents that make a real question (pinned « Ta question »). */
const ASKING = ["question_cours", "incomprehension", "objection", "pas_clair", "hors_sujet"];

/** R2: the words of a request of an action (« Attends, je note », « Tu peux aller un peu plus
 * vite ? », « Répète ») or of a mere reaction: never pinned « Ta question », even with a « ? ». */
const ACTION_WORDS = /\b(attends?|attendez|je note|j'?\s?[ée]cris|pause|stop|arr[êe]te|continue[sz]?|vas-y|va plus|plus (vite|lentement|doucement|fort)|moins vite|acc[ée]l[èe]re|ralenti[sr]?|r[ée]p[èe]te[sz]?|recommence|reprends|d'accord|ok|merci|c'est bon|j'ai compris|compris)\b/i;

/** R2: an utterance asking for an action, not a question. A question about the lesson that also
 * holds one of these words (« Attends, pourquoi on divise ? ») stays a question: it asks why,
 * how, what. */
export function actionRequest(text: string): boolean {
  const t = text.trim().toLowerCase();
  if (!ACTION_WORDS.test(t)) return false;
  return !/\b(pourquoi|comment|c'est quoi|qu'est-ce|que veut|quel(le)?s?|combien|d'o[uù])\b/.test(t);
}

/** R2: the decision says the student asked a question (not an action, an answer, a reaction). */
export function askedQuestion(d: TutorDecision): boolean | null {
  if (!d.intentions || !d.intentions.length) return null; // unknown: the browser's guess stays
  if (d.reponse === "taire") return false;
  return d.intentions.some((i) => ASKING.includes(i)) && !(d.intentions.length === 1 && d.intentions[0] === "demande_action");
}

/** I2: the lesson goes on by itself after the answer only when the decision says so. */
export function resumesAlone(d: TutorDecision): boolean {
  return (d.reprise === "auto" || d.reprise === "replanifier") && !d.actions.includes("pause");
}

/** R10 (feedback 65): why the lesson stays paused after the tutor's answer, or null when it goes
 * on by itself: « pause » (the student paused it or asked to wait, or the decision is missing or
 * invalid: I2, never resumes alone), « question » (the answer ends on a question to the
 * student: the answer box stays open). « attendre » with no question resumes (the API settles
 * it the same way, `settle.py`). */
export function waitsAfter(d: TutorDecision, said: string, check = ""): "pause" | "question" | null {
  if (!d.reponse) return "pause";
  if (d.reprise === "hold" || d.actions.includes("pause")) return "pause";
  if (d.reprise === "replanifier") return null;
  if (d.reponse === "preciser" || check.trim() || /\?\s*[»"]?\s*$/.test(said.trim())) return d.reponse === "taire" ? null : "question";
  return null;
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
