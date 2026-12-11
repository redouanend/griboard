// A3 (DECISIONS 11/12 03 h 05): the end of a lesson. The stars (once per lesson), the recap
// (the essential in 4 points, a quiz of 3 questions with 4 choices, 5 memory cards) kept with
// the lesson by the API (/api/fin/<lesson>), and the pure logic of its page (the quiz's order
// with a missed question asked again at the end, the cards shuffled).
import { apiPath, readJson } from "@/lib/api";

export interface QuizItem {
  question: string;
  choix: string[];
  bonne: number;
  explication: string;
}
export interface MemoryCard {
  recto: string;
  verso: string;
}
export interface Recap {
  essentiel: string[];
  quiz: QuizItem[];
  cartes: MemoryCard[];
}
export interface Rating {
  etoiles: number;
  commentaire: string;
}

/** The page of the recap of a lesson. */
export const recapHref = (lesson: string) => `/lecon/${encodeURIComponent(lesson)}/recap`;

/** What the waiting screen says is being prepared, in turn (the call takes ≈ 10 s). */
export const RECAP_STAGES = [
  "Je relis ton tableau…",
  "J'écris l'essentiel en 4 points…",
  "Je prépare 3 questions de quiz…",
  "Je fais tes 5 cartes mémoire…",
] as const;

/** The stage shown after `ms` of waiting (each ≈ 2.5 s, the last one stays). */
export function recapStage(ms: number): number {
  return Math.min(RECAP_STAGES.length - 1, Math.max(0, Math.floor(ms / 2500)));
}

// --- the stars ----------------------------------------------------------------------------

const RATED_KEY = (lesson: string) => `gb-note-${lesson}`;

/** Asked once per lesson: the browser remembers a rating sent (or the API says so). */
export function ratedHere(storage: Pick<Storage, "getItem"> | undefined, lesson: string): boolean {
  try {
    return !!storage?.getItem(RATED_KEY(lesson));
  } catch {
    return false;
  }
}
export function keepRated(storage: Pick<Storage, "setItem"> | undefined, lesson: string, stars: number): void {
  try {
    storage?.setItem(RATED_KEY(lesson), String(stars));
  } catch {
    // private mode: asked again next time, the API refuses a second rating anyway
  }
}

export const STAR_LABELS = ["Pas du tout", "Bof", "Correct", "Bien", "Super"] as const;

/** A rating the API accepts: 1 to 5 whole stars, a comment of 500 characters at most. */
export function ratingBody(stars: number, comment: string): Rating | null {
  if (!Number.isInteger(stars) || stars < 1 || stars > 5) return null;
  return { etoiles: stars, commentaire: comment.trim().slice(0, 500) };
}

export async function fetchEndState(lesson: string): Promise<{ note: Rating | null; recap: boolean } | null> {
  try {
    const res = await fetch(apiPath(`fin/${encodeURIComponent(lesson)}`), { credentials: "same-origin", cache: "no-store" });
    return res.ok ? await readJson(res) : null;
  } catch {
    return null;
  }
}

/** Sends the stars: "ok", "deja" (already rated) or "erreur". */
export async function sendRating(lesson: string, rating: Rating): Promise<"ok" | "deja" | "erreur"> {
  try {
    const res = await fetch(apiPath(`fin/${encodeURIComponent(lesson)}/note`), {
      method: "POST",
      credentials: "same-origin",
      headers: { "content-type": "application/json" },
      body: JSON.stringify(rating),
    });
    if (res.status === 409) return "deja";
    return res.ok ? "ok" : "erreur";
  } catch {
    return "erreur";
  }
}

// --- the recap ----------------------------------------------------------------------------

export type RecapResult = { ok: true; title: string; recap: Recap } | { ok: false; status: number; message: string };

/** A recap the page can show: 4 points, 3 questions of 4 choices, 5 cards; else null. */
export function readRecap(raw: unknown): Recap | null {
  if (!raw || typeof raw !== "object") return null;
  const r = raw as Partial<Recap>;
  const str = (v: unknown) => typeof v === "string" && v.trim() !== "";
  if (!Array.isArray(r.essentiel) || !r.essentiel.every(str)) return null;
  if (!Array.isArray(r.quiz) || r.quiz.length < 1) return null;
  const quizOk = r.quiz.every(
    (q) => q && str(q.question) && Array.isArray(q.choix) && q.choix.length === 4 && q.choix.every(str)
      && Number.isInteger(q.bonne) && q.bonne >= 0 && q.bonne < 4 && typeof q.explication === "string",
  );
  if (!quizOk) return null;
  if (!Array.isArray(r.cartes) || !r.cartes.every((c) => c && str(c.recto) && str(c.verso))) return null;
  return { essentiel: r.essentiel, quiz: r.quiz, cartes: r.cartes };
}

const FAILED = "Le récap n'a pas pu être préparé : réessaie dans un instant.";

/** The recap kept (GET), else made now (POST: one call, then kept: never a second one). */
export async function loadRecap(lesson: string, make: boolean): Promise<RecapResult> {
  const path = apiPath(`fin/${encodeURIComponent(lesson)}/recap`);
  try {
    const res = await fetch(path, { method: make ? "POST" : "GET", credentials: "same-origin", cache: "no-store" });
    const body = await readJson<{ titre?: string; recap?: unknown; detail?: string }>(res);
    const recap = res.ok ? readRecap(body?.recap) : null;
    if (recap) return { ok: true, title: body?.titre ?? "", recap };
    const message = typeof body?.detail === "string" && body.detail ? body.detail : FAILED;
    return { ok: false, status: res.ok ? 502 : res.status, message };
  } catch {
    return { ok: false, status: 0, message: FAILED };
  }
}

// --- the quiz -----------------------------------------------------------------------------

export interface QuizState {
  order: number[]; // the questions to ask, in turn (a missed one comes back once at the end)
  at: number; // the position in `order`
  picked: number | null; // the choice of the question shown (null: not answered yet)
  right: number; // first answers right
  missed: number[]; // the questions missed at their first try
}

export const quizStart = (count: number): QuizState => ({
  order: Array.from({ length: count }, (_, i) => i),
  at: 0,
  picked: null,
  right: 0,
  missed: [],
});

/** The student picks `choice` for the question shown: corrected at once. A question missed for
 * the first time is asked again once, after the others. */
export function quizPick(state: QuizState, quiz: readonly QuizItem[], choice: number): QuizState {
  if (state.picked !== null || state.at >= state.order.length) return state;
  const q = state.order[state.at];
  const first = state.order.indexOf(q) === state.at;
  const good = quiz[q]?.bonne === choice;
  if (good) return { ...state, picked: choice, right: state.right + (first ? 1 : 0) };
  return {
    ...state,
    picked: choice,
    missed: first ? [...state.missed, q] : state.missed,
    order: first ? [...state.order, q] : state.order,
  };
}

/** « Question suivante ». */
export const quizNext = (state: QuizState): QuizState => (state.picked === null ? state : { ...state, at: state.at + 1, picked: null });

export const quizDone = (state: QuizState) => state.at >= state.order.length;

/** True when the question shown is one missed earlier, asked again. */
export const quizRetry = (state: QuizState) => state.at < state.order.length && state.order.indexOf(state.order[state.at]) !== state.at;

// --- the memory cards ---------------------------------------------------------------------

/** « Mélanger »: another order of the cards (never the same one when there are several). */
export function shuffled(order: readonly number[], random: () => number = Math.random): number[] {
  if (order.length < 2) return [...order];
  for (let tries = 0; tries < 8; tries++) {
    const out = [...order];
    for (let i = out.length - 1; i > 0; i--) {
      const j = Math.floor(random() * (i + 1));
      [out[i], out[j]] = [out[j], out[i]];
    }
    if (out.some((v, i) => v !== order[i])) return out;
  }
  return [...order.slice(1), order[0]];
}

// --- the end screen -----------------------------------------------------------------------

export type EndButton = "continuer" | "recap" | "revoir" | "telecharger" | "partager" | "quitter";

/** The big buttons of the end, in order: « Partager » only with a link to share, « Récap »
 * only for a lesson the API keeps (a lesson « au fil »). */
export function endButtons(opts: { recap: boolean; share: boolean; download?: boolean }): EndButton[] {
  return (["continuer", "recap", "revoir", "telecharger", "partager", "quitter"] as EndButton[]).filter(
    (b) => (b !== "recap" || opts.recap) && (b !== "partager" || opts.share) && (b !== "telecharger" || !!opts.download),
  );
}

/** What « On continue » asks the tutor (sent as the student's request after the end). */
export const CONTINUE_ASK = "Continue la leçon : va un peu plus loin sur cette notion.";
